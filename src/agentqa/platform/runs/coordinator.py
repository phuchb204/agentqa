from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urljoin
from uuid import UUID, uuid4

from agentqa.agent.browser import PlaywrightReadPort
from agentqa.agent.browser.contexts import ContextRegistry
from agentqa.agent.healing import HealContext, Healer, build_healer
from agentqa.agent.identity import TargetGuard
from agentqa.agent.replay import PlaywrightSceneProvider, ReplayRunner, validate_case
from agentqa.agent.replay.runner import ActionOutcomeView
from agentqa.contracts.calibration import CalibrationProfile
from agentqa.contracts.case import ActionNode, CaseContent, CheckpointNode
from agentqa.contracts.errors import AgentQAValidationError
from agentqa.contracts.healing import HealingActor, HealingDecision, HealingRecord
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.models import ModelCallRecord
from agentqa.contracts.observation import Modality, Observation, RedactionStatus
from agentqa.contracts.policies import PolicyKind, RunMode, validate_mode_policy_modality
from agentqa.contracts.runs import ExecutionStatus
from agentqa.contracts.values import LiteralValue
from agentqa.contracts.verification import (
    AssertionResult,
    AssertionStatus,
    CheckpointEvaluationRequest,
    EvidenceStatus,
)
from agentqa.models.usage import CallLedger
from agentqa.platform.cache.service import DecisionCacheService
from agentqa.platform.fixtures import FixtureRegistry
from agentqa.platform.runs.composition import (
    AgentModels,
    CachedDecision,
    bundle_from_replay,
    ledgered_composition,
    run_agent_bundle,
)
from agentqa.platform.runs.facts import capture_facts
from agentqa.platform.supervisor.commands import ActionOverlayEvent, CommandRequest, OverlayStatus
from agentqa.platform.supervisor.runtime import SupervisorRuntime
from agentqa.verify import (
    AttemptEvidence,
    CompletionOutcome,
    CompletionPlan,
    ExecutionProof,
    GateContext,
    assertion_applicability,
    evaluate_completion,
    evaluate_gate,
    reduce_verdict,
)
from agentqa.verify.evaluators import evaluate_assertion, evaluate_checkpoint_async

AGENT_POLICIES = frozenset({PolicyKind.LLM.value, PolicyKind.JEV_CASCADE.value})


@dataclass(frozen=True)
class ExecutionSpec:
    workspace_id: UUID
    principal_id: UUID
    run_id: UUID
    execution_id: UUID
    attempt_id: UUID
    logical_key: str
    case: CaseContent
    target_base_url: str
    fixture_ref: str
    namespace: str
    fixture_seed: str | None = None
    parameters: dict[str, str] = field(default_factory=dict)
    gate_profile: str = "strict"
    fence_epoch: int = 1
    actor: str = "worker"
    policy: str = "replay"
    observation_mode: str = "semantic"
    snapshot_digest: str = ""
    provisional: bool = False
    healing_profile: CalibrationProfile | None = None
    cache_profile: str = "off"
    case_id: UUID | None = None
    case_revision_id: UUID | None = None
    research_lock: bool = False


@dataclass
class ExecutionOutcome:
    execution_id: UUID
    status: str
    verdict: str | None
    gate: str | None
    gate_reasons: list[str]
    reasons: list[str]
    capability: dict[str, Any]
    steps: list[dict[str, Any]]
    assertion_results: list[AssertionResult]
    completion: CompletionOutcome
    trace_refs: list[str]
    unknown_commands: list[str]
    cleanup_failed: bool = False
    outcome_probe: dict[str, Any] | None = None
    degraded: bool = False
    policy_versions: list[str] = field(default_factory=list)
    healing_records: list[HealingRecord] = field(default_factory=list)
    model_calls: list[ModelCallRecord] = field(default_factory=list)
    tainted_by_human: bool = False
    execution_wall_time_seconds: float = 0.0
    phase_durations: dict[str, float] = field(default_factory=dict)
    observation_steps: int = 0
    image_escalations: int = 0
    image_calls: int = 0
    cascade_total_steps: int = 0
    cascade_escalations: int = 0


class BridgedRunEventRecorder:
    def __init__(self, bridge: Any, dsn: str) -> None:
        self._bridge = bridge
        self._dsn = dsn
        self._inner: RunEventRecorder | None = None

    async def _ensure(self) -> RunEventRecorder:
        if self._inner is None:
            dsn = self._dsn
            self._inner = await self._bridge.call_factory(lambda: _build_recorder(dsn))
        assert self._inner is not None
        return self._inner

    async def record(self, **kwargs: Any) -> None:
        inner = await self._ensure()
        await self._bridge.call_factory(lambda: inner.record(**kwargs))


async def _build_recorder(dsn: str) -> RunEventRecorder:
    from agentqa.platform.storage.database import create_engine

    return RunEventRecorder(create_engine(dsn))


class BridgedFixtureRuns:
    def __init__(self, bridge: Any, dsn: str, registry: Any) -> None:
        self._bridge = bridge
        self._dsn = dsn
        self._registry = registry
        self._inner: Any = None

    async def _ensure(self) -> Any:
        if self._inner is None:
            dsn = self._dsn
            registry = self._registry

            async def build() -> Any:
                from agentqa.platform.fixtures.runs import FixtureRunService
                from agentqa.platform.storage.database import create_engine

                return FixtureRunService(create_engine(dsn), registry=registry)

            self._inner = await self._bridge.call_factory(build)
        return self._inner

    async def record_lifecycle(self, **kwargs: Any) -> Any:
        inner = await self._ensure()
        return await self._bridge.call_factory(lambda: inner.record_lifecycle(**kwargs))

    async def enqueue_cleanup(self, **kwargs: Any) -> Any:
        inner = await self._ensure()
        return await self._bridge.call_factory(lambda: inner.enqueue_cleanup(**kwargs))

    async def process_due(self, **kwargs: Any) -> Any:
        inner = await self._ensure()
        return await self._bridge.call_factory(lambda: inner.process_due(**kwargs))


