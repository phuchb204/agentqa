from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from tools import start_demo
from tools.demo import wikipedia

from tests.support.taskboard import TaskboardServer


@pytest.mark.asyncio
@pytest.mark.parametrize("wiki,live", [(True, True), (True, False), (False, False)])
async def test_demo_chat_inventory(runtime, owner, monkeypatch, wiki, live):
    workspace_id, _, user_id = owner
    user = SimpleNamespace(id=UUID(user_id))
    workspace = SimpleNamespace(id=UUID(workspace_id))
    monkeypatch.setattr(runtime.users, "create", AsyncMock(return_value=user))
    monkeypatch.setattr(runtime.authorization, "create_workspace", AsyncMock(return_value=workspace))
    board = TaskboardServer(base_url="http://127.0.0.1:8123", control_token="test")
    monkeypatch.setattr(
        runtime.providers,
        "create_connection",
        AsyncMock(side_effect=[SimpleNamespace(connection_id=uuid4()) for _ in range(2)]),
    )
    monkeypatch.setattr(runtime.providers, "set_bindings", AsyncMock())
    paths = await start_demo.seed_demo(runtime, board, "test" if live else "", wiki=wiki)
    expected_sites = {"taskboard": "local"}
    expected_cases = {start_demo.CASE}
    if wiki:
        expected_sites[wikipedia.SITE] = "staging"
        expected_cases.update([wikipedia.CONTROL, wikipedia.RECOVERY])
        if live:
            expected_cases.add(wikipedia.AI_RECOVERY)
    assert set(paths) == expected_cases
    for tool in ("list_test_environments", "list_workspace_resources"):
        data, _, _ = await runtime.chat_tools._execute_builtin(
            workspace_id=workspace.id, principal_id=user.id, actor="demo", tool_name=tool, arguments={}
        )
        assert {item["website"]: item["profile"] for item in data["environments"]} == expected_sites
        if tool == "list_workspace_resources":
            assert {item["logical_key"] for item in data["cases"]} == expected_cases
