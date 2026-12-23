from __future__ import annotations

import json
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
import sqlalchemy as sa
from tests.support.postgres import plain_transaction, scoped_transaction
from tests.support.postgres import test_db as test_db

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    ChoiceQuestion,
    DecisionRequest,
    GenerationMessage,
    GenerationMessageRole,
    GenerationRequest,
    GenerationTextPart,
    MessagePurpose,
)
from agentqa.contracts.providers import (
    AuthScheme,
    ConnectionStatus,
    DecisionMode,
    ProviderRole,
    WireProtocol,
)
from agentqa.contracts.values import SensitiveValue
from agentqa.models.fakes import FakeProviderTransport, ScriptedHttp
from agentqa.models.usage import CallLedger
from agentqa.platform.authoring.service import AuthoringService
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.resolver import ProviderResolver
from agentqa.platform.providers.service import ProviderService
from agentqa.platform.revisions.service import RevisionService
from agentqa.platform.runs.composition import ledgered_composition, resolve_agent_models
from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_engine
from agentqa.platform.storage.repositories import WorkspaceRepository
from agentqa.platform.storage.roles import ROLE_API


async def _seed_workspace(engine) -> tuple[UUID, UUID]:
    user_id = uuid4()
    ws_id = uuid4()
    async with plain_transaction(engine) as session:
        await session.execute(
            sa.insert(tables.users).values(
                id=user_id,
                username=f"u-{user_id.hex[:8]}",
                password_hash="x",
                status="active",
            )
        )
    async with scoped_transaction(engine, principal_id=user_id, workspace_id=ws_id) as session:
        await session.execute(
            sa.insert(tables.workspaces).values(id=ws_id, slug=f"ws-{ws_id.hex[:8]}", name="Workspace")
        )
        await WorkspaceRepository(session).add_member(workspace_id=ws_id, user_id=user_id, role="owner")
    return ws_id, user_id


@pytest_asyncio.fixture(name="provider_env")
async def provider_env_fixture(test_db):
    engine = create_engine(test_db.dsn(ROLE_API))
    taint = TaintRegistry()
    credentials = CredentialService(EnvelopeService(MasterKeyring.synthetic()))
    service = ProviderService(engine, credentials=credentials, taint=taint)
    yield engine, service, credentials, taint
    await engine.dispose()


@pytest.mark.asyncio
async def test_decoupled_routing_cross_pairing_and_provenance(provider_env) -> None:
    engine, service, _, _ = provider_env
    ws_id, user_id = await _seed_workspace(engine)

    gemini_conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="google_gemini",
        label="Gemini Primary",
        api_key="AIza-gemini-test-key-1234",
        default_model="gemini-2.5-pro",
    )
    zen_conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="opencode_zen",
        label="OpenCode Zen Jev",
        api_key="zen-secret-key-5678",
        default_model="jev-1.13-free",
    )
    await service.set_bindings(
        workspace_id=ws_id,
        principal_id=user_id,
        llm_connection_id=gemini_conn.connection_id,
        llm_model_id="gemini-2.5-pro",
        decision_connection_id=zen_conn.connection_id,
        decision_model_id="jev-1.13-free",
    )

    transport = FakeProviderTransport(default_text='{"ok": true}')
    async with httpx.AsyncClient(transport=transport) as client:
        resolver = ProviderResolver(service, http_client=client)
        ledger = CallLedger()
        models = await resolve_agent_models(
            resolver,
            workspace_id=ws_id,
            principal_id=user_id,
            client=client,
        )
        wrapped = ledgered_composition(models, ledger)
        assert wrapped.generative is not None
        assert wrapped.decision is not None

        gen_res = await wrapped.generative.generate(
            GenerationRequest(
                purpose=MessagePurpose.PROPOSE,
                schema_name="plan",
                schema_version="1",
                prompt_ref="test/plan@1",
                messages=[
                    GenerationMessage(
                        role=GenerationMessageRole.USER,
                        parts=[GenerationTextPart(text="plan step")],
                    )
                ],
            )
        )
        dec_res = await wrapped.decision.decide(
            DecisionRequest(
                state={"page": "checkout"},
                questions=[
                    ChoiceQuestion(
                        question_id="pick",
                        instructions="pick button",
                        criteria={"btn_submit": "Submit", "btn_cancel": "Cancel"},
                    )
                ],
            )
        )

    assert gen_res.provider_id == "google_gemini"
    assert gen_res.connection_id == gemini_conn.connection_id
    assert dec_res.provider_id == "opencode_zen"
    assert dec_res.connection_id == zen_conn.connection_id
    assert dec_res.decision_mode is DecisionMode.NATIVE_SYSTEMONE

    records = ledger.records
    assert len(records) == 2
    assert records[0].provider_id == "google_gemini"
    assert records[0].connection_id == gemini_conn.connection_id
    assert records[0].driver is WireProtocol.GOOGLE_GEMINI
    assert records[1].provider_id == "opencode_zen"
    assert records[1].connection_id == zen_conn.connection_id
    assert records[1].driver is WireProtocol.SYSTEMONE
    assert records[1].decision_mode is DecisionMode.NATIVE_SYSTEMONE


