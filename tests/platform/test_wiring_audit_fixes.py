from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
import sqlalchemy as sa
from tests.support.p22 import terminal_run
from tests.support.platform import service_workspace
from tests.support.postgres import scoped_transaction

from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.models import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionMode,
    DecisionRequest,
    DecisionResult,
    GenerationRequest,
    GenerationResult,
    MessagePurpose,
    ModelCallOutcome,
    ToolCallSpec,
    Usage,
)
from agentqa.contracts.ports import DecisionModelPort, GenerativeModelPort
from agentqa.contracts.providers import WireProtocol
from agentqa.platform.api.events import _snapshot_state
from agentqa.platform.cache.service import DecisionCacheService
from agentqa.platform.frames import DynamicSupervisorFrameClient, FrameEndpoint
from agentqa.platform.providers.resolver import ResolvedDecision, ResolvedGenerative
from agentqa.platform.runs.composition import CachedDecision
from agentqa.platform.runs.embedded_worker import EmbeddedLocalWorker
from agentqa.platform.runs.service import DraftSubmitRequest
from agentqa.platform.runs.worker import RunWorker
from agentqa.platform.runs.worker_daemon import RemoteCoordinator
from agentqa.platform.storage import tables
from agentqa.platform.storage.roles import ROLE_API, ROLE_WORKER
from agentqa.platform.usage.service import UsageLedgerService

pytestmark = pytest.mark.asyncio


class CountingDecisionModel(DecisionModelPort):
    def __init__(self, choice: str = "c0") -> None:
        self._model = "gemini-decision-1"
        self.provider_id = "google_gemini_decision"
        self.decision_mode = DecisionMode.NATIVE_SYSTEMONE
        self.calls = 0
        self._choice = choice

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        self.calls += 1
        return DecisionResult(
            model=self._model,
            answers={
                q.question_id: ChoiceAnswer(choice=self._choice, confidence=0.92, probabilities={self._choice: 0.92})
                for q in request.questions
            },
            usage=Usage(input_tokens=20, output_tokens=5),
            provider_id=self.provider_id,
            decision_mode=self.decision_mode,
        )


class StubGenerativeModel(GenerativeModelPort):
    def __init__(self, replies: list[GenerationResult]) -> None:
        self._model = "stub-llm-1"
        self.provider_id = "openai"
        self._replies = list(replies)
        self.requests: list[GenerationRequest] = []

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        self.requests.append(request)
        if self._replies:
            return self._replies.pop(0)
        return GenerationResult(model=self._model, raw_text="Xong.", usage=Usage(input_tokens=10, output_tokens=5))


async def test_usage_start_call_accepts_byok_route_none(runtime) -> None:
    user_id, _username, workspace_id = await service_workspace(runtime)
    usage = UsageLedgerService()
    async with scoped_transaction(
        runtime.engines[ROLE_API], principal_id=user_id, workspace_id=workspace_id
    ) as session:
        call_id = await usage.start_call(
            session,
            workspace_id=workspace_id,
            route=None,
            purpose=MessagePurpose.DECIDE,
            requested_model="gemini-decision-1",
            provider_id="google_gemini_decision",
        )
        await usage.settle_call(
            session,
            workspace_id=workspace_id,
            call_id=call_id,
            outcome=ModelCallOutcome.SUCCEEDED,
            usage=Usage(input_tokens=10, output_tokens=2),
            resolved_model="gemini-decision-1",
        )
        row = (await session.execute(sa.select(tables.model_calls).where(tables.model_calls.c.id == call_id))).one()
        assert row.route == "google_gemini_decision"
        assert row.record_state == "settled"


