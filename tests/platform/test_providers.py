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
