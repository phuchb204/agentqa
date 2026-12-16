from __future__ import annotations

from uuid import uuid4

import httpx
import pytest
import pytest_asyncio

from agentqa.contracts.errors import ErrorCode
from agentqa.models.fakes import FakeProviderTransport
from agentqa.platform.api.application import create_application
from agentqa.platform.api.runtime import PlatformRuntime, RuntimeProfile
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage.roles import ROLE_API, ROLE_WORKER
from tests.api.conftest import ORIGIN
from tests.support.security import create_user, create_workspace, login

PUBLIC_PROVIDER_ADDRESS = "93.184.216.34"


def public_provider_resolver(_host: str) -> list[str]:
    return [PUBLIC_PROVIDER_ADDRESS]


@pytest_asyncio.fixture(name="provider_api_env")
async def provider_api_env_fixture(test_db, tmp_path):
    transport = FakeProviderTransport(discovered_models=["gpt-4.1", "gpt-4.1-mini"])
    provider_http = httpx.AsyncClient(transport=transport)
    built = PlatformRuntime.build(
        profile=RuntimeProfile.local(),
        dsn_by_role={ROLE_API: test_db.dsn(ROLE_API), ROLE_WORKER: test_db.dsn(ROLE_WORKER)},
        artifact_store=FileSystemBlobStore(tmp_path / "blobs"),
        taint=TaintRegistry(),
        provider_http_client=provider_http,
        provider_dns_resolver=public_provider_resolver,
    )
    app = create_application(built)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    ) as client:
        yield built, client, transport
    await provider_http.aclose()
    await built.aclose()


@pytest.mark.asyncio
async def test_providers_api_full_lifecycle(provider_api_env) -> None:
    runtime, client, _ = provider_api_env
    _, username = await create_user(runtime, "prov-owner", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-prov-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    catalog_all = await client.get(f"/api/v1/workspaces/{ws_id}/providers/catalog")
    assert catalog_all.status_code == 200
    ids = {item["provider_id"] for item in catalog_all.json()["items"]}
    assert {
        "opencode_go",
        "google_gemini",
        "openai",
        "deepseek",
        "openrouter",
        "commandcode",
        "opencode_zen",
        "opencode_go_decision",
        "commandcode_decision",
        "jev_direct",
        "google_gemini_decision",
        "openrouter_decision",
        "custom",
    }.issubset(ids)

    catalog_llm = await client.get(f"/api/v1/workspaces/{ws_id}/providers/catalog?role=llm")
    assert catalog_llm.status_code == 200
    assert all("llm" in item["roles"] for item in catalog_llm.json()["items"])

    raw_secret = "sk-live-canary-secret-4a9f"
    created = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections",
        headers=headers,
        json={
            "provider_id": "openai",
            "label": "OpenAI Prod",
            "api_key": raw_secret,
            "enabled_models": [],
        },
    )
    assert created.status_code == 201
    conn = created.json()
    cid = conn["connection_id"]
    assert conn["key_hint"] == "••••4a9f"
    assert raw_secret not in created.text

    listed = await client.get(f"/api/v1/workspaces/{ws_id}/providers/connections")
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1
    assert raw_secret not in listed.text

    probed = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections/{cid}/probe",
        headers=headers,
    )
    assert probed.status_code == 200
    probe_body = probed.json()
    assert probe_body["receipt"]["ok"] is True
    assert "gpt-4.1" in probe_body["receipt"]["discovered_models"]
    assert probe_body["connection"]["last_checked_at"] is not None
    assert raw_secret not in probed.text

    updated = await client.patch(
        f"/api/v1/workspaces/{ws_id}/providers/connections/{cid}",
        headers=headers,
        json={"label": "OpenAI Renamed", "default_model": "gpt-4.1-mini"},
    )
    assert updated.status_code == 200
    assert updated.json()["label"] == "OpenAI Renamed"
    assert updated.json()["default_model"] == "gpt-4.1-mini"

    dec_created = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections",
        headers=headers,
        json={
            "provider_id": "opencode_zen",
            "label": "Zen Jev",
            "api_key": "zen-key-8811",
        },
    )
    assert dec_created.status_code == 201
    dec_cid = dec_created.json()["connection_id"]

    bound = await client.put(
        f"/api/v1/workspaces/{ws_id}/providers/bindings",
        headers=headers,
        json={
            "llm_connection_id": cid,
            "llm_model_id": "gpt-4.1-mini",
            "decision_connection_id": dec_cid,
            "decision_model_id": "jev-1.13-free",
        },
    )
    assert bound.status_code == 200
    assert bound.json()["llm_connection_id"] == cid
    assert bound.json()["decision_connection_id"] == dec_cid

    got_bindings = await client.get(f"/api/v1/workspaces/{ws_id}/providers/bindings")
    assert got_bindings.status_code == 200
    assert got_bindings.json()["llm_model_id"] == "gpt-4.1-mini"

    rotated = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections/{cid}/rotate",
        headers=headers,
        json={"api_key": "sk-rotated-new-secret-9z8y"},
    )
    assert rotated.status_code == 200
    assert rotated.json()["key_hint"] == "••••9z8y"
    assert "sk-rotated-new-secret-9z8y" not in rotated.text

    revoked = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections/{cid}/revoke",
        headers=headers,
        json={"reason": "compromised"},
    )
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "disabled"
    assert revoked.json()["key_hint"] is None

    probe_after_revoke = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections/{cid}/probe",
        headers=headers,
    )
    assert probe_after_revoke.status_code == 403


@pytest.mark.asyncio
async def test_providers_api_rejects_unknown_provider_id_as_input_invalid(provider_api_env) -> None:
    runtime, client, _ = provider_api_env
    _, username = await create_user(runtime, "prov-ghost", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-ghost-{uuid4().hex[:8]}")

    response = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections",
        headers={"x-csrf-token": csrf},
        json={"provider_id": "ghost_provider", "label": "Ghost", "api_key": "sk-ghost-1234"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == ErrorCode.INPUT_INVALID.value
    assert "ghost_provider" in response.json()["message"]


@pytest.mark.asyncio
async def test_providers_api_rbac_blocks_viewer_mutations(provider_api_env) -> None:
    runtime, client, _ = provider_api_env
    _, owner_user = await create_user(runtime, "prov-rbac-owner", "pw-123456")
    owner_csrf = await login(client, owner_user, "pw-123456")
    ws_id = await create_workspace(client, owner_csrf, f"ws-rbac-{uuid4().hex[:8]}")

    viewer_id, viewer_user = await create_user(runtime, "prov-rbac-viewer", "pw-123456")
    add_member = await client.post(
        f"/api/v1/workspaces/{ws_id}/memberships",
        headers={"x-csrf-token": owner_csrf},
        json={"user_id": str(viewer_id), "role": "viewer"},
    )
    assert add_member.status_code == 200

    viewer_csrf = await login(client, viewer_user, "pw-123456")
    can_read = await client.get(f"/api/v1/workspaces/{ws_id}/providers/catalog")
    assert can_read.status_code == 200
    can_list = await client.get(f"/api/v1/workspaces/{ws_id}/providers/connections")
    assert can_list.status_code == 200

    denied = await client.post(
        f"/api/v1/workspaces/{ws_id}/providers/connections",
        headers={"x-csrf-token": viewer_csrf},
        json={"provider_id": "openai", "label": "Denied", "api_key": "sk-denied-1234"},
    )
    assert denied.status_code == 403
