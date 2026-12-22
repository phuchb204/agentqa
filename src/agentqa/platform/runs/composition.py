from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

import httpx

from agentqa.agent.history import ActionHistory
from agentqa.agent.observation.hybrid import CapabilityGate, HybridPolicy
from agentqa.agent.observation.semantic import RawCandidate, RawScene, SemanticObservationBuilder, semantic_payload
from agentqa.agent.observation.vision import VisionObservationBuilder, render_set_of_marks, vision_payload
from agentqa.agent.planning.observation import AgentObservation
from agentqa.agent.planning.runner import AgentRunner, AgentRunOutcome
from agentqa.agent.policies.cascade import JevCascadePolicy
from agentqa.agent.policies.llm import LLMPolicy
from agentqa.agent.policies.profiles import CASCADE_PROFILE, LLM_PROFILE, profile_for
from agentqa.agent.policies.values import ValueGenerator, ValueResolver
from agentqa.agent.replay.runner import ActionOutcomeView, StepRecord
from agentqa.contracts.canonical import digest_artifact_bytes, digest_content
from agentqa.contracts.case import ActionNode, CaseContent, CheckpointNode
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.healing import HealingRecord
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.models import (
    DecisionRequest,
    DecisionResult,
    GenerationRequest,
    GenerationResult,
    MessagePurpose,
    ModelCallOutcome,
    ModelCallRecord,
    ProviderRoute,
)
from agentqa.contracts.observation import Actionability, Modality, VisionViewport
from agentqa.contracts.policies import PolicyKind, RunMode, validate_mode_policy_modality
from agentqa.contracts.ports import DecisionModelPort, GenerativeModelPort
from agentqa.contracts.verification import AssertionResult
from agentqa.models.usage import CallLedger
from agentqa.platform.cache.service import CacheOutcome, CacheState, DecisionCacheService, parts_from_decision
from agentqa.platform.providers.resolver import ProviderResolver
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.scope import set_scope


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _error_code(exc: Exception) -> ErrorCode | None:
    code = getattr(exc, "code", None)
    return code if isinstance(code, ErrorCode) else None


class LedgeredGenerative:
    def __init__(self, inner: GenerativeModelPort, ledger: CallLedger, *, route: ProviderRoute | None = None) -> None:
        self._inner = inner
        self._ledger = ledger
        self._route = route
        self._requested_model = str(getattr(inner, "_model", "") or "unknown")
        self._provider_id = getattr(inner, "provider_id", None)
        self._connection_id = getattr(inner, "connection_id", None)
        self._driver = getattr(inner, "driver", None)

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        started = _utc_now()
        try:
            result = await self._inner.generate(request)
        except Exception as exc:
            self._ledger.record(
                ModelCallRecord(
                    call_id=uuid4(),
                    purpose=request.purpose,
                    requested_model=self._requested_model,
                    route=self._route,
                    provider_id=self._provider_id,
                    connection_id=self._connection_id,
                    driver=self._driver,
                    outcome=ModelCallOutcome.FAILED,
                    error_code=_error_code(exc),
                    started_at=started,
                    ended_at=_utc_now(),
                )
            )
            raise
        self._ledger.record(
            ModelCallRecord(
                call_id=uuid4(),
                purpose=request.purpose,
                requested_model=self._requested_model,
                resolved_model=result.model_resolved or result.model,
                route=result.route or self._route,
                provider_id=result.provider_id or self._provider_id,
                connection_id=result.connection_id or self._connection_id,
                driver=self._driver,
                usage=result.usage,
                outcome=ModelCallOutcome.SUCCEEDED,
                started_at=started,
                ended_at=_utc_now(),
            )
        )
        return result