@pytest.mark.parametrize("dispatch_db", [False, True])
async def test_cached_decision_hits_on_second_identical_request(runtime, dispatch_db) -> None:
    user_id, _username, workspace_id = await service_workspace(runtime)
    inner = CountingDecisionModel(choice="pair-1")
    operations = []

    async def dispatch(operation):
        operations.append(operation.__name__)
        return await operation()

    cache = DecisionCacheService(runtime.engines[ROLE_API], dispatch=dispatch if dispatch_db else None)
    wrapped = CachedDecision(
        inner,
        cache,
        workspace_id=workspace_id,
        principal_id=user_id,
        profile_version="default",
    )
    req = DecisionRequest(
        state={"goal": "Nhấn đăng nhập", "candidates": [{"id": "pair-1", "name": "Đăng nhập"}]},
        questions=[
            ChoiceQuestion(
                question_id="next_action",
                instructions="Chọn hành động tiếp theo",
                criteria={"pair-1": "click Đăng nhập", "none": "none"},
            )
        ],
    )
    first = await wrapped.decide(req)
    second = await wrapped.decide(req)
    assert first.answers["next_action"].choice == "pair-1"
    assert second.answers["next_action"].choice == "pair-1"
    assert inner.calls == 1
    assert operations == (["lookup", "store", "lookup"] if dispatch_db else [])


async def test_browser_decide_action_uses_decision_cache(runtime) -> None:
    user_id, _username, workspace_id = await service_workspace(runtime)
    decision_model = CountingDecisionModel(choice="c0")

    class FakeBrowserEngine:
        async def agent_snapshot(self, _ws_key: str) -> dict[str, Any]:
            return {
                "url": "https://example.test/login",
                "title": "Login",
                "elements": [{"tag": "button", "role": "button", "name": "Đăng nhập", "selector": "#login"}],
            }

    class FakeResolver:
        async def resolve_decision(self, **_kwargs: Any) -> ResolvedDecision:
            return ResolvedDecision(
                model=decision_model,
                provider_id="google_gemini_decision",
                model_id="gemini-decision-1",
                connection_id=uuid4(),
                driver=WireProtocol.GOOGLE_GEMINI,
                decision_mode=DecisionMode.NATIVE_SYSTEMONE,
                source="workspace_binding",
            )

    runtime.chat_tools._browser_engine = FakeBrowserEngine()
    runtime.chat_tools._provider_resolver = FakeResolver()

    first = await runtime.chat_tools.execute(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        tool_name="browser_decide_action",
        arguments={"goal": "Nhấn nút Đăng nhập"},
    )
    second = await runtime.chat_tools.execute(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        tool_name="browser_decide_action",
        arguments={"goal": "Nhấn nút Đăng nhập"},
    )
    assert first.ok is True
    assert first.raw_result["cache_hit"] is False
    assert first.raw_result["choice"] == "c0"
    assert second.ok is True
    assert second.raw_result["cache_hit"] is True
    assert second.raw_result["choice"] == "c0"
    assert decision_model.calls == 1


async def test_chat_tools_compare_runs_and_healing_candidates_and_error_wrapping(runtime) -> None:
    user_id, workspace_id, run_a = await terminal_run(runtime, verdict="passed", gate="passed")
    _, _, run_b = await terminal_run(runtime, verdict="failed", gate="refused", workspace=(user_id, workspace_id))

    compared = await runtime.chat_tools.execute(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        tool_name="compare_runs",
        arguments={"baseline_run_id": str(run_a), "candidate_run_id": str(run_b)},
    )
    assert compared.ok is True
    assert "denominators" in compared.raw_result["comparison"]
    assert "provenance" in compared.raw_result["comparison"]

    healing = await runtime.chat_tools.execute(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        tool_name="get_healing_candidates",
        arguments={"run_id": str(run_b)},
    )
    assert healing.ok is True
    assert healing.raw_result["candidates"] == []

    scripted = StubGenerativeModel(
        [
            GenerationResult(
                model="stub-llm-1",
                raw_text="",
                tool_calls=[
                    ToolCallSpec(
                        call_id="tc-1",
                        name="list_workspace_resources",
                        arguments={},
                    ),
                    ToolCallSpec(
                        call_id="tc-2",
                        name="get_run_report",
                        arguments={"run_id": "not-a-uuid"},
                    ),
                ],
                usage=Usage(input_tokens=30, output_tokens=15),
            ),
            GenerationResult(
                model="stub-llm-1",
                raw_text="Đã xử lý cả 2 tool an toàn.",
                usage=Usage(input_tokens=40, output_tokens=12),
            ),
        ]
    )
    runtime.chat._default_model = scripted
    session = await runtime.chat.create_session(
        workspace_id=workspace_id,
        principal_id=user_id,
        title="Kiểm tra multi-tool",
        profile_slug="build",
    )
    turn = await runtime.chat.send_message(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        session_id=session.session_id,
        content="Liệt kê tài nguyên và kiểm tra run không hợp lệ",
    )
    tool_results = [part for msg in turn.messages for part in msg.parts if part.type == "tool_result"]
    assert len(tool_results) == 2
    by_name = {part.data["tool_name"]: part.data for part in tool_results}
    assert by_name["list_workspace_resources"]["ok"] is True
    assert by_name["get_run_report"]["ok"] is False