class RunEventRecorder:
    def __init__(self, engine) -> None:
        from agentqa.platform.events.service import EventService
        from agentqa.platform.storage.database import create_session_factory
        from agentqa.platform.storage.scope import set_scope

        self._events = EventService(engine)
        self._factory = create_session_factory(engine)
        self._set_scope = set_scope

    async def record(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        run_id: UUID,
        event_type: str,
        actor: str,
        payload: dict[str, Any] | None = None,
        execution_id: UUID | None = None,
    ) -> None:
        async with self._factory() as session, session.begin():
            await self._set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            await self._events.append(
                session,
                workspace_id=workspace_id,
                run_id=run_id,
                event_type=event_type,
                actor=actor,
                payload=payload or {},
                execution_id=execution_id,
            )


class _CoordinatorHooks:
    def __init__(
        self,
        coordinator: RunCoordinator,
        spec: ExecutionSpec,
        session_key: str,
        context_key: str,
    ) -> None:
        self._coordinator = coordinator
        self._spec = spec
        self._session_key = session_key
        self._context_key = context_key
        self.unknown_commands: list[str] = []
        self.storage_failures: list[str] = []
        self.evidence_statuses: dict[str, EvidenceStatus] = {}
        self.healing_records: list[HealingRecord] = []
        self.captures: dict[str, object] = {}
        self._step_seq: int = 0
        self._last_cursor: dict[str, float] = {"x": 640.0, "y": 360.0}

    async def _publish_overlay(
        self,
        *,
        action_kind: str,
        label: str,
        status: OverlayStatus,
        target_box: dict[str, float] | None = None,
    ) -> None:
        if target_box is not None:
            cursor = {
                "x": float(target_box["x"]) + float(target_box["w"]) / 2.0,
                "y": float(target_box["y"]) + float(target_box["h"]) / 2.0,
            }
            self._last_cursor = cursor
        else:
            cursor = dict(self._last_cursor)
        self._coordinator.runtime.publish_overlay(
            self._context_key,
            ActionOverlayEvent(
                step_seq=self._step_seq,
                action_kind=action_kind,
                label=label,
                cursor=cursor,
                target_box=target_box,
                status=status,
            ),
        )

    async def _resolve_target_box(self, target: TargetDescriptor | None) -> dict[str, float] | None:
        if target is None:
            return None
        try:
            page = await self._coordinator.contexts.page(self._context_key)
            for alt in target.locators:
                kind = alt.kind.value
                if kind == "test_id":
                    locator = page.get_by_test_id(alt.value).first
                elif kind == "css":
                    locator = page.locator(alt.value).first
                elif kind == "text":
                    locator = page.get_by_text(alt.value).first
                elif kind == "label":
                    locator = page.get_by_label(alt.value).first
                elif kind == "placeholder":
                    locator = page.get_by_placeholder(alt.value).first
                elif kind == "xpath":
                    locator = page.locator(f"xpath={alt.value}").first
                elif kind == "role":
                    raw_role = alt.value
                    if "[name=" in raw_role and raw_role.endswith("]"):
                        role_part, name_part = raw_role.split("[name=", 1)
                        locator = page.get_by_role(role_part.strip(), name=name_part[:-1]).first
                    else:
                        locator = page.get_by_role(raw_role.strip()).first
                else:
                    continue
                box = await locator.bounding_box(timeout=250)
                if box:
                    return {
                        "x": float(box["x"]),
                        "y": float(box["y"]),
                        "w": float(box["width"]),
                        "h": float(box["height"]),
                    }
            if target.role and target.name:
                box = await page.get_by_role(target.role, name=target.name).first.bounding_box(timeout=250)
                if box:
                    return {
                        "x": float(box["x"]),
                        "y": float(box["y"]),
                        "w": float(box["width"]),
                        "h": float(box["height"]),
                    }
        except Exception:
            return None
        return None

    async def current_scene_version(self) -> int:
        view = await self._coordinator.runtime.session_view(self._session_key)
        return int(view["scene_version"]) if view else 1

    async def sync_captures(self, captures: dict[str, object]) -> None:
        self.captures = dict(captures)

    async def probe_condition(self, condition) -> bool | None:
        try:
            probe = await self._coordinator.read_port.probe(condition, self._context_key)
        except Exception:
            self.storage_failures.append("probe_condition")
            return None
        if probe.error_code is not None:
            return None
        return bool(probe.satisfied)

    async def capture_probe(self, probe) -> tuple[bool, str | None]:
        from agentqa.contracts.verification import AssertionSpec, AssertionStatus, Comparator

        spec = AssertionSpec(
            id="capture",
            comparator=probe.comparator,
            target=probe.target,
            expected=probe.expected,
        )
        facts = await capture_facts(
            self._coordinator.contexts,
            self._context_key,
            [spec],
            {},
            captures=self.captures,
            parameters=dict(self._spec.parameters),
            read_port=self._coordinator.read_port,
            baseline_resolver=self._coordinator.baseline_resolver,
        )
        outcome = evaluate_assertion(spec, facts)
        satisfied = outcome.status == AssertionStatus.PASSED
        observed = outcome.observed
        if probe.target is not None:
            if probe.comparator in (
                Comparator.COUNT_EQUALS,
                Comparator.COUNT_GREATER_OR_EQUAL,
                Comparator.UNIQUE,
                Comparator.EXISTS,
                Comparator.ABSENT,
            ):
                observed = str(facts.count(probe.target))
            elif probe.comparator in (Comparator.VISIBLE, Comparator.HIDDEN):
                observed = str(facts.visible(probe.target))
        return satisfied, observed

    async def scene(self):
        return await self._coordinator.scene_provider.scene(self._context_key)

    async def scene_with_meta(self):
        return await self._coordinator.scene_provider.scene_with_meta(self._context_key)

    async def capture_vision_image(self, label: str) -> bytes | None:
        _ = label
        try:
            page = await self._coordinator.contexts.page(self._context_key)
            raw_bytes = await page.screenshot(type="png")
            from agentqa.platform.supervisor.runtime import SENSITIVE_REGION_JS, MaskRegion, mask_encoded_frame

            raw_regions = await page.evaluate(SENSITIVE_REGION_JS)
            if isinstance(raw_regions, list) and raw_regions:
                regions = [
                    MaskRegion(
                        x=float(item.get("x", 0.0)),
                        y=float(item.get("y", 0.0)),
                        w=float(item.get("w", 0.0)),
                        h=float(item.get("h", 0.0)),
                    )
                    for item in raw_regions
                    if isinstance(item, dict)
                ]
                if regions:
                    masked, _, _ = mask_encoded_frame(raw_bytes, regions, output_format="png")
                    return masked
            return raw_bytes
        except Exception:
            return None

    async def store_vision_image(self, label: str, image_bytes: bytes) -> str | None:
        try:
            evidence = getattr(self._coordinator.read_port, "_evidence", None)
            sink = getattr(evidence, "_sink", None) if evidence is not None else None
            if sink is None:
                return None
            return sink.put(label, image_bytes, "image/png")
        except Exception:
            return None

    async def record_healing(self, record: HealingRecord) -> None:
        if record.proposal is not None and record.proposal.source_run_id is None:
            record = record.model_copy(
                update={"proposal": record.proposal.model_copy(update={"source_run_id": self._spec.run_id})}
            )
        self.healing_records.append(record)
        if record.decision == HealingDecision.RECOVERED:
            event_type = "healing.accepted"
            payload: dict[str, Any] = {"attempt_id": record.attempt_id, "node_id": record.node_id}
        else:
            event_type = "healing.refused"
            payload = {
                "opportunity_id": record.opportunity_id,
                "reason": record.refusal_reason or record.error or "unknown",
            }
        await self._publish_overlay(
            action_kind="healing",
            label=f"Healing {record.node_id}",
            status=OverlayStatus.HEALING,
        )
        await self._coordinator.recorder.record(
            workspace_id=self._spec.workspace_id,
            principal_id=self._spec.principal_id,
            run_id=self._spec.run_id,
            execution_id=self._spec.execution_id,
            event_type=event_type,
            actor=self._spec.actor,
            payload=payload,
        )

    async def evaluate_postcondition(self, node: ActionNode, name: str) -> bool | None:
        definition = self._spec.case.postcondition_defs.get(name)
        if definition is None:
            return None
        try:
            probe = await self._coordinator.read_port.probe(definition.condition, self._context_key)
        except Exception:
            self.storage_failures.append(f"postcondition:{name}")
            return None
        if probe.error_code is not None:
            return None
        return bool(probe.satisfied)

    async def _recover_evidence_targets(
        self,
        node: CheckpointNode,
        initial_facts: Any,
        observation: Observation,
    ) -> dict[str, TargetDescriptor]:
        healer = self._coordinator.active_healer
        if healer is None or self._spec.policy == "replay_strict":
            return {}
        pending = [
            assertion
            for assertion in node.assertions
            if assertion.target is not None
            and not _expects_absence(assertion)
            and initial_facts.count(assertion.target) != 1
        ]
        if not pending:
            return {}
        try:
            scene = await self._coordinator.scene_provider.scene(self._context_key)
        except Exception:
            self.storage_failures.append("healing_scene")
            return {}
        overrides: dict[str, TargetDescriptor] = {}
        for assertion in pending:
            target = assertion.target
            if target is None:
                continue
            decision = await healer.recover(
                target,
                scene,
                HealContext(
                    node_id=f"{node.id}:{assertion.id}",
                    actor=HealingActor.EVIDENCE,
                    scene_version=observation.version,
                ),
            )
            await self.record_healing(decision.record)
            if decision.recovered_target is not None:
                overrides[assertion.id] = decision.recovered_target
        return overrides

    async def dispatch_action(self, node: ActionNode, scene_version: int) -> ActionOutcomeView:
        await self._coordinator.runtime.wait_if_paused(self._context_key)
        self._step_seq += 1
        target_box = await self._resolve_target_box(node.target)
        action_label = f"{node.operation.value} {node.target.intent}" if node.target else node.operation.value
        await self._publish_overlay(
            action_kind=node.operation.value,
            label=action_label,
            status=OverlayStatus.TARGETING,
            target_box=target_box,
        )
        if target_box is not None:
            with contextlib.suppress(Exception):
                page = await self._coordinator.contexts.page(self._context_key)
                await page.mouse.move(
                    target_box["x"] + target_box["w"] / 2.0,
                    target_box["y"] + target_box["h"] / 2.0,
                    steps=6,
                )
            await asyncio.sleep(0.08)
        payload: dict[str, Any] = {}
        if node.target is not None:
            payload["target"] = node.target.model_dump(mode="json")
        if node.value is not None:
            payload["value"] = node.value.model_dump(mode="json")
        if node.context is not None:
            if node.context.page:
                payload["page_key"] = node.context.page
            if node.context.frame:
                payload["frame_key"] = node.context.frame
        if node.operation.value == "navigate" and isinstance(payload.get("value"), dict):
            url = payload["value"].get("value")
            if isinstance(url, str) and url.startswith("/"):
                base = self._spec.target_base_url.rstrip("/") + "/"
                payload["value"] = {"kind": "literal", "value": urljoin(base, url.lstrip("/"))}
        request = CommandRequest(
            command_id=uuid4(),
            session_key=self._session_key,
            run_id=self._spec.run_id,
            attempt_id=self._spec.attempt_id,
            fence_epoch=self._spec.fence_epoch,
            control_revision=0,
            expected_observation_version=scene_version,
            operation=node.operation,
            payload=payload,
            side_effect=node.side_effect.value,
        )
        await self._publish_overlay(
            action_kind=node.operation.value,
            label=action_label,
            status=OverlayStatus.ACTING,
            target_box=target_box,
        )
        receipt = await self._coordinator.runtime.execute(request)
        await self._publish_overlay(
            action_kind=node.operation.value,
            label=action_label,
            status=OverlayStatus.PASSED if receipt.outcome == "succeeded" else OverlayStatus.FAILED,
            target_box=target_box,
        )
        if receipt.state == "unknown":
            self.unknown_commands.append(str(receipt.command_id))
        await self._coordinator.recorder.record(
            workspace_id=self._spec.workspace_id,
            principal_id=self._spec.principal_id,
            run_id=self._spec.run_id,
            execution_id=self._spec.execution_id,
            event_type="action.settled" if receipt.state == "settled" else f"action.{receipt.state}",
            actor=self._spec.actor,
            payload={"command_id": str(receipt.command_id), "outcome": receipt.outcome},
        )
        return ActionOutcomeView(
            command_id=receipt.command_id,
            state=receipt.state,
            outcome=receipt.outcome,
            evidence_refs=tuple(receipt.evidence),
            reason=receipt.reason,
        )

    async def evaluate_checkpoint(self, node: CheckpointNode) -> list[AssertionResult]:
        try:
            observation = await self._coordinator.read_port.observe(self._context_key, Modality.SEMANTIC)
            lane = self._coordinator.contexts.lane(self._context_key)
            await self._coordinator.runtime.journal.set_scene_version(
                self._session_key, scene_version=lane.observation_version
            )
        except Exception:
            self.storage_failures.append("observe")
            observation = Observation(
                observation_id=uuid4(),
                version=1,
                session_key=self._context_key,
                page_key="main",
                observed_at=datetime.now(UTC),
                mode=Modality.SEMANTIC,
                semantic_ref="unavailable://observe",
                size_bytes=0,
                redaction=RedactionStatus.FAILED,
            )
        evidence_map: dict[str, EvidenceStatus] = {}
        for assertion in node.assertions:
            try:
                ref = await self._coordinator.read_port.capture_safe_evidence(
                    self._context_key, f"checkpoint:{node.id}:{assertion.id}"
                )
                evidence_map[assertion.id] = EvidenceStatus.PRESENT if ref else EvidenceStatus.MISSING
            except Exception:
                evidence_map[assertion.id] = EvidenceStatus.MISSING
                self.storage_failures.append(assertion.id)
                await self._coordinator.recorder.record(
                    workspace_id=self._spec.workspace_id,
                    principal_id=self._spec.principal_id,
                    run_id=self._spec.run_id,
                    execution_id=self._spec.execution_id,
                    event_type="artifact.unavailable",
                    actor=self._spec.actor,
                    payload={"checkpoint_id": node.id, "assertion_id": assertion.id},
                )
        self.evidence_statuses.update(evidence_map)
        initial_facts = await capture_facts(
            self._coordinator.contexts,
            self._context_key,
            list(node.assertions),
            evidence_map,
            captures=self.captures,
            parameters=dict(self._spec.parameters),
            read_port=self._coordinator.read_port,
            baseline_resolver=self._coordinator.baseline_resolver,
        )
        overrides = await self._recover_evidence_targets(node, initial_facts, observation)

        async def _capture_current_facts():
            return await capture_facts(
                self._coordinator.contexts,
                self._context_key,
                list(node.assertions),
                evidence_map,
                overrides=overrides,
                captures=self.captures,
                parameters=dict(self._spec.parameters),
                read_port=self._coordinator.read_port,
                baseline_resolver=self._coordinator.baseline_resolver,
            )

        request = CheckpointEvaluationRequest(
            run_id=self._spec.run_id,
            execution_id=self._spec.execution_id,
            step_id=node.id,
            checkpoint_id=node.id,
            assertions=list(node.assertions),
            observation=observation,
        )
        results = await evaluate_checkpoint_async(request, _capture_current_facts)
        counts = {"passed": 0, "failed": 0, "errors": 0, "not_evaluated": 0}
        for result in results:
            if result.status == AssertionStatus.PASSED:
                counts["passed"] += 1
            elif result.status == AssertionStatus.FAILED:
                counts["failed"] += 1
            elif result.status == AssertionStatus.ERROR:
                counts["errors"] += 1
            else:
                counts["not_evaluated"] += 1
        await self._publish_overlay(
            action_kind="checkpoint",
            label=f"Checkpoint {node.id}",
            status=OverlayStatus.PASSED if counts["failed"] == 0 and counts["errors"] == 0 else OverlayStatus.FAILED,
        )
        await self._coordinator.recorder.record(
            workspace_id=self._spec.workspace_id,
            principal_id=self._spec.principal_id,
            run_id=self._spec.run_id,
            execution_id=self._spec.execution_id,
            event_type="checkpoint.evaluated",
            actor=self._spec.actor,
            payload={"checkpoint_id": node.id, **counts},
        )
        return results

    async def record_trace(self, label: str) -> str:
        try:
            return await self._coordinator.read_port.capture_safe_evidence(self._context_key, label)
        except Exception:
            self.storage_failures.append(label)
            return "unavailable"