class LedgeredDecision:
    def __init__(self, inner: DecisionModelPort, ledger: CallLedger) -> None:
        self._inner = inner
        self._ledger = ledger
        self._requested_model = str(getattr(inner, "_model", "") or "unknown")
        self._route = getattr(inner, "route", None)
        self._provider_id = getattr(inner, "provider_id", None)
        self._connection_id = getattr(inner, "connection_id", None)
        self._driver = getattr(inner, "driver", None)
        self._decision_mode = getattr(inner, "decision_mode", None)

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        started = _utc_now()
        try:
            result = await self._inner.decide(request)
        except Exception as exc:
            self._ledger.record(
                ModelCallRecord(
                    call_id=uuid4(),
                    purpose=MessagePurpose.DECIDE,
                    requested_model=self._requested_model,
                    route=self._route,
                    provider_id=self._provider_id,
                    connection_id=self._connection_id,
                    driver=self._driver,
                    decision_mode=self._decision_mode,
                    outcome=ModelCallOutcome.FAILED,
                    error_code=_error_code(exc),
                    started_at=started,
                    ended_at=_utc_now(),
                )
            )
            raise
        self._ledger.record(
            ModelCallRecord(
                call_id=uuid4(),
                purpose=MessagePurpose.DECIDE,
                requested_model=self._requested_model,
                resolved_model=result.model,
                route=self._route,
                provider_id=result.provider_id or self._provider_id,
                connection_id=result.connection_id or self._connection_id,
                driver=self._driver,
                decision_mode=result.decision_mode or self._decision_mode,
                usage=result.usage,
                outcome=ModelCallOutcome.SUCCEEDED,
                started_at=started,
                ended_at=_utc_now(),
            )
        )
        return result


class CachedDecision:
    def __init__(
        self,
        inner: DecisionModelPort,
        cache: DecisionCacheService,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        run_id: UUID | None = None,
        bypass: bool = False,
        profile_version: str = "1",
    ) -> None:
        self._inner = inner
        self._cache = cache
        self._factory = create_session_factory(cache.engine)
        self._workspace_id = workspace_id
        self._principal_id = principal_id
        self._run_id = run_id
        self._bypass = bypass
        self._profile_version = profile_version
        self._model = str(getattr(inner, "_model", getattr(inner, "_requested_model", "")) or "unknown")
        self.route = getattr(inner, "route", getattr(inner, "_route", None))
        self.provider_id = getattr(inner, "provider_id", getattr(inner, "_provider_id", None))
        self.connection_id = getattr(inner, "connection_id", getattr(inner, "_connection_id", None))
        self.driver = getattr(inner, "driver", getattr(inner, "_driver", None))
        self.decision_mode = getattr(inner, "decision_mode", getattr(inner, "_decision_mode", None))

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        route_str = (
            self.route.value
            if self.route is not None and hasattr(self.route, "value")
            else str(self.route or self.provider_id or "byok")
        )
        mode_str = (
            self.decision_mode.value
            if self.decision_mode is not None and hasattr(self.decision_mode, "value")
            else str(self.decision_mode or "")
        )
        parts = parts_from_decision(
            workspace_id=self._workspace_id,
            route=route_str,
            requested_model=self._model,
            resolved_model=None,
            question_digest_material=[question.model_dump(mode="json") for question in request.questions],
            input_digest_material=request.state,
            prompt_ref="decision/v1",
            profile_version=self._profile_version,
            settings={"decision_mode": mode_str},
        )

        async def lookup() -> CacheOutcome:
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=self._principal_id, workspace_id=self._workspace_id)
                return await self._cache.lookup(
                    session,
                    parts,
                    bypass=self._bypass,
                    run_id=self._run_id,
                    reason="cache_bypass" if self._bypass else None,
                )

        outcome = await self._cache.run_db(lookup)
        if outcome.state is CacheState.HIT and outcome.payload is not None:
            return DecisionResult.model_validate(outcome.payload)
        result = await self._inner.decide(request)

        async def store() -> None:
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=self._principal_id, workspace_id=self._workspace_id)
                await self._cache.store(session, parts, result.model_dump(mode="json"))

        if not self._bypass:
            await self._cache.run_db(store)
        return result


def ledgered_composition(composition: AgentModels, ledger: CallLedger) -> AgentModels:
    generative_route = getattr(composition.generative, "route", None)
    return AgentModels(
        generative=LedgeredGenerative(composition.generative, ledger, route=generative_route)
        if composition.generative is not None
        else None,
        decision=LedgeredDecision(composition.decision, ledger) if composition.decision is not None else None,
        value_generator=composition.value_generator,
    )