async def test_replay_healing_worker_loads_default_cascade_profile_and_draft_policy(runtime) -> None:
    user_id, _username, workspace_id = await service_workspace(runtime)
    case_entity = await runtime.revisions.create_entity(
        workspace_id=workspace_id,
        principal_id=user_id,
        kind="case",
        logical_key="heal_demo_case",
    )
    app_entity = await runtime.revisions.create_entity(
        workspace_id=workspace_id,
        principal_id=user_id,
        kind="environment",
        logical_key="heal_app",
    )
    env_rev = await runtime.revisions.promote_content(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        kind="environment",
        entity_id=app_entity.id,
        content={
            "schema_version": "environment/1",
            "base_url": "http://127.0.0.1:8080",
            "network_profile": "local",
            "fixture_refs": ["taskboard@1"],
        },
    )
    case_doc = {
        "schema_version": "case/1",
        "logical_key": "heal_demo_case",
        "title": "Test heal",
        "goal": "Kiểm tra self-healing",
        "requirements": [],
        "source_defs": {},
        "postcondition_defs": {},
        "parameter_defs": {},
        "nodes": [
            {
                "id": "n1",
                "kind": "action",
                "operation": "navigate",
                "value": {"kind": "literal", "value": "/"},
                "side_effect": "read",
            }
        ],
        "completion": {"required_nodes": ["n1"], "required_assertions": []},
    }
    receipt = await runtime.runs.submit_draft(
        DraftSubmitRequest(
            workspace_id=workspace_id,
            principal_id=user_id,
            actor="tester",
            idempotency_key=f"draft-heal-{uuid4().hex}",
            case_id=case_entity.id,
            content=case_doc,
            environment_revision_id=env_rev.revision_id,
            policy="replay_healing",
        )
    )
    async with scoped_transaction(
        runtime.engines[ROLE_API], principal_id=user_id, workspace_id=workspace_id
    ) as session:
        exec_row = (
            await session.execute(sa.select(tables.executions.c.id).where(tables.executions.c.run_id == receipt.run_id))
        ).one()
    worker = RunWorker(
        queue=AsyncMock(),
        coordinator=AsyncMock(),
        recorder=AsyncMock(),
        engine=runtime.engines[ROLE_WORKER],
        principal_id=user_id,
        workspace_id=workspace_id,
    )
    spec = await worker._load(exec_row.id)
    assert spec.policy == "replay_healing"
    assert spec.healing_profile is not None
    assert spec.healing_profile.ranker is RankerKind.CASCADE
    assert spec.cache_profile == "default"


async def test_diagnostic_resolves_byok_llm_when_default_model_none(runtime) -> None:
    user_id, workspace_id, run_id = await terminal_run(runtime, verdict="failed", gate="refused")
    stub = StubGenerativeModel(
        [
            GenerationResult(
                model="gpt-5-mini",
                model_resolved="gpt-5-mini",
                raw_text='{"explanation": "Lỗi locator nút lưu.", "confidence": 0.85}',
                structured={"explanation": "Lỗi locator nút lưu.", "confidence": 0.85},
                usage=Usage(input_tokens=25, output_tokens=10),
                provider_id="openai",
            )
        ]
    )

    class FakeResolver:
        async def resolve_llm(self, **_kwargs: Any) -> ResolvedGenerative:
            return ResolvedGenerative(
                model=stub,
                provider_id="openai",
                model_id="gpt-5-mini",
                connection_id=uuid4(),
                driver=WireProtocol.OPENAI_CHAT,
                source="workspace_binding",
            )

    runtime.diagnostics._model = None
    runtime.diagnostics._provider_resolver = FakeResolver()
    view = await runtime.diagnostics.create(
        workspace_id=workspace_id,
        principal_id=user_id,
        actor="tester",
        run_id=run_id,
    )
    assert view.state == "completed"
    assert "Lỗi locator" in (view.explanation or "")
    assert view.model_call_id is not None


