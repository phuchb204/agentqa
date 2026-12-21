from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Protocol
from uuid import uuid4

from agentqa.agent.history import ActionHistory, HistoryEntry
from agentqa.agent.planning.observation import AgentObservation
from agentqa.agent.planning.planner import PlanningPlan, build_plan
from agentqa.agent.policies.values import ValueResolutionError, ValueResolver
from agentqa.agent.replay.runner import ActionOutcomeView, StepRecord
from agentqa.contracts.actions import Operation, SideEffectClass
from agentqa.contracts.canonical import digest_content
from agentqa.contracts.case import ActionNode, CaseContent, CheckpointNode
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.policies import AgentProposal, PolicyOutcome, PolicyProfile, ProposalKind
from agentqa.contracts.verification import AssertionResult, AssertionStatus, EvidenceStatus

READ_OPERATIONS = frozenset(
    {
        Operation.NAVIGATE,
        Operation.WAIT,
        Operation.SCROLL,
        Operation.SWITCH_PAGE,
        Operation.SWITCH_FRAME,
        Operation.EXPECT_DOWNLOAD,
        Operation.HANDLE_DIALOG,
    }
)

FILL_OPERATIONS = frozenset({Operation.FILL, Operation.TYPE, Operation.CLEAR, Operation.SELECT, Operation.UPLOAD})


class AgentHooks(Protocol):
    async def observe(self) -> AgentObservation: ...

    async def dispatch(self, action: ActionNode, scene_version: int) -> ActionOutcomeView: ...

    async def evaluate_checkpoints(self) -> list[tuple[str, list[AssertionResult]]]: ...

    async def record_trace(self, label: str) -> str: ...


class AgentPolicy(Protocol):
    async def propose(
        self,
        *,
        observation: AgentObservation,
        plan: PlanningPlan,
        history: ActionHistory,
    ) -> PolicyOutcome: ...


@dataclass
class AgentRunOutcome:
    status: str
    steps: list[StepRecord] = field(default_factory=list)
    visited_nodes: list[str] = field(default_factory=list)
    checkpoint_receipts: set[str] = field(default_factory=set)
    assertion_results: list[AssertionResult] = field(default_factory=list)
    trace_refs: list[str] = field(default_factory=list)
    aborted_reason: str | None = None
    aborted_node: str | None = None
    degraded: bool = False
    policy_versions: list[str] = field(default_factory=list)
    rejections: int = 0
    generated_values: int = 0


