from __future__ import annotations

import json
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio

from agentqa.platform.api.application import create_application
from agentqa.platform.api.runtime import PlatformRuntime, RuntimeProfile
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage.roles import ROLE_API, ROLE_WORKER
from tests.api.conftest import ORIGIN
from tests.support.security import create_user, create_workspace, login

PUBLIC_ADDR = "93.184.216.34"


def public_dns(_host: str) -> list[str]:
    return [PUBLIC_ADDR]


def fake_mcp_handler(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content.decode("utf-8"))
    method = body.get("method")
    req_id = body.get("id", 1)
    if method == "tools/list":
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "search_issues",
                            "description": "Tìm kiếm issue trên Jira",
                            "inputSchema": {"type": "object"},
                        }
                    ]
                },
            },
        )
    if method == "tools/call":
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": "QA-101: Login timeout"}]},
            },
        )
    return httpx.Response(404, json={"error": "unknown method"})


@pytest_asyncio.fixture(name="agent_runtime_env")
async def agent_runtime_env_fixture(test_db, tmp_path):
    mcp_http = httpx.AsyncClient(transport=httpx.MockTransport(fake_mcp_handler))
    built = PlatformRuntime.build(
        profile=RuntimeProfile.local(),
        dsn_by_role={ROLE_API: test_db.dsn(ROLE_API), ROLE_WORKER: test_db.dsn(ROLE_WORKER)},
        artifact_store=FileSystemBlobStore(tmp_path / "blobs"),
        taint=TaintRegistry(),
        mcp_http_client=mcp_http,
        provider_dns_resolver=public_dns,
    )
    app = create_application(built)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    ) as client:
        yield built, client
    await mcp_http.aclose()
    await built.aclose()