class RunCoordinator:
    def __init__(
        self,
        *,
        runtime: SupervisorRuntime,
        contexts: ContextRegistry,
        read_port: PlaywrightReadPort,
        scene_provider: PlaywrightSceneProvider,
        fixtures: FixtureRegistry,
        recorder: Any,
        guard: TargetGuard | None = None,
        secret_namespace_hook: Callable[[str], None] | None = None,
        agent_models: AgentModels | None = None,
        agent_models_provider: Callable[[ExecutionSpec], Awaitable[AgentModels]] | None = None,
        taint: Any = None,
        fixture_runs: Any = None,
        baseline_resolver: Callable[[str], bytes | None] | None = None,
        cache: DecisionCacheService | None = None,
    ) -> None:
        self.runtime = runtime
        self.contexts = contexts
        self.read_port = read_port
        self.scene_provider = scene_provider
        self.fixtures = fixtures
        self.recorder = recorder
        self.fixture_runs = fixture_runs
        self.guard = guard or TargetGuard()
        self._secret_namespace_hook = secret_namespace_hook
        self._active_spec: ExecutionSpec | None = None
        self.agent_models = agent_models or AgentModels()
        self._agent_models_provider = agent_models_provider
        self.taint = taint
        self.baseline_resolver = baseline_resolver
        self.cache = cache
        self.active_healer: Healer | None = None

    async def apply_control(self, control_id: UUID) -> dict[str, Any]:
        result = await self.runtime.apply_control(control_id)
        if self._active_spec is not None:
            await self.recorder.record(
                workspace_id=self._active_spec.workspace_id,
                principal_id=self._active_spec.principal_id,
                run_id=self._active_spec.run_id,
                event_type="control.effective",
                actor=self._active_spec.actor,
                payload={"control_id": str(control_id)},
            )
        return result

    async def execute(self, spec: ExecutionSpec) -> ExecutionOutcome:
        self._active_spec = spec
        agent_policy = spec.policy in AGENT_POLICIES
        if agent_policy:
            try:
                validate_mode_policy_modality(
                    RunMode.AGENT,
                    PolicyKind(spec.policy),
                    Modality(spec.observation_mode),
                )
            except (AgentQAValidationError, ValueError):
                return self._terminal(
                    spec,
                    ExecutionStatus.ERROR,
                    "inconclusive",
                    None,
                    ["policy_config_invalid"],
                    {"supported": False},
                    [],
                    CompletionOutcome(False, False),
                    [],
                    [],
                )
        if self._secret_namespace_hook is not None:
            self._secret_namespace_hook(spec.namespace)
        session_key = f"exec-{spec.execution_id}"
        context_key = str(spec.run_id)
        await self.recorder.record(
            workspace_id=spec.workspace_id,
            principal_id=spec.principal_id,
            run_id=spec.run_id,
            execution_id=spec.execution_id,
            event_type="run.state_changed",
            actor=spec.actor,
            payload={"status": "running", "execution_id": str(spec.execution_id)},
        )
        try:
            case = resolve_parameters(spec.case, spec.parameters)
        except MissingParameterError as exc:
            return self._terminal(
                spec,
                ExecutionStatus.ERROR,
                None,
                None,
                ["input_invalid"],
                {"supported": False},
                [],
                CompletionOutcome(False, False),
                [],
                [str(exc)],
            )
        capability = validate_case(case)
        if not capability.supported:
            completion = CompletionOutcome(
                complete=False,
                proof_valid=False,
                reasons=("capability_unavailable",),
            )
            return self._terminal(
                spec,
                ExecutionStatus.ERROR,
                "inconclusive",
                None,
                ["capability_unavailable", *capability.reasons],
                capability.as_dict(),
                [],
                completion,
                [],
                [],
            )
        if spec.fixture_ref != "none":
            fixture_receipt = self.fixtures.prepare(spec.fixture_ref, spec.namespace, spec.fixture_seed)
            if self.fixture_runs is not None:
                await self.fixture_runs.record_lifecycle(
                    workspace_id=spec.workspace_id,
                    principal_id=spec.principal_id,
                    run_id=spec.run_id,
                    execution_id=spec.execution_id,
                    attempt_id=spec.attempt_id,
                    receipt=fixture_receipt,
                )
            if not fixture_receipt.ok:
                completion = CompletionOutcome(complete=False, proof_valid=False, reasons=("fixture_failed",))
                return self._terminal(
                    spec,
                    ExecutionStatus.ERROR,
                    "inconclusive",
                    None,
                    ["fixture_failed"],
                    capability.as_dict(),
                    [],
                    completion,
                    [],
                    [],
                )
        exec_started = time.perf_counter()
        await self.runtime.open_session(
            run_id=spec.run_id,
            attempt_id=spec.attempt_id,
            session_key=session_key,
            fence_epoch=spec.fence_epoch,
        )
        await self.contexts.open(context_key)
        with contextlib.suppress(Exception):
            page = await self.contexts.page(context_key)
            self.read_port.wire_page(context_key, page)
        prepare_done = time.perf_counter()
        hooks = _CoordinatorHooks(self, spec, session_key, context_key)
        ledger = CallLedger()
        needs_models = agent_policy or spec.policy == "replay_healing"
        base_models = (
            await self._agent_models_provider(spec)
            if needs_models and self._agent_models_provider is not None
            else self.agent_models
        )
        models = ledgered_composition(base_models, ledger)
        control_state = self.runtime.control_state(context_key)
        research_locked = bool(
            spec.research_lock
            or control_state.get("research_lock", False)
            or control_state.get("read_only_reason") == "research_run"
        )
        if (
            self.cache is not None
            and models.decision is not None
            and not research_locked
            and spec.cache_profile not in {"off", "bypass", "research"}
        ):
            models = AgentModels(
                generative=models.generative,
                decision=CachedDecision(
                    models.decision,
                    self.cache,
                    workspace_id=spec.workspace_id,
                    principal_id=spec.principal_id,
                    run_id=spec.run_id,
                    profile_version=spec.cache_profile,
                ),
                value_generator=models.value_generator,
            )
        self.active_healer = self._build_healer(spec, models)
        run_started = time.perf_counter()
        if agent_policy:
            bundle = await run_agent_bundle(
                self,
                spec,
                hooks,
                case=case,
                composition=models,
                taint=self.taint,
            )
        else:
            runner = ReplayRunner(case, hooks=hooks, guard=self.guard, healer=self.active_healer, actor=spec.actor)
            replay = await runner.run()
            bundle = bundle_from_replay(replay)
        run_done = time.perf_counter()
        self.active_healer = None
        if bundle.aborted_reason is not None:
            await self.recorder.record(
                workspace_id=spec.workspace_id,
                principal_id=spec.principal_id,
                run_id=spec.run_id,
                execution_id=spec.execution_id,
                event_type="execution.aborted",
                actor=spec.actor,
                payload={
                    "reason": bundle.aborted_reason,
                    "degraded": bundle.degraded,
                    "policy_versions": list(bundle.policy_versions),
                },
            )
        plan = CompletionPlan.from_case(case)
        proof = ExecutionProof(
            visited_nodes=frozenset(bundle.visited_nodes),
            branch_decisions=dict(bundle.branch_decisions),
            checkpoint_receipts=frozenset(bundle.checkpoint_receipts),
        )
        completion = evaluate_completion(plan, proof)
        applicable = {}
        for assertion in plan.required_assertions:
            state, _reason = assertion_applicability(plan, proof, assertion)
            applicable[assertion] = bool(state)
        status = _execution_status(bundle.aborted_reason)
        healing_records = list(hooks.healing_records) or list(bundle.healing_records)
        healed = any(record.decision == HealingDecision.RECOVERED for record in healing_records)
        healing_guards_ok = self._healing_guards_ok(healing_records)
        attempt = AttemptEvidence(
            attempt_no=spec.fence_epoch,
            execution_status=status,
            results=tuple(bundle.assertion_results),
            completion=completion,
            applicable=applicable,
            recovered=healed,
            revision_ready=not spec.provisional,
        )
        run_result = reduce_verdict(spec.run_id, [attempt], required_assertions=plan.required_assertions)
        evidence_ok = not any(
            result.evidence_status != EvidenceStatus.PRESENT
            for result in bundle.assertion_results
            if result.status == AssertionStatus.ERROR
        )
        gate = evaluate_gate(
            spec.gate_profile if spec.gate_profile in ("strict", "allow_healing") else "strict",
            run_result.verdict,
            GateContext(
                completed=completion.complete,
                revision_ready=not spec.provisional,
                evidence_ok=evidence_ok,
                healed=healed,
                healing_guards_ok=healing_guards_ok,
                degraded=bundle.degraded,
                provisional=spec.provisional,
            ),
        )
        outcome_probe: dict[str, Any] | None = None
        cleanup_failed = False
        if spec.fixture_ref != "none":
            try:
                outcome_probe = self.fixtures.probe(spec.fixture_ref, spec.namespace)
            except Exception:
                outcome_probe = None
            await self.recorder.record(
                workspace_id=spec.workspace_id,
                principal_id=spec.principal_id,
                run_id=spec.run_id,
                execution_id=spec.execution_id,
                event_type="fixture.probed",
                actor=spec.actor,
                payload={"probe": outcome_probe or {}, "namespace": spec.namespace, "fixture_ref": spec.fixture_ref},
            )
            if self.fixture_runs is not None:
                record_id = await self.fixture_runs.enqueue_cleanup(
                    workspace_id=spec.workspace_id,
                    principal_id=spec.principal_id,
                    run_id=spec.run_id,
                    execution_id=spec.execution_id,
                    attempt_id=spec.attempt_id,
                    fixture_ref=spec.fixture_ref,
                    namespace=spec.namespace,
                )
                try:
                    results = await self.fixture_runs.process_due(
                        workspace_id=spec.workspace_id,
                        principal_id=spec.principal_id,
                        worker_id=f"coordinator:{spec.execution_id}",
                        limit=1,
                    )
                except Exception:
                    results = []
                state = next((item["state"] for item in results if item["record_id"] == record_id), None)
                cleanup_failed = state != "succeeded"
            else:
                try:
                    cleanup = self.fixtures.cleanup(spec.fixture_ref, spec.namespace)
                    cleanup_failed = not cleanup.ok
                except Exception:
                    cleanup_failed = True
        with contextlib.suppress(Exception):
            await self.contexts.close(context_key)
        with contextlib.suppress(Exception):
            await self.runtime.close_session(
                session_key,
                reason="unknown_outcome" if hooks.unknown_commands else "completed",
                quarantine=bool(hooks.unknown_commands),
            )
        tainted_by_human = bool(self.runtime.control_state(context_key).get("tainted_by_human", False))
        exec_done = time.perf_counter()
        total_wall = round(max(0.0, exec_done - exec_started), 4)
        phase_durations = {
            "prepare_s": round(max(0.0, prepare_done - exec_started), 4),
            "execute_s": round(max(0.0, run_done - run_started), 4),
            "finalize_s": round(max(0.0, exec_done - run_done), 4),
        }
        outcome = ExecutionOutcome(
            execution_id=spec.execution_id,
            status=run_result.status.value,
            verdict=run_result.verdict.value if run_result.verdict else None,
            gate=gate.result.value,
            gate_reasons=list(gate.reasons),
            reasons=list(run_result.reasons)
            + (["cleanup_failed"] if cleanup_failed else [])
            + (["provisional"] if spec.provisional else [])
            + (["healed"] if healed else [])
            + (["tainted_by_human"] if tainted_by_human else []),
            capability=capability.as_dict(),
            steps=[
                {
                    "node_id": step.node_id,
                    "kind": step.kind,
                    "status": step.status,
                    "detail": step.detail,
                }
                for step in bundle.steps
            ],
            assertion_results=list(bundle.assertion_results),
            completion=completion,
            trace_refs=list(bundle.trace_refs),
            unknown_commands=list(hooks.unknown_commands),
            cleanup_failed=cleanup_failed,
            outcome_probe=outcome_probe,
            degraded=bundle.degraded,
            policy_versions=list(bundle.policy_versions),
            healing_records=healing_records,
            model_calls=list(ledger.records),
            tainted_by_human=tainted_by_human,
            execution_wall_time_seconds=total_wall,
            phase_durations=phase_durations,
            observation_steps=bundle.observation_steps,
            image_escalations=bundle.image_escalations,
            image_calls=bundle.image_calls,
            cascade_total_steps=bundle.cascade_total_steps,
            cascade_escalations=bundle.cascade_escalations,
        )
        return outcome

    def _build_healer(self, spec: ExecutionSpec, models: AgentModels) -> Healer | None:
        if spec.policy != "replay_healing" or spec.healing_profile is None:
            return None
        return build_healer(spec.healing_profile, decision=models.decision, generative=models.generative)

    @staticmethod
    def _healing_guards_ok(records: list[HealingRecord]) -> bool:
        recovered = [record for record in records if record.decision == HealingDecision.RECOVERED]
        if not recovered:
            return False
        for record in recovered:
            if not record.guard_checks:
                return False
            if record.postconditions_ok is False:
                return False
            if record.actor == HealingActor.ACTION and record.dispatch_outcome != "succeeded":
                return False
        return True

    def _terminal(
        self,
        spec: ExecutionSpec,
        status: ExecutionStatus,
        verdict: str | None,
        gate: str | None,
        reasons: list[str],
        capability: dict[str, Any],
        steps: list[dict[str, Any]],
        completion: CompletionOutcome,
        assertion_results: list[AssertionResult],
        trace_refs: list[str],
    ) -> ExecutionOutcome:
        return ExecutionOutcome(
            execution_id=spec.execution_id,
            status=status.value,
            verdict=verdict,
            gate=gate,
            gate_reasons=[],
            reasons=reasons,
            capability=capability,
            steps=steps,
            assertion_results=assertion_results,
            completion=completion,
            trace_refs=trace_refs,
            unknown_commands=[],
        )


