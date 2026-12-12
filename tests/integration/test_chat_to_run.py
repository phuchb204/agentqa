from __future__ import annotations

import json
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio

from agentqa.contracts.models import GenerationRequest, GenerationResult, Usage
from agentqa.contracts.ports import GenerativeModelPort
from agentqa.platform.api.application import create_application
from agentqa.platform.api.runtime import PlatformRuntime, RuntimeProfile
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.security.taint import TaintRegistry
from agentqa.platform.storage.roles import ROLE_API, ROLE_WORKER
from tests.api.conftest import ORIGIN
from tests.support.security import create_user, create_workspace, login


class AdhocRunScriptedModel(GenerativeModelPort):
    def __init__(self) -> None:
        self._queue: list[str] = []

    def enqueue(self, *items: str) -> None:
        self._queue.extend(items)

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        text = self._queue.pop(0) if self._queue else "Hoàn tất."
        return GenerationResult(
            model="fake-chat-1",
            raw_text=text,
            usage=Usage(input_tokens=100, output_tokens=50),
        )


@pytest_asyncio.fixture(name="chat_to_run_env")
async def chat_to_run_env_fixture(test_db, tmp_path):
    verify_calls: list[dict] = []

    async def fake_verify_hook(workspace_id: UUID, principal_id: UUID, run_id: UUID, case_doc: dict) -> dict:
        verify_calls.append(
            {
                "workspace_id": str(workspace_id),
                "principal_id": str(principal_id),
                "run_id": str(run_id),
                "case_name": case_doc.get("name"),
            }
        )
        return {
            "verdict": "pass",
            "passed": 1,
            "failed": 0,
            "summary": "Verify độc lập xác nhận bước navigate thành công.",
        }

    model = AdhocRunScriptedModel()
    built = PlatformRuntime.build(
        profile=RuntimeProfile.local(),
        dsn_by_role={ROLE_API: test_db.dsn(ROLE_API), ROLE_WORKER: test_db.dsn(ROLE_WORKER)},
        artifact_store=FileSystemBlobStore(tmp_path / "blobs"),
        taint=TaintRegistry(),
        generative_model=model,
        adhoc_verify_hook=fake_verify_hook,
    )
    app = create_application(built)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    ) as client:
        yield built, client, model, verify_calls
    await built.aclose()


@pytest.mark.asyncio
async def test_chat_adhoc_qa_run_delegates_to_run_coordinator_and_verify(chat_to_run_env) -> None:
    runtime, client, model, verify_calls = chat_to_run_env
    _, username = await create_user(runtime, "runner-user", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-run-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    session_resp = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Chạy thử ad-hoc", "profile_slug": "build"},
    )
    assert session_resp.status_code == 201
    sid = session_resp.json()["session_id"]

    adhoc_case = {
        "schema_version": "case/1",
        "logical_key": "chat_login_smoke",
        "title": "Đăng nhập hợp lệ",
        "goal": "Kiểm tra mở trang đăng nhập thành công",
        "requirements": [],
        "source_defs": {},
        "postcondition_defs": {},
        "parameter_defs": {},
        "fixture_refs": [],
        "preconditions": [],
        "nodes": [
            {
                "kind": "action",
                "id": "open_login",
                "operation": "navigate",
                "value": {"kind": "literal", "value": "https://example.com/login"},
                "side_effect": "read",
                "postconditions": [],
            }
        ],
        "completion": {"required_nodes": ["open_login"], "required_assertions": []},
        "required_capabilities": [],
    }
    model.enqueue(
        "```json\n"
        + json.dumps(
            {
                "tool_call": {
                    "name": "start_adhoc_qa_run",
                    "arguments": {"case_document": adhoc_case},
                }
            }
        )
        + "\n```",
        "Đã uỷ quyền cho RunCoordinator và nhận verdict độc lập từ Verify.",
    )

    paused = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
        headers=headers,
        json={"content": "Chạy thử nhanh trang https://example.com"},
    )
    assert paused.status_code == 200
    approval = paused.json()["pending_approval"]
    assert approval is not None
    assert approval["tool_name"] == "start_adhoc_qa_run"
    assert len(verify_calls) == 0

    resumed = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/approvals/{approval['approval_id']}",
        headers=headers,
        json={"decision": "approved_session"},
    )
    assert resumed.status_code == 200
    assert len(verify_calls) == 1

    all_parts = [part for msg in resumed.json()["messages"] for part in msg["parts"]]
    run_cards = [p for p in all_parts if p.get("type") == "run_card"]
    verdict_cards = [p for p in all_parts if p.get("type") == "verdict_card"]
    assert len(run_cards) == 1
    assert len(verdict_cards) == 1
    assert verdict_cards[0]["data"]["verdict"] == "pass"
    assert run_cards[0]["data"]["run_id"] == verify_calls[0]["run_id"]