async def test_sse_snapshot_includes_tainted_and_logical_key() -> None:
    run_id = uuid4()
    exec_id = uuid4()
    payload = _snapshot_state(
        {
            "run_id": run_id,
            "status": "running",
            "verdict": None,
            "gate": None,
            "reasons": ["tainted_by_human"],
            "snapshot_digest": "abc",
            "last_run_seq": 3,
            "tainted_by_human": True,
            "executions": [
                {"execution_id": exec_id, "logical_key": "login_case", "status": "running", "verdict": None}
            ],
            "controls": [],
        }
    )
    assert payload is not None
    assert payload["tainted_by_human"] is True
    assert payload["executions"][0]["logical_key"] == "login_case"


async def test_dynamic_frame_client_and_remote_coordinator_serialization() -> None:
    client = DynamicSupervisorFrameClient()
    assert await client.latest_frame("run-missing") is None
    ep = FrameEndpoint(host="127.0.0.1", port=45678, token="tok")
    client.register(ep, session_key="run-1")
    assert client._client_for("run-1") is not None
    client.unregister(ep, session_key="run-1")
    assert client._client_for("run-1") is None

    profile = CalibrationProfile(profile_id="p1", version="1", ranker=RankerKind.CASCADE)
    dumped = profile.model_dump(mode="json")
    assert dumped["ranker"] == "cascade"
    assert RemoteCoordinator is not None


async def test_embedded_worker_discovers_workspaces_under_principal_scope(runtime) -> None:
    first, _, first_workspace = await service_workspace(runtime, label="first")
    second, _, second_workspace = await service_workspace(runtime, label="second")
    worker = EmbeddedLocalWorker(dsn_by_role={}, api_engine=runtime.engines[ROLE_API])
    pairs = dict(await worker._workspace_principals())
    assert pairs[first_workspace] == first
    assert pairs[second_workspace] == second


async def test_embedded_local_worker_poll_once_with_no_jobs(runtime) -> None:
    worker = EmbeddedLocalWorker(
        dsn_by_role={ROLE_API: str(runtime.engines[ROLE_API].url)},
        api_engine=runtime.engines[ROLE_API],
        frame_registry=DynamicSupervisorFrameClient(),
        supervisor_factory=lambda **_kwargs: (_ for _ in ()).throw(AssertionError("không được spawn khi không có job")),
    )
    try:
        processed = await worker.poll_once()
        assert processed == 0
    finally:
        await worker.stop()


async def test_delete_workspace_hides_and_protects_last_project(runtime) -> None:
    from agentqa.contracts.errors import ErrorCode
    from agentqa.platform.identity.models import IdentityError

    user_id, _username, ws1 = await service_workspace(runtime)
    ws2 = await runtime.authorization.create_workspace(actor_id=user_id, slug=f"proj-{uuid4().hex[:6]}", name="Dự án 2")
    listed = await runtime.authorization.list_workspaces(user_id=user_id)
    assert {item.id for item in listed} == {ws1, ws2.id}

    await runtime.authorization.delete_workspace(workspace_id=ws2.id, user_id=user_id)
    after = await runtime.authorization.list_workspaces(user_id=user_id)
    assert [item.id for item in after] == [ws1]

    with pytest.raises(IdentityError) as exc:
        await runtime.authorization.delete_workspace(workspace_id=ws1, user_id=user_id)
    assert exc.value.code is ErrorCode.INPUT_INVALID