async def resolve_agent_models(
    resolver: ProviderResolver,
    *,
    workspace_id: UUID | None = None,
    principal_id: UUID | None = None,
    llm_connection_id: UUID | None = None,
    llm_model_id: str | None = None,
    decision_connection_id: UUID | None = None,
    decision_model_id: str | None = None,
    ledger: CallLedger | None = None,
    client: httpx.AsyncClient | None = None,
    image_loader=None,
    value_generator: ValueGenerator | None = None,
) -> AgentModels:
    resolved_llm, resolved_decision = await resolver.resolve_pair(
        workspace_id=workspace_id,
        principal_id=principal_id,
        llm_connection_id=llm_connection_id,
        llm_model_id=llm_model_id,
        decision_connection_id=decision_connection_id,
        decision_model_id=decision_model_id,
        ledger=ledger,
        client=client,
        image_loader=image_loader,
    )
    return AgentModels(
        generative=resolved_llm.model if resolved_llm is not None else None,
        decision=resolved_decision.model if resolved_decision is not None else None,
        value_generator=value_generator,
    )


@dataclass
class AgentModels:
    generative: GenerativeModelPort | None = None
    decision: DecisionModelPort | None = None
    value_generator: ValueGenerator | None = None


@dataclass
class RunBundle:
    steps: list[StepRecord] = field(default_factory=list)
    visited_nodes: list[str] = field(default_factory=list)
    branch_decisions: dict[str, str] = field(default_factory=dict)
    checkpoint_receipts: set[str] = field(default_factory=set)
    assertion_results: list[AssertionResult] = field(default_factory=list)
    trace_refs: list[str] = field(default_factory=list)
    aborted_reason: str | None = None
    degraded: bool = False
    policy_versions: list[str] = field(default_factory=list)
    healing_records: list[HealingRecord] = field(default_factory=list)
    captures: dict[str, object] = field(default_factory=dict)
    visited_instances: list[str] = field(default_factory=list)
    observation_steps: int = 0
    image_escalations: int = 0
    image_calls: int = 0
    cascade_total_steps: int = 0
    cascade_escalations: int = 0


class CoordinatorHooksPort(Protocol):
    async def current_scene_version(self) -> int: ...

    async def scene(self) -> list[Any]: ...

    async def dispatch_action(self, node: ActionNode, scene_version: int) -> ActionOutcomeView: ...

    async def evaluate_checkpoint(self, node: CheckpointNode) -> list[AssertionResult]: ...

    async def record_trace(self, label: str) -> str: ...