class MissingParameterError(ValueError):
    pass


def outcome_to_dict(outcome: ExecutionOutcome) -> dict[str, Any]:
    return {
        "execution_id": str(outcome.execution_id),
        "status": outcome.status,
        "verdict": outcome.verdict,
        "gate": outcome.gate,
        "gate_reasons": list(outcome.gate_reasons),
        "reasons": list(outcome.reasons),
        "capability": outcome.capability,
        "steps": outcome.steps,
        "assertion_results": [result.model_dump(mode="json") for result in outcome.assertion_results],
        "completion": {
            "complete": outcome.completion.complete,
            "proof_valid": outcome.completion.proof_valid,
            "missing_nodes": list(outcome.completion.missing_nodes),
            "missing_receipts": list(outcome.completion.missing_receipts),
            "reasons": list(outcome.completion.reasons),
        },
        "trace_refs": list(outcome.trace_refs),
        "unknown_commands": list(outcome.unknown_commands),
        "cleanup_failed": outcome.cleanup_failed,
        "outcome_probe": outcome.outcome_probe,
        "degraded": outcome.degraded,
        "policy_versions": list(outcome.policy_versions),
        "healing_records": [record.model_dump(mode="json") for record in outcome.healing_records],
        "model_calls": [record.model_dump(mode="json") for record in outcome.model_calls],
        "tainted_by_human": outcome.tainted_by_human,
        "execution_wall_time_seconds": outcome.execution_wall_time_seconds,
        "phase_durations": dict(outcome.phase_durations),
        "observation_steps": outcome.observation_steps,
        "image_escalations": outcome.image_escalations,
        "image_calls": outcome.image_calls,
        "cascade_total_steps": outcome.cascade_total_steps,
        "cascade_escalations": outcome.cascade_escalations,
    }


