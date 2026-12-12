from __future__ import annotations

import json

import httpx
import pytest
from tests.support.postgres import seed_workspace

from agentqa.contracts.agent_runtime import CommandArgSpec, McpServerStatus, McpTransport, SlashCommandSpec
from agentqa.platform.chat.commands import CommandExpander
from agentqa.platform.chat.mcp import McpClientService
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.security.credentials import CredentialService, EnvelopeService, MasterKeyring
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage.roles import ROLE_API


@pytest.mark.asyncio
async def test_mcp_remote_http_and_sse_sync_and_invoke(role_engines: dict) -> None:
    principal, workspace = await seed_workspace(role_engines)
    repo = AgentRuntimeRepository(role_engines[ROLE_API])
    credentials = CredentialService(EnvelopeService(MasterKeyring.synthetic()))
    taint = TaintRegistry()
    received_headers: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        received_headers.append(dict(request.headers))
        body = json.loads(request.content.decode("utf-8"))
        method = body.get("method")
        if str(request.url).endswith("/sse"):
            if method == "tools/list":
                sse_body = (
                    "event: message\n"
                    'data: {"jsonrpc":"2.0","id":1,"result":{"tools":'
                    '[{"name":"list_issues","description":"Liệt kê issue"}]}}\n\n'
                )
                return httpx.Response(200, text=sse_body, headers={"content-type": "text/event-stream"})
            sse_call = 'data: {"jsonrpc":"2.0","id":1,"result":{"issues":["BUG-1"]}}\n\n'
            return httpx.Response(200, text=sse_call, headers={"content-type": "text/event-stream"})

        if method == "tools/list":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {
                        "tools": [
                            {
                                "name": "create_ticket",
                                "description": "Tạo ticket Jira",
                                "inputSchema": {"type": "object"},
                            }
                        ]
                    },
                },
            )
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"ticket_id": "QA-42", "args": body.get("params", {}).get("arguments")},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    mcp = McpClientService(
        role_engines[ROLE_API],
        repository=repo,
        credentials=credentials,
        taint=taint,
        http_client=client,
        dns_resolver=lambda host: ["93.184.216.34"],
    )
    try:
        server = await mcp.register_server(
            workspace_id=workspace,
            principal_id=principal,
            name="Jira Cloud",
            transport=McpTransport.STREAMABLE_HTTP,
            url="https://mcp.jira.example.com/rpc",
            auth_token="mcp-secret-token-9876",
        )
        assert server.key_hint == "••••9876"
        assert "mcp-secret-token-9876" not in server.model_dump_json()

        synced = await mcp.sync_server(
            workspace_id=workspace,
            principal_id=principal,
            server_id=server.server_id,
        )
        assert synced.status is McpServerStatus.ACTIVE
        assert [t.namespaced_name for t in synced.discovered_tools] == ["mcp.jira_cloud.create_ticket"]

        called = await mcp.invoke_tool(
            workspace_id=workspace,
            principal_id=principal,
            namespaced_name="mcp.jira_cloud.create_ticket",
            arguments={"title": "Lỗi checkout"},
        )
        assert called["ticket_id"] == "QA-42"
        assert received_headers[-1].get("authorization") == "Bearer mcp-secret-token-9876"

        sse_server = await mcp.register_server(
            workspace_id=workspace,
            principal_id=principal,
            name="Linear",
            transport=McpTransport.SSE,
            url="https://mcp.linear.example.com/sse",
        )
        sse_synced = await mcp.sync_server(
            workspace_id=workspace,
            principal_id=principal,
            server_id=sse_server.server_id,
        )
        assert [t.namespaced_name for t in sse_synced.discovered_tools] == ["mcp.linear.list_issues"]
    finally:
        await client.aclose()


def test_command_expander_system_and_custom_commands() -> None:
    expander = CommandExpander()

    plan_res = expander.expand("/plan phân tích yêu cầu mới")
    assert plan_res.action == "switch_profile"
    assert plan_res.target_profile_slug == "plan"
    assert plan_res.expanded_text == "phân tích yêu cầu mới"

    compact_res = expander.expand("/compact")
    assert compact_res.action == "compact"

    skill_res = expander.expand("/skill bug-triage kiểm tra run 123")
    assert skill_res.action == "load_skill"
    assert skill_res.target_skill_slug == "bug-triage"
    assert skill_res.expanded_text == "kiểm tra run 123"

    custom = [
        SlashCommandSpec(
            slug="smoke",
            description="Chạy smoke cho URL",
            template_markdown="Chạy smoke-audit cho {{url}} với mức {{level}}",
            arg_schema=[
                CommandArgSpec(name="url", required=True),
                CommandArgSpec(name="level", default="p0"),
            ],
            default_profile_slug="build",
        )
    ]
    expanded_pos = expander.expand("/smoke https://shop.example.com", custom_commands=custom)
    assert expanded_pos.action == "prompt"
    assert expanded_pos.expanded_text == "Chạy smoke-audit cho https://shop.example.com với mức p0"

    expanded_kw = expander.expand("/smoke url=https://shop.example.com level=full", custom_commands=custom)
    assert expanded_kw.expanded_text == "Chạy smoke-audit cho https://shop.example.com với mức full"
