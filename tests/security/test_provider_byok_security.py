from __future__ import annotations

from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
import sqlalchemy as sa

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.providers import AuthScheme, ProviderConnectionSpec, ProviderRole, WireProtocol
from agentqa.contracts.values import SensitiveValue
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.probe import probe_provider_connection, validate_provider_base_url
from agentqa.platform.providers.service import ProviderService
from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
from agentqa.platform.security.egress import EgressDenied
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_engine
from agentqa.platform.storage.repositories import WorkspaceRepository
from agentqa.platform.storage.roles import ROLE_API
from tests.support.postgres import plain_transaction, scoped_transaction
from tests.support.postgres import test_db as test_db

PUBLIC_PROVIDER_ADDRESS = "93.184.216.34"


def public_resolver(_host: str) -> list[str]:
    return [PUBLIC_PROVIDER_ADDRESS]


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


@pytest_asyncio.fixture(name="security_env")
async def security_env_fixture(test_db):
    engine = create_engine(test_db.dsn(ROLE_API))
    taint = TaintRegistry()
    credentials = CredentialService(EnvelopeService(MasterKeyring.synthetic()))
    service = ProviderService(engine, credentials=credentials, taint=taint, dns_resolver=public_resolver)
    yield engine, service, credentials, taint
    await engine.dispose()


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1:8080/v1",
        "http://localhost:11434/v1",
        "http://sub.localhost:8000/v1",
        "http://10.0.0.5/v1",
        "http://172.16.0.1/v1",
        "http://192.168.1.10/v1",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]:8000/v1",
        "http://[::ffff:127.0.0.1]/v1",
        "http://0.0.0.0/v1",
        "http://metadata.google.internal/computeMetadata/v1",
        "https://service.internal/v1",
        "file:///etc/passwd",
        "ftp://example.com/v1",
        "https://user:pass@api.example.com/v1",
    ],
)
def test_ssrf_guard_blocks_internal_and_invalid_byok_urls(blocked_url: str) -> None:
    with pytest.raises(EgressDenied):
        validate_provider_base_url(blocked_url)


def test_ssrf_guard_blocks_dns_rebinding_to_private_or_metadata_ip() -> None:
    with pytest.raises(EgressDenied):
        validate_provider_base_url(
            "https://rebind.example.com/v1",
            resolver=lambda _host: ["169.254.169.254"],
        )
    with pytest.raises(EgressDenied):
        validate_provider_base_url(
            "https://rebind.example.com/v1",
            resolver=lambda _host: ["93.184.216.34", "10.0.0.2"],
        )
    assert (
        validate_provider_base_url(
            "https://byok.example.com/v1/",
            resolver=lambda _host: ["93.184.216.34"],
        )
        == "https://byok.example.com/v1"
    )


@pytest.mark.asyncio
async def test_probe_resolves_dns_and_blocks_hostname_pointing_at_metadata_ip() -> None:
    spec = ProviderConnectionSpec(
        connection_id=uuid4(),
        workspace_id=uuid4(),
        provider_id="custom",
        label="Rebind BYOK",
        driver=WireProtocol.OPENAI_CHAT,
        roles=[ProviderRole.LLM],
        base_url="https://metadata.nip.io/v1",
        default_model="rebind-model",
    )
    api_key = SensitiveValue("sk-rebind-1234")
    handler = httpx.MockTransport(lambda _request: httpx.Response(200, json={}))

    async with httpx.AsyncClient(transport=handler) as client:
        with pytest.raises(EgressDenied):
            await probe_provider_connection(
                spec,
                api_key=api_key,
                client=client,
                resolver=lambda _host: ["169.254.169.254"],
            )

        receipt = await probe_provider_connection(
            spec,
            api_key=api_key,
            client=client,
            resolver=lambda _host: [PUBLIC_PROVIDER_ADDRESS],
        )
    assert receipt.ok is True