@pytest.mark.asyncio
async def test_agent_runtime_full_crud(agent_runtime_env) -> None:
    runtime, client = agent_runtime_env
    _, username = await create_user(runtime, "agent-admin", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-agent-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    settings_get = await client.get(f"/api/v1/workspaces/{ws_id}/agent/settings")
    assert settings_get.status_code == 200
    assert settings_get.json()["compaction_threshold_pct"] == 80

    settings_put = await client.put(
        f"/api/v1/workspaces/{ws_id}/agent/settings",
        headers=headers,
        json={
            "instructions_markdown": "# Quy chuẩn QA\nLuôn kiểm tra staging.",
            "default_profile_slug": "triage",
            "permission_rules": {"propose_*": "allow", "start_*": "ask"},
            "compaction_threshold_pct": 75,
        },
    )
    assert settings_put.status_code == 200
    assert settings_put.json()["default_profile_slug"] == "triage"
    assert settings_put.json()["compaction_threshold_pct"] == 75

    skills_list = await client.get(f"/api/v1/workspaces/{ws_id}/agent/skills")
    assert skills_list.status_code == 200
    builtin_slugs = {item["slug"] for item in skills_list.json()["items"]}
    assert {
        "case-authoring",
        "bug-triage",
        "regression-compare",
        "healing-review",
        "smoke-audit",
    }.issubset(builtin_slugs)

    imported = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/skills/import",
        headers=headers,
        json={
            "skill_markdown": (
                "---\n"
                "slug: checkout-checklist\n"
                "name: Checkout Checklist\n"
                "description: Kiểm tra thanh toán và mã giảm giá\n"
                "allowed-tools:\n"
                "  - get_case\n"
                "  - start_case_run\n"
                "---\n"
                "Luôn kiểm tra 3 bước thanh toán."
            )
        },
    )
    assert imported.status_code == 201
    skill_id = imported.json()["skill_id"]
    assert imported.json()["slug"] == "checkout-checklist"

    exported = await client.get(f"/api/v1/workspaces/{ws_id}/agent/skills/{skill_id}/export")
    assert exported.status_code == 200
    assert "slug: checkout-checklist" in exported.json()["skill_markdown"]

    patched_skill = await client.patch(
        f"/api/v1/workspaces/{ws_id}/agent/skills/{skill_id}",
        headers=headers,
        json={"name": "Checkout Checklist v2", "enabled": False},
    )
    assert patched_skill.status_code == 200
    assert patched_skill.json()["name"] == "Checkout Checklist v2"
    assert patched_skill.json()["enabled"] is False

    deleted_skill = await client.delete(f"/api/v1/workspaces/{ws_id}/agent/skills/{skill_id}", headers=headers)
    assert deleted_skill.status_code == 200

    profiles_list = await client.get(f"/api/v1/workspaces/{ws_id}/agent/profiles")
    assert profiles_list.status_code == 200
    profile_slugs = {item["slug"] for item in profiles_list.json()["items"]}
    assert {"build", "plan", "triage", "author"}.issubset(profile_slugs)

    created_profile = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/profiles",
        headers=headers,
        json={
            "slug": "security-reviewer",
            "name": "Security Reviewer",
            "description": "Rà soát bảo mật chỉ đọc",
            "base_mode": "plan",
            "default_skills": ["bug-triage"],
        },
    )
    assert created_profile.status_code == 201
    profile_id = created_profile.json()["profile_id"]

    updated_profile = await client.patch(
        f"/api/v1/workspaces/{ws_id}/agent/profiles/{profile_id}",
        headers=headers,
        json={"description": "Rà soát bảo mật mở rộng"},
    )
    assert updated_profile.status_code == 200
    assert updated_profile.json()["description"] == "Rà soát bảo mật mở rộng"

    deleted_profile = await client.delete(f"/api/v1/workspaces/{ws_id}/agent/profiles/{profile_id}", headers=headers)
    assert deleted_profile.status_code == 200

    raw_mcp_token = "mcp-secret-canary-9876"
    created_mcp = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/mcp-servers",
        headers=headers,
        json={
            "name": "jira",
            "transport": "streamable_http",
            "url": "https://mcp.example.com/jira",
            "auth_token": raw_mcp_token,
        },
    )
    assert created_mcp.status_code == 201
    assert raw_mcp_token not in created_mcp.text
    server_id = created_mcp.json()["server_id"]

    synced_mcp = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/mcp-servers/{server_id}/sync",
        headers=headers,
    )
    assert synced_mcp.status_code == 200
    assert synced_mcp.json()["status"] == "active"
    assert synced_mcp.json()["discovered_tools"][0]["name"] == "search_issues"

    ssrf_mcp = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/mcp-servers",
        headers=headers,
        json={
            "name": "internal",
            "transport": "streamable_http",
            "url": "http://169.254.169.254/latest/meta-data",
        },
    )
    assert ssrf_mcp.status_code == 403

    deleted_mcp = await client.delete(f"/api/v1/workspaces/{ws_id}/agent/mcp-servers/{server_id}", headers=headers)
    assert deleted_mcp.status_code == 200

    created_cmd = await client.post(
        f"/api/v1/workspaces/{ws_id}/agent/commands",
        headers=headers,
        json={
            "slug": "smoke-checkout",
            "description": "Chạy smoke luồng checkout",
            "template_markdown": "Kiểm tra nhanh checkout cho $ARGUMENTS",
            "default_profile_slug": "build",
        },
    )
    assert created_cmd.status_code == 201
    cmd_id = created_cmd.json()["command_id"]

    cmds = await client.get(f"/api/v1/workspaces/{ws_id}/agent/commands")
    assert cmds.status_code == 200
    cmd_slugs = {item["slug"] for item in cmds.json()["items"]}
    assert {"compact", "triage", "smoke-checkout"}.issubset(cmd_slugs)

    deleted_cmd = await client.delete(f"/api/v1/workspaces/{ws_id}/agent/commands/{cmd_id}", headers=headers)
    assert deleted_cmd.status_code == 200