class _AgentHooks:
    def __init__(
        self,
        coordinator: Any,
        spec: Any,
        hooks: CoordinatorHooksPort,
        *,
        modality: Modality,
        case: CaseContent,
        taint: TaintRegistry | None,
        hybrid_policy: HybridPolicy | None = None,
    ) -> None:
        self._coordinator = coordinator
        self._spec = spec
        self._hooks = hooks
        self._modality = modality
        self._case = case
        self._builder = SemanticObservationBuilder(taint=taint)
        self._vision_builder = VisionObservationBuilder()
        self._hybrid_policy = hybrid_policy
        self._hint_target: TargetDescriptor | None = None
        self._hint_need_context: bool = False
        self.observation_steps: int = 0
        self.image_escalations: int = 0
        self.image_calls: int = 0

    def set_observation_hint(
        self,
        *,
        target: TargetDescriptor | None = None,
        need_more_context: bool = False,
    ) -> None:
        self._hint_target = target
        self._hint_need_context = need_more_context

    async def observe(self) -> AgentObservation:
        self.observation_steps += 1
        scene_version = await self._hooks.current_scene_version()
        meta_fn = getattr(self._hooks, "scene_with_meta", None)
        if callable(meta_fn):
            meta = await meta_fn()
            scene = meta.candidates
            page_url = meta.url
            page_title = meta.title
            viewport = VisionViewport(
                width=meta.viewport_width,
                height=meta.viewport_height,
                dpr=meta.device_scale_factor,
            )
        else:
            scene = await self._hooks.scene()
            page_url = ""
            page_title = None
            viewport = VisionViewport(width=1280, height=720, dpr=1.0)
        raw = RawScene(
            url=page_url,
            title=page_title,
            scene_version=scene_version,
            candidates=[
                RawCandidate(
                    source_id=candidate.candidate_id,
                    role=candidate.role or "unknown",
                    name=candidate.name or "",
                    text=candidate.text or "",
                    visible=bool(candidate.visible),
                    enabled=bool(candidate.enabled),
                    actionability=_actionability(candidate),
                    entity_key=candidate.entity_text,
                    attributes=dict(candidate.attributes),
                    box=getattr(candidate, "box", None),
                )
                for candidate in scene
            ],
        )
        obs_id = uuid4()
        snapshot, audit = self._builder.build(
            raw,
            observation_id=obs_id,
            version=max(scene_version, 1),
            session_key=f"exec-{self._spec.execution_id}",
            page_key="main",
        )
        capture_fn = getattr(self._hooks, "capture_vision_image", None)
        if self._modality is Modality.VISION_FIRST and callable(capture_fn):
            raw_png = await capture_fn(f"vision-{obs_id}")
            if raw_png is not None:
                vision_snap, marker_map, vision_audit = self._vision_builder.build(
                    raw,
                    screenshot=raw_png,
                    viewport=viewport,
                    observation_id=obs_id,
                    version=max(scene_version, 1),
                    session_key=f"exec-{self._spec.execution_id}",
                    page_key="main",
                )
                marked_png = render_set_of_marks(raw_png, vision_snap.marks)
                store_fn = getattr(self._hooks, "store_vision_image", None)
                image_ref = await store_fn(f"vision-{obs_id}", marked_png) if callable(store_fn) else None
                image_sha = digest_artifact_bytes(marked_png)
                if image_ref:
                    self.image_calls += 1
                marks_lookup = {mid: handle.candidate_ref for mid, handle in marker_map.entries.items()}
                return AgentObservation(
                    observation_id=obs_id,
                    scene_version=scene_version,
                    modality=Modality.VISION_FIRST,
                    candidates=list(snapshot.candidates),
                    payload=vision_payload(vision_snap),
                    truncated=False,
                    none_context_sentinel=False,
                    audit=vision_audit,
                    url=page_url,
                    title=page_title,
                    image_ref=image_ref,
                    image_media_type="image/png",
                    image_sha256=image_sha,
                    image_escalated=False,
                    escalation_reasons=[],
                    vision_marks=marks_lookup,
                )

        if self._modality is Modality.HYBRID and callable(capture_fn):
            triggers: list[str] = []
            use_image = False
            if self._hybrid_policy is not None:
                decision = self._hybrid_policy.decide(
                    target=self._hint_target,
                    candidates=list(snapshot.candidates),
                    structured_need_context=self._hint_need_context,
                )
                triggers = [trigger.value for trigger in decision.triggers]
                use_image = decision.use_image
            else:
                temp_policy = HybridPolicy(CapabilityGate(), model="__unverified__")
                raw_triggers = temp_policy._triggers(
                    self._hint_target,
                    list(snapshot.candidates),
                    self._hint_need_context,
                )
                triggers = [trigger.value for trigger in raw_triggers]
                use_image = bool(raw_triggers)
            if use_image:
                raw_png = await capture_fn(f"hybrid-{obs_id}")
                if raw_png is not None:
                    vision_snap, marker_map, _ = self._vision_builder.build(
                        raw,
                        screenshot=raw_png,
                        viewport=viewport,
                        observation_id=obs_id,
                        version=max(scene_version, 1),
                        session_key=f"exec-{self._spec.execution_id}",
                        page_key="main",
                    )
                    marked_png = render_set_of_marks(raw_png, vision_snap.marks)
                    store_fn = getattr(self._hooks, "store_vision_image", None)
                    image_ref = await store_fn(f"hybrid-{obs_id}", marked_png) if callable(store_fn) else None
                    image_sha = digest_artifact_bytes(marked_png)
                    if image_ref:
                        self.image_escalations += 1
                        self.image_calls += 1
                    marks_lookup = {mid: handle.candidate_ref for mid, handle in marker_map.entries.items()}
                    payload = semantic_payload(snapshot)
                    payload["image_escalated"] = True
                    payload["escalation_reasons"] = triggers
                    return AgentObservation(
                        observation_id=obs_id,
                        scene_version=scene_version,
                        modality=Modality.HYBRID,
                        candidates=list(snapshot.candidates),
                        payload=payload,
                        truncated=snapshot.budget.truncated,
                        none_context_sentinel=snapshot.budget.none_context_sentinel,
                        audit=audit,
                        url=page_url,
                        title=page_title,
                        image_ref=image_ref,
                        image_media_type="image/png",
                        image_sha256=image_sha,
                        image_escalated=True,
                        escalation_reasons=triggers,
                        vision_marks=marks_lookup,
                    )

        return AgentObservation(
            observation_id=snapshot.observation_id,
            scene_version=scene_version,
            modality=self._modality,
            candidates=list(snapshot.candidates),
            payload=semantic_payload(snapshot),
            truncated=snapshot.budget.truncated,
            none_context_sentinel=snapshot.budget.none_context_sentinel,
            audit=audit,
            url=page_url,
            title=page_title,
        )

    async def dispatch(self, action: ActionNode, scene_version: int) -> ActionOutcomeView:
        return await self._hooks.dispatch_action(action, scene_version)

    async def evaluate_checkpoints(self) -> list[tuple[str, list[AssertionResult]]]:
        evaluations: list[tuple[str, list[AssertionResult]]] = []
        for node in self._case.nodes:
            if isinstance(node, CheckpointNode):
                results = await self._hooks.evaluate_checkpoint(node)
                evaluations.append((node.id, results))
        return evaluations

    async def record_trace(self, label: str) -> str:
        return await self._hooks.record_trace(label)