@pytest.mark.asyncio
async def test_byok_key_encrypted_aes_gcm_rotation_invalidates_grants_and_zero_canary_leak(security_env) -> None:
    engine, service, _, taint = security_env
    ws_id, user_id = await _seed_workspace(engine)
    canary_v1 = f"sk-canary-v1-{uuid4().hex}-9a8b"
    canary_v2 = f"sk-canary-v2-{uuid4().hex}-1c2d"

    with pytest.raises(IdentityError) as ssrf_exc:
        await service.create_connection(
            workspace_id=ws_id,
            principal_id=user_id,
            actor=str(user_id),
            provider_id="custom",
            label="SSRF Attempt",
            api_key=canary_v1,
            driver=WireProtocol.OPENAI_CHAT,
            roles=[ProviderRole.LLM],
            base_url="http://169.254.169.254/latest",
        )
    assert ssrf_exc.value.code is ErrorCode.PERMISSION_DENIED

    conn = await service.create_connection(
        workspace_id=ws_id,
        principal_id=user_id,
        actor=str(user_id),
        provider_id="custom",
        label="Secure BYOK",
        api_key=canary_v1,
        driver=WireProtocol.OPENAI_CHAT,
        roles=[ProviderRole.LLM],
        base_url="https://byok.example.com/v1",
        auth_scheme=AuthScheme.BEARER,
        default_model="byok-model-1",
    )
    assert conn.key_hint == "••••9a8b"
    assert canary_v1 not in conn.model_dump_json()

    async with scoped_transaction(engine, principal_id=user_id, workspace_id=ws_id) as session:
        cred_v1 = (
            await session.execute(
                sa.select(tables.credential_records).where(
                    tables.credential_records.c.workspace_id == ws_id,
                    tables.credential_records.c.credential_ref == conn.credential_ref,
                )
            )
        ).one()
        assert cred_v1.algorithm == "AES-256-GCM"
        assert cred_v1.ciphertext is not None
        assert canary_v1.encode("utf-8") not in cred_v1.ciphertext
        assert canary_v1 not in (cred_v1.aad or "")

        grant_id = uuid4()
        await session.execute(
            sa.insert(tables.credential_grants).values(
                id=grant_id,
                workspace_id=ws_id,
                credential_id=cred_v1.id,
                credential_version=cred_v1.version,
                principal=str(user_id),
                purpose="provider_call",
                destination="https://byok.example.com/v1",
                expires_at=sa.func.now() + sa.text("interval '1 hour'"),
            )
        )

    rotated = await service.rotate_connection_key(
        workspace_id=ws_id,
        principal_id=user_id,
        connection_id=conn.connection_id,
        api_key=canary_v2,
        actor=str(user_id),
    )
    assert rotated.key_hint == "••••1c2d"
    assert canary_v1 not in rotated.model_dump_json()
    assert canary_v2 not in rotated.model_dump_json()

    async with scoped_transaction(engine, principal_id=user_id, workspace_id=ws_id) as session:
        cred_rows = (
            await session.execute(
                sa.select(tables.credential_records)
                .where(
                    tables.credential_records.c.workspace_id == ws_id,
                    tables.credential_records.c.credential_ref == conn.credential_ref,
                )
                .order_by(tables.credential_records.c.version.asc())
            )
        ).all()
        assert len(cred_rows) == 2
        assert cred_rows[0].status == "rotated"
        assert cred_rows[1].status == "active"

        grant_revoked_at = (
            await session.execute(
                sa.select(tables.credential_grants.c.revoked_at).where(tables.credential_grants.c.id == grant_id)
            )
        ).scalar_one()
        assert grant_revoked_at is not None

    def leaking_error_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"upstream failed with key {canary_v2}", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(leaking_error_handler)) as client:
        _, receipt = await service.probe_connection(
            workspace_id=ws_id,
            principal_id=user_id,
            connection_id=conn.connection_id,
            client=client,
        )
    assert receipt.ok is False
    assert receipt.error is not None
    assert canary_v2 not in receipt.error
    assert taint.find(receipt.model_dump_json()) == []