def outcome_from_dict(data: dict[str, Any]) -> ExecutionOutcome:
    completion = data.get("completion", {})
    return ExecutionOutcome(
        execution_id=UUID(str(data["execution_id"])),
        status=str(data["status"]),
        verdict=data.get("verdict"),
        gate=data.get("gate"),
        gate_reasons=list(data.get("gate_reasons", [])),
        reasons=list(data.get("reasons", [])),
        capability=dict(data.get("capability", {})),
        steps=list(data.get("steps", [])),
        assertion_results=[AssertionResult.model_validate(item) for item in data.get("assertion_results", [])],
        completion=CompletionOutcome(
            complete=bool(completion.get("complete", False)),
            proof_valid=bool(completion.get("proof_valid", False)),
            missing_nodes=tuple(completion.get("missing_nodes", [])),
            missing_receipts=tuple(completion.get("missing_receipts", [])),
            reasons=tuple(completion.get("reasons", [])),
        ),
        trace_refs=list(data.get("trace_refs", [])),
        unknown_commands=list(data.get("unknown_commands", [])),
        cleanup_failed=bool(data.get("cleanup_failed", False)),
        outcome_probe=data.get("outcome_probe"),
        degraded=bool(data.get("degraded", False)),
        policy_versions=list(data.get("policy_versions", [])),
        healing_records=[HealingRecord.model_validate(item) for item in data.get("healing_records", [])],
        model_calls=[ModelCallRecord.model_validate(item) for item in data.get("model_calls", [])],
        tainted_by_human=bool(data.get("tainted_by_human", False)),
        execution_wall_time_seconds=float(data.get("execution_wall_time_seconds", 0.0) or 0.0),
        phase_durations={str(k): float(v) for k, v in (data.get("phase_durations") or {}).items()},
        observation_steps=int(data.get("observation_steps", 0) or 0),
        image_escalations=int(data.get("image_escalations", 0) or 0),
        image_calls=int(data.get("image_calls", 0) or 0),
        cascade_total_steps=int(data.get("cascade_total_steps", 0) or 0),
        cascade_escalations=int(data.get("cascade_escalations", 0) or 0),
    )