@pytest.mark.asyncio
async def test_decoupled_routing_openai_llm_with_structured_gemini_decision(provider_env) -> None:
    engine, service, _, _ = provider_env
    ws_id, user_id = await _seed_workspace(engine)

    openai_conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="openai",
        label="OpenAI GPT",
        api_key="sk-openai-test-9999",
        default_model="gpt-4.1",
    )
    gemini_dec_conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="google_gemini_decision",
        label="Gemini Decision",
        api_key="AIza-decision-7777",
        default_model="gemini-2.5-flash",
    )

    structured_payload = json.dumps(
        {"answers": {"pick": {"selected": "login", "probabilities": {"login": 0.8, "signup": 0.2}}}}
    )
    transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "candidates": [{"content": {"parts": [{"text": structured_payload}]}}],
                    "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8},
                },
            )
        ]
    )
    async with httpx.AsyncClient(transport=transport) as client:
        resolver = ProviderResolver(service, http_client=client)
        resolved_llm, resolved_dec = await resolver.resolve_pair(
            workspace_id=ws_id,
            principal_id=user_id,
            llm_connection_id=openai_conn.connection_id,
            decision_connection_id=gemini_dec_conn.connection_id,
            client=client,
            require_llm=True,
            require_decision=True,
        )
        assert resolved_llm is not None
        assert resolved_dec is not None
        assert resolved_llm.provider_id == "openai"
        assert resolved_llm.source == "connection_override"
        assert resolved_dec.provider_id == "google_gemini_decision"
        assert resolved_dec.decision_mode is DecisionMode.STRUCTURED_LLM

        dec_result = await resolved_dec.model.decide(
            DecisionRequest(
                state={"page": "auth"},
                questions=[
                    ChoiceQuestion(
                        question_id="pick",
                        instructions="choose action",
                        criteria={"login": "Login", "signup": "Signup"},
                    )
                ],
            )
        )
        assert dec_result.decision_mode is DecisionMode.STRUCTURED_LLM
        assert dec_result.answers["pick"].choice == "login"


@pytest.mark.asyncio
async def test_env_fallback_when_workspace_has_no_connections(provider_env) -> None:
    engine, service, _, _ = provider_env
    ws_id, user_id = await _seed_workspace(engine)

    fake_env = {
        "AGENTQA_OPENAI_API_KEY": "sk-env-fallback-1111",
        "AGENTQA_OPENAI_MODEL": "gpt-4.1-mini",
        "AGENTQA_JEV_API_KEY": "zen-env-fallback-2222",
    }
    transport = FakeProviderTransport(default_text="ok")
    async with httpx.AsyncClient(transport=transport) as client:
        resolver = ProviderResolver(service, env=fake_env, http_client=client)
        resolved_llm = await resolver.resolve_llm(workspace_id=ws_id, principal_id=user_id, client=client)
        resolved_dec = await resolver.resolve_decision(workspace_id=ws_id, principal_id=user_id, client=client)

    assert resolved_llm.source == "env_fallback"
    assert resolved_llm.provider_id == "openai"
    assert resolved_llm.model_id == "gpt-4.1-mini"
    assert resolved_llm.connection_id is None
    assert resolved_dec.source == "env_fallback"
    assert resolved_dec.provider_id == "opencode_zen"
    assert resolved_dec.decision_mode is DecisionMode.NATIVE_SYSTEMONE