class AgentRunner:
    def __init__(
        self,
        case: CaseContent,
        *,
        hooks: AgentHooks,
        policy: AgentPolicy,
        profile: PolicyProfile,
        value_resolver: ValueResolver | None = None,
        history: ActionHistory | None = None,
        parameters: dict[str, str] | None = None,
        captures: dict[str, str] | None = None,
    ) -> None:
        self._case = case
        self._hooks = hooks
        self._policy = policy
        self._profile = profile
        self._resolver = value_resolver or ValueResolver()
        self._history = history or ActionHistory(run_snapshot_digest=digest_content(case))
        self._parameters = dict(parameters or {})
        self._captures = dict(captures or {})

    @property
    def history(self) -> ActionHistory:
        return self._history

    async def run(self) -> AgentRunOutcome:
        plan = build_plan(self._case)
        outcome = AgentRunOutcome(status="succeeded")
        actions = _linear_actions(self._case)
        cursor = 0
        evaluated_any = False
        need_context_next = False
        for step in range(1, self._profile.max_steps + 1):
            hint_fn = getattr(self._hooks, "set_observation_hint", None)
            if callable(hint_fn):
                next_target = _next_unvisited_target(self._case, outcome.visited_nodes)
                hint_fn(target=next_target, need_more_context=need_context_next)
            observation = await self._hooks.observe()
            need_context_next = False
            pending = actions[cursor] if cursor < len(actions) else None
            if (
                pending is not None
                and pending.operation is Operation.WAIT
                and pending.target is None
                and pending.side_effect is SideEffectClass.READ
            ):
                policy_result = PolicyOutcome(
                    kind=ProposalKind.ACTION,
                    proposal=AgentProposal(
                        proposal_id=uuid4(),
                        policy=self._profile.policy,
                        policy_version=self._profile.version,
                        plan_version=plan.version,
                        operation=Operation.WAIT,
                        value=pending.value,
                        rationale="Chờ theo bước đã khai báo trong ca kiểm thử.",
                    ),
                )
            else:
                policy_result = await self._policy.propose(
                    observation=observation,
                    plan=plan,
                    history=self._history,
                )
            if policy_result.policy_version:
                outcome.policy_versions.append(policy_result.policy_version)
            if policy_result.degraded:
                outcome.degraded = True
            if self._is_retryable_rejection(policy_result):
                outcome.rejections += 1
                if policy_result.kind is ProposalKind.NEED_CONTEXT:
                    need_context_next = True
                outcome.steps.append(
                    StepRecord(
                        node_id=f"agent-step-{step}",
                        kind="proposal",
                        status="guard_rejected",
                        detail={"reason": policy_result.reason, "detail": policy_result.detail},
                    )
                )
                self._history.record(
                    HistoryEntry(
                        step=step,
                        operation="proposal_rejected",
                        target_intent=policy_result.detail,
                        outcome="failed",
                        reason=policy_result.reason or policy_result.kind.value,
                        scene_version=observation.scene_version,
                    )
                )
                if outcome.rejections >= self._profile.stuck_after:
                    self._apply_stop(outcome, policy_result)
                    return await self._finalize(outcome, evaluated_any)
                continue
            stopped = self._apply_stop(outcome, policy_result)
            if stopped is not None:
                return await self._finalize(outcome, evaluated_any)
            proposal = policy_result.proposal
            if proposal is None:
                outcome.aborted_reason = f"policy_failed:{policy_result.reason or 'unknown'}"
                return await self._finalize(outcome, evaluated_any)
            candidate = observation.candidate(proposal.candidate_id) if proposal.candidate_id else None
            if proposal.operation.needs_target() and candidate is None:
                outcome.rejections += 1
                outcome.steps.append(
                    StepRecord(
                        node_id=f"agent-step-{step}",
                        kind="proposal",
                        status="guard_rejected",
                        detail={"reason": "candidate_unknown"},
                    )
                )
                if outcome.rejections >= self._profile.stuck_after:
                    outcome.aborted_reason = "proposal_rejected:candidate_unknown"
                    return await self._finalize(outcome, evaluated_any)
                continue
            if candidate is not None and (not candidate.visible or candidate.actionability.value == "disabled"):
                outcome.rejections += 1
                outcome.steps.append(
                    StepRecord(
                        node_id=f"agent-step-{step}",
                        kind="proposal",
                        status="guard_rejected",
                        detail={"reason": "candidate_not_actionable", "candidate": candidate.candidate_id},
                    )
                )
                if outcome.rejections >= self._profile.stuck_after:
                    outcome.aborted_reason = "proposal_rejected:candidate_not_actionable"
                    return await self._finalize(outcome, evaluated_any)
                continue
            node = match_case_node(
                self._case,
                proposal.operation,
                proposal.target_intent,
                candidate,
                visited_nodes=outcome.visited_nodes,
            )
            value, resolution_source = await self._resolve_value(node, proposal, candidate)
            if isinstance(value, str):
                outcome.aborted_reason = f"value_resolution_failed:{value}"
                return await self._finalize(outcome, evaluated_any)
            if resolution_source == "generated":
                outcome.generated_values += 1
            action = ActionNode(
                kind="action",
                id=node.id if node is not None else f"agent-step-{step}",
                operation=proposal.operation,
                target=node.target if node is not None else descriptor_for(candidate),
                value=value,
                side_effect=node.side_effect if node is not None else default_side_effect(proposal.operation),
                postconditions=list(node.postconditions) if node is not None else [],
            )
            view = await self._hooks.dispatch(action, observation.scene_version)
            step_status = "settled" if view.succeeded else view.state
            outcome.steps.append(
                StepRecord(
                    node_id=action.id,
                    kind="action",
                    status=step_status,
                    detail={
                        "command_id": str(view.command_id),
                        "outcome": view.outcome,
                        "reason": view.reason,
                        "candidate": proposal.candidate_id,
                        "resolved_value_source": resolution_source,
                    },
                )
            )
            self._history.record(
                HistoryEntry(
                    step=step,
                    operation=proposal.operation.value,
                    target_intent=proposal.target_intent,
                    outcome="succeeded" if view.succeeded else "failed",
                    reason=view.reason,
                    scene_version=observation.scene_version,
                )
            )
            if node is not None and view.succeeded:
                outcome.visited_nodes.append(node.id)
                if node is pending:
                    cursor += 1
            if not view.succeeded:
                reason = view.reason or view.outcome
                if (
                    self._history.failure_count(
                        operation=proposal.operation.value,
                        target_intent=proposal.target_intent,
                        reason=reason,
                    )
                    >= self._profile.stuck_after
                ):
                    outcome.aborted_reason = f"stuck:{reason}"
                    outcome.aborted_node = action.id
                    return await self._finalize(outcome, evaluated_any)
            else:
                outcome.rejections = 0
            fresh = await self._collect_checkpoints(outcome)
            evaluated_any = bool(fresh)
            if actions and cursor == len(actions) and view.succeeded and self._completed(outcome, fresh):
                return outcome
        outcome.aborted_reason = "step_budget_exhausted"
        return await self._finalize(outcome, evaluated_any)

    def _is_retryable_rejection(self, result: PolicyOutcome) -> bool:
        return result.kind is ProposalKind.NEED_CONTEXT or (
            result.kind is ProposalKind.FAILED and (result.reason or "").startswith("guard_rejected:")
        )

    def _apply_stop(self, outcome: AgentRunOutcome, result: PolicyOutcome) -> str | None:
        if result.kind is ProposalKind.STOP:
            outcome.aborted_reason = f"policy_stop:{result.reason}"
            return outcome.aborted_reason
        if result.kind is ProposalKind.NEED_CONTEXT:
            outcome.aborted_reason = "need_more_context"
            return outcome.aborted_reason
        if result.kind is ProposalKind.LOW_CONFIDENCE:
            outcome.aborted_reason = "policy_low_confidence"
            return outcome.aborted_reason
        if result.kind is ProposalKind.MALFORMED:
            outcome.aborted_reason = f"policy_malformed:{result.reason}"
            return outcome.aborted_reason
        if result.kind is ProposalKind.FAILED:
            outcome.aborted_reason = f"policy_failed:{result.reason}"
            return outcome.aborted_reason
        return None

    async def _resolve_value(self, node: ActionNode | None, proposal, candidate):
        operation = proposal.operation
        node_value = node.value if node is not None else None
        if operation in FILL_OPERATIONS:
            try:
                receipt = await self._resolver.resolve(
                    node_value=node_value,
                    proposal_value=proposal.value,
                    parameters=self._parameters,
                    captures=self._captures,
                    target_intent=(node.target.intent if node is not None and node.target else proposal.target_intent),
                )
            except ValueResolutionError as error:
                return (error.reason, "error")
            return (receipt.expr, receipt.source)
        if operation is Operation.PRESS:
            value = node_value if node_value is not None else proposal.value
            if value is None:
                return ("press_value_missing", "error")
            return (value, "node" if node_value is not None else "proposal")
        if operation is Operation.NAVIGATE:
            value = node_value if node_value is not None else proposal.value
            if value is None:
                return ("navigate_value_missing", "error")
            return (value, "node" if node_value is not None else "proposal")
        if operation in (
            Operation.WAIT,
            Operation.SCROLL,
            Operation.SWITCH_PAGE,
            Operation.SWITCH_FRAME,
            Operation.HANDLE_DIALOG,
        ):
            value = node_value if node_value is not None else proposal.value
            if value is not None:
                return (value, "node" if node_value is not None else "proposal")
        return (node_value, "node" if node_value is not None else "none")

    def _completed(self, outcome: AgentRunOutcome, fresh: list[AssertionResult]) -> bool:
        required = set(self._case.completion.required_assertions)
        if not required or not set(self._case.completion.required_nodes).issubset(outcome.visited_nodes):
            return False
        required.update(
            assertion.id
            for node in self._case.nodes
            if isinstance(node, CheckpointNode)
            for assertion in node.assertions
            if assertion.required
        )
        return required.issubset(
            result.assertion_id
            for result in fresh
            if result.applicable
            and result.status is AssertionStatus.PASSED
            and result.evidence_status is EvidenceStatus.PRESENT
        )

    async def _collect_checkpoints(self, outcome: AgentRunOutcome) -> list[AssertionResult]:
        evaluations = await self._hooks.evaluate_checkpoints()
        terminal_ids = _terminal_checkpoint_ids(self._case)
        terminal_assertions = {
            assertion.id
            for node in self._case.nodes
            if isinstance(node, CheckpointNode) and node.id in terminal_ids
            for assertion in node.assertions
        }
        outcome.checkpoint_receipts.difference_update(terminal_ids)
        latest = {
            result.assertion_id: result
            for result in outcome.assertion_results
            if result.assertion_id not in terminal_assertions
        }
        for node_id, results in evaluations:
            if not results:
                continue
            outcome.checkpoint_receipts.add(node_id)
            if node_id not in outcome.visited_nodes:
                outcome.visited_nodes.append(node_id)
            is_terminal = node_id in terminal_ids
            for result in results:
                previous = latest.get(result.assertion_id)
                if (
                    not is_terminal
                    and previous is not None
                    and previous.status is AssertionStatus.PASSED
                    and result.status is not AssertionStatus.PASSED
                ):
                    continue
                latest[result.assertion_id] = result
        outcome.assertion_results = list(latest.values())
        return [result for _, results in evaluations for result in results]

    async def _finalize(self, outcome: AgentRunOutcome, evaluated_any: bool) -> AgentRunOutcome:
        if not evaluated_any:
            await self._collect_checkpoints(outcome)
        if outcome.aborted_reason is not None and not outcome.aborted_reason.startswith("policy_stop:"):
            required_assertions = set(self._case.completion.required_assertions)
            passed_assertions = {
                result.assertion_id for result in outcome.assertion_results if result.status is AssertionStatus.PASSED
            }
            required_nodes = set(self._case.completion.required_nodes)
            visited_nodes = set(outcome.visited_nodes)
            if (
                required_assertions
                and required_assertions.issubset(passed_assertions)
                and required_nodes.issubset(visited_nodes)
            ):
                outcome.aborted_reason = f"policy_stop:completed_before_{outcome.aborted_reason}"
        if outcome.aborted_reason is not None:
            outcome.status = "error"
        return outcome