def resolve_parameters(case: CaseContent, parameters: dict[str, str]) -> CaseContent:
    document = case.model_dump(mode="json")
    for name, definition in case.parameter_defs.items():
        if definition.required and name not in parameters:
            raise MissingParameterError(name)
    _substitute(document.get("nodes", []), parameters)
    for postcondition in document.get("postcondition_defs", {}).values():
        _substitute_condition(postcondition.get("condition", {}), parameters)
    return CaseContent.model_validate(document)


def _substitute(nodes: list[dict[str, Any]], parameters: dict[str, str]) -> None:
    for node in nodes:
        value = node.get("value")
        if isinstance(value, dict):
            node["value"] = _substitute_expr(value, parameters)
        target = node.get("target")
        if isinstance(target, dict):
            _substitute_target(target, parameters)
        probe = node.get("probe")
        if isinstance(probe, dict):
            _substitute_condition(probe, parameters)
        condition = node.get("condition")
        if isinstance(condition, dict):
            _substitute_condition(condition, parameters)
        for assertion in node.get("assertions", []):
            _substitute_assertion(assertion, parameters)
        _substitute(node.get("then_nodes", []), parameters)
        _substitute(node.get("else_nodes", []), parameters)
        _substitute(node.get("body", []), parameters)


def _substitute_assertion(assertion: dict[str, Any], parameters: dict[str, str]) -> None:
    if isinstance(assertion.get("expected"), dict):
        assertion["expected"] = _substitute_expr(assertion["expected"], parameters)
    if isinstance(assertion.get("target"), dict):
        _substitute_target(assertion["target"], parameters)


