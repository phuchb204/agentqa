from __future__ import annotations

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import DBAPIError

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    McpTransport,
    PermissionEffect,
    ToolRiskLevel,
    ToolSource,
)
from agentqa.contracts.chat import ChatMessagePart, ChatMessageRole
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.storage import tables
from agentqa.platform.storage.roles import ROLE_API
from tests.support.postgres import plain_transaction, scoped_transaction, seed_workspace

pytestmark = pytest.mark.asyncio


async def test_all_p39_tables_enforce_workspace_rls(role_engines: dict) -> None:
    user_a, workspace_a = await seed_workspace(role_engines)
    user_b, workspace_b = await seed_workspace(role_engines)

    repo = AgentRuntimeRepository(role_engines[ROLE_API])

    await repo.upsert_settings(
        workspace_id=workspace_a,
        principal_id=user_a,
        instructions_markdown="Chỉ dành cho workspace A",
        permission_rules={"write": PermissionEffect.ASK},
    )
    skill = await repo.create_skill(
        workspace_id=workspace_a,
        principal_id=user_a,
        slug="ws-a-skill",
        name="Workspace A Skill",
        description="Mô tả skill A",
        allowed_tools=["get_case"],
        body_markdown="# Body A",
    )
    profile = await repo.create_profile(
        workspace_id=workspace_a,
        principal_id=user_a,
        slug="ws-a-profile",
        name="Workspace A Profile",
        description="Mô tả profile A",
        base_mode=AgentBaseMode.BUILD,
        system_prompt="Prompt A",
        allowed_tools=["get_case"],
        default_skills=["ws-a-skill"],
        permission_overrides={"write": PermissionEffect.ASK},
    )
    mcp = await repo.create_mcp_server(
        workspace_id=workspace_a,
        principal_id=user_a,
        name="jira-a",
        transport=McpTransport.STREAMABLE_HTTP,
        url="https://mcp.example.com/rpc",
    )
    command = await repo.create_command(
        workspace_id=workspace_a,
        principal_id=user_a,
        slug="smoke-a",
        description="Lệnh smoke A",
        template_markdown="Chạy smoke cho {{url}}",
        arg_schema=[],
    )
    chat_session = await repo.create_session(
        workspace_id=workspace_a,
        principal_id=user_a,
        title="Phiên A",
    )
    message = await repo.append_message(
        workspace_id=workspace_a,
        principal_id=user_a,
        session_id=chat_session.session_id,
        role=ChatMessageRole.USER,
        parts=[ChatMessagePart(type="text", text="Xin chào từ workspace A")],
    )
    approval = await repo.create_approval(
        workspace_id=workspace_a,
        principal_id=user_a,
        session_id=chat_session.session_id,
        message_id=message.message_id,
        tool_call_id="tc-1",
        tool_name="propose_case_create",
        tool_source=ToolSource.BUILTIN,
        arguments_preview={"title": "Case A"},
        risk_level=ToolRiskLevel.WRITE,
    )

    assert skill.workspace_id == workspace_a
    assert profile.workspace_id == workspace_a
    assert mcp.workspace_id == workspace_a
    assert command.workspace_id == workspace_a
    assert approval.workspace_id == workspace_a

    for table_name in tables.P39_TABLES:
        table = tables.metadata.tables[table_name]
        async with plain_transaction(role_engines[ROLE_API]) as session:
            unscoped = (await session.execute(sa.select(table.c.id))).all()
        assert unscoped == [], f"{table_name} leaked rows without scope"

        async with scoped_transaction(role_engines[ROLE_API], principal_id=user_b, workspace_id=workspace_b) as session:
            cross_ws = (await session.execute(sa.select(table.c.id))).all()
        assert cross_ws == [], f"{table_name} leaked rows across workspaces"

        async with scoped_transaction(role_engines[ROLE_API], principal_id=user_a, workspace_id=workspace_a) as session:
            own_rows = (await session.execute(sa.select(table.c.id))).all()
        assert len(own_rows) == 1, f"{table_name} did not return own workspace row"

    with pytest.raises(DBAPIError) as insert_err:
        async with plain_transaction(role_engines[ROLE_API]) as session:
            await session.execute(
                sa.insert(tables.workspace_skills).values(
                    workspace_id=workspace_a,
                    slug="illegal",
                    name="Illegal",
                    description="No scope",
                    body_markdown="x",
                )
            )
    assert "row-level security" in str(insert_err.value)