@pytest.mark.asyncio
async def test_opencode_go_decision_probe_routing_and_env_fallback(provider_env) -> None:
    from agentqa.platform.providers.probe import probe_provider_connection

    engine, _, credentials, taint = provider_env
    service = ProviderService(
        engine,
        credentials=credentials,
        taint=taint,
        dns_resolver=lambda _host: ["93.184.216.34"],
    )
    ws_id, user_id = await _seed_workspace(engine)

    conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="opencode_go_decision",
        label="OpenCode Go Decision",
        api_key="sk-go-decision-key-4321",
        default_model="gpt-6-luna-decision",
    )
    assert conn.base_url == "https://opencode.ai/inference/go/systemone/v1"
    assert conn.driver is WireProtocol.SYSTEMONE
    assert conn.decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert conn.enabled_models == ["gemini-decision-2", "jev-1.14", "gemini-decision-1", "gpt-6-luna-decision"]

    probe_requests: list[httpx.Request] = []

    def probe_handler(request: httpx.Request) -> httpx.Response:
        probe_requests.append(request)
        if request.url.path.endswith("/models"):
            return httpx.Response(500, json={"error": "should_not_call_models"})
        body = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "answers": {
                    "ok": {
                        "type": "choice",
                        "choice": "yes",
                        "confidence": 0.99,
                        "probabilities": {"yes": 0.99, "no": 0.01},
                    }
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(probe_handler)) as client:
        _, receipt = await service.probe_connection(
            workspace_id=ws_id,
            principal_id=user_id,
            connection_id=conn.connection_id,
            client=client,
        )
        assert receipt.ok is True
        assert receipt.structured_output is True
        assert receipt.vision is True
        assert len(probe_requests) == 1
        assert probe_requests[0].method == "POST"
        assert str(probe_requests[0].url) == "https://opencode.ai/inference/go/systemone/v1/systemone"
        assert json.loads(probe_requests[0].content.decode("utf-8"))["model"] == "gpt-6-luna-decision"

        full_url_spec = conn.model_copy(update={"base_url": "https://opencode.ai/inference/go/systemone/v1/systemone"})
        direct_receipt = await probe_provider_connection(
            full_url_spec,
            api_key=SensitiveValue("sk-go-decision-key-4321"),
            client=client,
            resolver=lambda _host: ["93.184.216.34"],
        )
        assert direct_receipt.ok is True
        assert str(probe_requests[-1].url) == "https://opencode.ai/inference/go/systemone/v1/systemone"

    def forbidden_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"message": "OpenCode Go subscription required."}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(forbidden_handler)) as client:
        failed_receipt = await probe_provider_connection(
            conn,
            api_key=SensitiveValue("sk-go-decision-key-4321"),
            client=client,
            resolver=lambda _host: ["93.184.216.34"],
        )
        assert failed_receipt.ok is False
        assert failed_receipt.error == "HTTP 403"

    for model_id in ("gemini-decision-2", "jev-1.14", "gemini-decision-1", "gpt-6-luna-decision"):
        await service.set_bindings(
            workspace_id=ws_id,
            principal_id=user_id,
            decision_connection_id=conn.connection_id,
            decision_model_id=model_id,
        )
        transport = FakeProviderTransport()
        async with httpx.AsyncClient(transport=transport) as client:
            resolver = ProviderResolver(service, http_client=client)
            resolved = await resolver.resolve_decision(workspace_id=ws_id, principal_id=user_id, client=client)
            assert resolved.provider_id == "opencode_go_decision"
            assert resolved.model_id == model_id
            assert resolved.decision_mode is DecisionMode.NATIVE_SYSTEMONE
            dec_res = await resolved.model.decide(
                DecisionRequest(
                    state={"page": "checkout"},
                    questions=[
                        ChoiceQuestion(
                            question_id="pick",
                            instructions="pick button",
                            criteria={"submit": "Submit", "cancel": "Cancel"},
                        )
                    ],
                )
            )
            assert dec_res.provider_id == "opencode_go_decision"
            assert str(transport.requests[0].url) == "https://opencode.ai/inference/go/systemone/v1/systemone"
            assert transport.bodies[0]["model"] == model_id

    ws_env_id, env_user_id = await _seed_workspace(engine)
    async with httpx.AsyncClient(transport=FakeProviderTransport()) as client:
        go_only_resolver = ProviderResolver(
            service,
            env={"AGENTQA_LLM_API_KEY": "sk-go-only-key-1111"},
            http_client=client,
        )
        resolved_go_dec = await go_only_resolver.resolve_decision(
            workspace_id=ws_env_id, principal_id=env_user_id, client=client
        )
        assert resolved_go_dec.source == "env_fallback"
        assert resolved_go_dec.provider_id == "opencode_go_decision"
        assert resolved_go_dec.model_id == "gemini-decision-2"
        assert resolved_go_dec.decision_mode is DecisionMode.NATIVE_SYSTEMONE