def _substitute_target(target: dict[str, Any], parameters: dict[str, str]) -> None:
    scope = target.get("entity_scope")
    if isinstance(scope, dict) and isinstance(scope.get("value"), dict):
        scope["value"] = _substitute_expr(scope["value"], parameters)


def _substitute_condition(condition: dict[str, Any], parameters: dict[str, str]) -> None:
    if isinstance(condition.get("expected"), dict):
        condition["expected"] = _substitute_expr(condition["expected"], parameters)
    if isinstance(condition.get("target"), dict):
        _substitute_target(condition["target"], parameters)
    for child in condition.get("conditions", []):
        _substitute_condition(child, parameters)
    if isinstance(condition.get("condition"), dict):
        _substitute_condition(condition["condition"], parameters)


def _substitute_expr(expr: dict[str, Any], parameters: dict[str, str]) -> dict[str, Any]:
    if expr.get("kind") == "parameter":
        name = expr.get("name", "")
        if name not in parameters:
            raise MissingParameterError(name)
        return {"kind": "literal", "value": parameters[name]}
    return expr


def _execution_status(aborted_reason: str | None) -> ExecutionStatus:
    if aborted_reason is None or aborted_reason.startswith("policy_stop"):
        return ExecutionStatus.SUCCEEDED
    if "control_cancelled" in aborted_reason:
        return ExecutionStatus.CANCELLED
    return ExecutionStatus.ERROR


def _expects_absence(assertion: Any) -> bool:
    from agentqa.contracts.verification import Comparator

    expected = assertion.expected
    value = expected.value if isinstance(expected, LiteralValue) else None
    if assertion.comparator in (Comparator.COUNT_EQUALS, Comparator.COUNT_GREATER_OR_EQUAL) and value == 0:
        return True
    return assertion.comparator in (Comparator.VISIBLE, Comparator.EXISTS) and value is False