def build_policy(composition: AgentModels, policy_kind: PolicyKind, *, profile=None):
    if policy_kind is PolicyKind.JEV_CASCADE:
        if composition.decision is None:
            return None
        fallback = LLMPolicy(composition.generative, profile=LLM_PROFILE) if composition.generative else None
        return JevCascadePolicy(composition.decision, profile=profile or CASCADE_PROFILE, fallback=fallback)
    if composition.generative is None:
        return None
    return LLMPolicy(composition.generative, profile=profile or LLM_PROFILE)


async def run_agent_bundle(
    coordinator: Any,
    spec: Any,
    hooks: CoordinatorHooksPort,
    *,
    case: CaseContent,
    composition: AgentModels,
    taint: TaintRegistry | None = None,
) -> RunBundle:
    policy_kind = PolicyKind(spec.policy)
    modality = Modality(spec.observation_mode)
    validate_mode_policy_modality(RunMode.AGENT, policy_kind, modality)
    profile = profile_for(policy_kind)
    policy = build_policy(composition, policy_kind, profile=profile)
    if policy is None:
        return RunBundle(aborted_reason="agent_models_unavailable")
    history = ActionHistory(run_snapshot_digest=spec.snapshot_digest or digest_content(case))
    resolver = ValueResolver(
        generator=composition.value_generator,
        generator_allowed=composition.value_generator is not None,
    )
    agent_hooks = _AgentHooks(coordinator, spec, hooks, modality=modality, case=case, taint=taint)
    runner = AgentRunner(
        case,
        hooks=agent_hooks,
        policy=policy,
        profile=profile,
        value_resolver=resolver,
        history=history,
        parameters=dict(spec.parameters),
    )
    outcome = await runner.run()
    bundle = bundle_from_agent(outcome)
    bundle.observation_steps = agent_hooks.observation_steps
    bundle.image_escalations = agent_hooks.image_escalations
    bundle.image_calls = agent_hooks.image_calls
    bundle.cascade_total_steps = int(getattr(policy, "total_steps", 0))
    bundle.cascade_escalations = int(getattr(policy, "escalations", 0))
    return bundle


def bundle_from_agent(outcome: AgentRunOutcome) -> RunBundle:
    return RunBundle(
        steps=list(outcome.steps),
        visited_nodes=list(dict.fromkeys(outcome.visited_nodes)),
        checkpoint_receipts=set(outcome.checkpoint_receipts),
        assertion_results=list(outcome.assertion_results),
        trace_refs=list(outcome.trace_refs),
        aborted_reason=outcome.aborted_reason,
        degraded=outcome.degraded,
        policy_versions=list(outcome.policy_versions),
    )


def bundle_from_replay(replay: Any) -> RunBundle:
    return RunBundle(
        steps=list(replay.steps),
        visited_nodes=list(replay.visited_nodes),
        branch_decisions=dict(replay.branch_decisions),
        checkpoint_receipts=set(replay.checkpoint_receipts),
        assertion_results=list(replay.assertion_results),
        trace_refs=list(replay.trace_refs),
        aborted_reason=replay.aborted_reason,
        degraded=False,
        policy_versions=[],
        healing_records=list(getattr(replay, "healing_records", [])),
        captures=dict(getattr(replay, "captures", {})),
        visited_instances=list(getattr(replay, "visited_instances", [])),
    )


def _actionability(candidate) -> Actionability:
    if not candidate.enabled:
        return Actionability.DISABLED
    if not candidate.visible:
        return Actionability.OFFSCREEN
    return Actionability.ACTIONABLE