@pytest.mark.asyncio
async def test_rls_isolates_provider_connections_and_bindings_across_workspaces(provider_env) -> None:
    engine, service, _, _ = provider_env
    ws_a, user_a = await _seed_workspace(engine)
    ws_b, user_b = await _seed_workspace(engine)

    conn_a = await service.create_connection(
        workspace_id=ws_a,
        principal_id=user_a,
        actor=str(user_a),
        provider_id="deepseek",
        label="DeepSeek WS A",
        api_key="sk-ds-a-1234",
    )

    list_b = await service.list_connections(workspace_id=ws_b, principal_id=user_b)
    assert list_b == []

    with pytest.raises(IdentityError) as exc_info:
        await service.get_connection(
            workspace_id=ws_b,
            principal_id=user_b,
            connection_id=conn_a.connection_id,
        )
    assert exc_info.value.code is ErrorCode.NOT_FOUND

    with pytest.raises(IdentityError) as bind_exc:
        await service.set_bindings(
            workspace_id=ws_b,
            principal_id=user_b,
            llm_connection_id=conn_a.connection_id,
        )
    assert bind_exc.value.code is ErrorCode.NOT_FOUND


@pytest.mark.asyncio
async def test_authoring_service_uses_provider_resolver_when_no_static_model(provider_env) -> None:
    engine, service, _, _ = provider_env
    ws_id, user_id = await _seed_workspace(engine)

    conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="custom",
        label="Custom BYOK Authoring",
        api_key="sk-byok-author-4444",
        driver=WireProtocol.OPENAI_CHAT,
        roles=[ProviderRole.LLM],
        base_url="https://byok.example.com/v1",
        auth_scheme=AuthScheme.BEARER,
        default_model="custom-llm-1",
    )
    await service.set_bindings(
        workspace_id=ws_id,
        principal_id=user_id,
        llm_connection_id=conn.connection_id,
        llm_model_id="custom-llm-1",
    )

    transport = FakeProviderTransport(default_text=json.dumps({"proposals": []}))
    async with httpx.AsyncClient(transport=transport) as client:
        resolver = ProviderResolver(service, http_client=client)
        authoring = AuthoringService(
            engine,
            model=None,
            revisions=RevisionService(engine),
            provider_resolver=resolver,
        )
        job = await authoring.create_job(
            workspace_id=ws_id,
            principal_id=user_id,
            actor=str(user_id),
            goal="Kiểm thử đăng nhập",
            url="https://app.example.com/login",
            expectations=["Đăng nhập thành công"],
            requirement_keys=[],
            sources=[],
        )
    assert job.state == "succeeded"
    assert len(transport.requests) == 1
    assert conn.status is ConnectionStatus.ACTIVE


class _FakeBrowserEngine:
    def __init__(self, elements: list[dict[str, object]]) -> None:
        self._elements = elements

    async def agent_snapshot(self, workspace_key: str) -> dict[str, object]:
        _ = workspace_key
        return {
            "url": "https://app.example.com/login",
            "title": "Đăng nhập",
            "active_tab_id": "tab-1",
            "tabs": [],
            "elements": list(self._elements),
        }