def _linear_actions(case: CaseContent) -> list[ActionNode]:
    if not case.nodes or not isinstance(case.nodes[-1], CheckpointNode):
        return []
    if not all(isinstance(node, (ActionNode, CheckpointNode)) for node in case.nodes):
        return []
    return [node for node in case.nodes if isinstance(node, ActionNode)]


def _terminal_checkpoint_ids(case: CaseContent) -> set[str]:
    checkpoints = [node.id for node in case.nodes if isinstance(node, CheckpointNode)]
    if not checkpoints:
        return set()
    return {checkpoints[-1]}


def _next_unvisited_target(case: CaseContent, visited_nodes: list[str]) -> TargetDescriptor | None:
    visited = set(visited_nodes)
    for node in case.nodes:
        if isinstance(node, ActionNode) and node.id not in visited and node.target is not None:
            return node.target
    return None


def match_case_node(
    case: CaseContent,
    operation: Operation,
    target_intent: str | None,
    candidate,
    *,
    visited_nodes: list[str] | None = None,
) -> ActionNode | None:
    visited = set(visited_nodes or ())
    action_nodes = [node for node in case.nodes if isinstance(node, ActionNode) and node.operation == operation]
    unvisited = [node for node in action_nodes if node.id not in visited]
    ordered = [*unvisited, *[node for node in action_nodes if node.id in visited]]
    for node in ordered:
        if target_intent and node.target is not None and node.target.intent == target_intent:
            return node
        if candidate is not None and node.target is not None:
            if node.target.name and node.target.name == candidate.name:
                return node
            if node.target.role and node.target.role == candidate.role and not node.target.name:
                return node
            if candidate.name and any(locator.value == candidate.name for locator in node.target.locators):
                return node
    if candidate is not None:
        best_node: ActionNode | None = None
        best_score = 0.0
        for node in unvisited:
            if node.target is None:
                continue
            if node.target.role and candidate.role and node.target.role != candidate.role:
                continue
            target_name = (node.target.name or "").strip().casefold()
            cand_name = (candidate.name or "").strip().casefold()
            if target_name and cand_name:
                sim = SequenceMatcher(None, target_name, cand_name).ratio()
                if target_name in cand_name or cand_name in target_name:
                    sim = max(sim, 0.75)
                if sim >= 0.45 and sim > best_score:
                    best_score = sim
                    best_node = node
        if best_node is not None:
            return best_node
        role_matches = [
            node
            for node in unvisited
            if node.target is not None and (not node.target.role or node.target.role == candidate.role)
        ]
        if len(role_matches) == 1:
            return role_matches[0]
    if not operation.needs_target() and unvisited:
        return unvisited[0]
    return None


def descriptor_for(candidate) -> TargetDescriptor | None:
    if candidate is None:
        return None
    return TargetDescriptor(
        intent=f"agent:{candidate.role}:{candidate.name}"[:80],
        role=candidate.role or None,
        name=candidate.name or None,
    )


def default_side_effect(operation: Operation) -> SideEffectClass:
    if operation in READ_OPERATIONS:
        return SideEffectClass.READ
    return SideEffectClass.REVERSIBLE