@pytest.mark.asyncio
async def test_browser_decide_action_uses_gemini_decision_1_and_supports_fallback(provider_env, tmp_path) -> None:
    from agentqa.platform.artifacts.service import ArtifactService
    from agentqa.platform.artifacts.store import FileSystemBlobStore
    from agentqa.platform.chat.mcp import McpClientService
    from agentqa.platform.chat.output_spill import ToolOutputSpiller
    from agentqa.platform.chat.repository import AgentRuntimeRepository
    from agentqa.platform.chat.tools import ChatToolRuntime
    from agentqa.platform.comparison.service import ComparisonService
    from agentqa.platform.events.service import EventService
    from agentqa.platform.runs.service import RunService

    engine, service, credentials, taint = provider_env
    ws_id, user_id = await _seed_workspace(engine)

    conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="google_gemini_decision",
        label="Gemini Decision",
        api_key="fake-google-decision-key-9999",
        default_model="gemini-decision-1",
    )
    await service.set_bindings(
        workspace_id=ws_id,
        principal_id=user_id,
        decision_connection_id=conn.connection_id,
        decision_model_id="gemini-decision-1",
    )

    responses = iter(
        [
            httpx.Response(
                200,
                json={
                    "model": "gemini-decision-1",
                    "answers": {
                        "next_element": {
                            "type": "choice",
                            "choice": "c1",
                            "confidence": 0.96,
                            "probabilities": {"c0": 0.02, "c1": 0.96, "none": 0.01, "need_more_context": 0.01},
                        }
                    },
                    "usage": {"total_input_tokens": 120, "total_output_tokens": 0},
                },
            ),
            httpx.Response(
                200,
                json={
                    "model": "gemini-decision-1",
                    "answers": {
                        "next_element": {
                            "type": "choice",
                            "choice": "need_more_context",
                            "confidence": 0.62,
                            "probabilities": {"c0": 0.1, "c1": 0.18, "none": 0.1, "need_more_context": 0.62},
                        }
                    },
                    "usage": {"total_input_tokens": 115, "total_output_tokens": 0},
                },
            ),
        ]
    )
    recorded_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recorded_requests.append(request)
        return next(responses)

    fake_browser = _FakeBrowserEngine(
        [
            {"tag": "input", "role": "textbox", "name": "Email", "selector": "#email", "test_id": None},
            {
                "tag": "button",
                "role": "button",
                "name": "Đăng nhập",
                "selector": "#submit-login",
                "test_id": "login-btn",
            },
        ]
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        resolver = ProviderResolver(service, http_client=client)
        repo = AgentRuntimeRepository(engine)
        artifacts = ArtifactService(engine, FileSystemBlobStore(tmp_path / "store"), taint=taint)
        tools = ChatToolRuntime(
            engine,
            repository=repo,
            revisions=RevisionService(engine),
            runs=RunService(engine, events=EventService(engine)),
            comparison=ComparisonService(engine),
            artifacts=artifacts,
            spiller=ToolOutputSpiller(artifacts),
            mcp=McpClientService(engine, repository=repo, credentials=credentials, taint=taint),
            browser_engine=fake_browser,
            provider_resolver=resolver,
        )

        hit = await tools.execute(
            workspace_id=ws_id,
            principal_id=user_id,
            actor="owner",
            tool_name="browser_decide_action",
            arguments={"goal": "Bấm nút Đăng nhập"},
        )
        assert hit.ok is True
        assert hit.raw_result["choice"] == "c1"
        assert hit.raw_result["fallback_to_llm"] is False
        assert hit.raw_result["selected_element"]["selector"] == "#submit-login"
        assert hit.raw_result["model"] == "gemini-decision-1"
        assert hit.raw_result["provider_id"] == "google_gemini_decision"

        fallback = await tools.execute(
            workspace_id=ws_id,
            principal_id=user_id,
            actor="owner",
            tool_name="browser_decide_action",
            arguments={"goal": "Chọn gói Enterprise ẩn trong menu"},
        )
        assert fallback.ok is True
        assert fallback.raw_result["choice"] == "need_more_context"
        assert fallback.raw_result["fallback_to_llm"] is True
        assert fallback.raw_result["selected_element"] is None

    assert len(recorded_requests) == 2
    assert str(recorded_requests[0].url).endswith("/decisions")


def test_supervisor_parser_supports_byok_agent_models() -> None:
    from agentqa.platform.supervisor.entrypoint import build_parser

    parsed = build_parser().parse_args(
        [
            "--dsn",
            "postgresql+psycopg://u:p@127.0.0.1:5432/db",
            "--provider-dsn",
            "postgresql+psycopg://api:p@127.0.0.1:5432/db",
            "--workspace-id",
            str(uuid4()),
            "--principal-id",
            str(uuid4()),
            "--supervisor-id",
            "sup-1",
            "--control-token",
            "tok",
            "--agent-models",
            "byok",
        ]
    )
    assert parsed.agent_models == "byok"
    assert parsed.provider_dsn == "postgresql+psycopg://api:p@127.0.0.1:5432/db"
