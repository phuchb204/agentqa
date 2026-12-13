from __future__ import annotations

import json
from collections.abc import Sequence
from uuid import uuid4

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


class ScriptedChatModel(GenerativeModelPort):
    def __init__(self, responses: Sequence[str]) -> None:
        self._responses = list(responses)
        self.calls: list[GenerationRequest] = []

    def enqueue(self, *responses: str) -> None:
        self._responses.extend(responses)

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        self.calls.append(request)
        text = self._responses.pop(0) if self._responses else "Đã hoàn tất phân tích."
        return GenerationResult(
            model="fake-chat-1",
            raw_text=text,
            usage=Usage(input_tokens=120, output_tokens=40),
        )


@pytest_asyncio.fixture(name="chat_api_env")
async def chat_api_env_fixture(test_db, tmp_path):
    model = ScriptedChatModel([])
    built = PlatformRuntime.build(
        profile=RuntimeProfile.local(),
        dsn_by_role={ROLE_API: test_db.dsn(ROLE_API), ROLE_WORKER: test_db.dsn(ROLE_WORKER)},
        artifact_store=FileSystemBlobStore(tmp_path / "blobs"),
        taint=TaintRegistry(),
        generative_model=model,
    )
    app = create_application(built)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=ORIGIN,
        headers={"Origin": ORIGIN},
    ) as client:
        yield built, client, model
    await built.aclose()


def _parse_sse(raw: str) -> list[dict]:
    events: list[dict] = []
    for chunk in raw.split("\n\n"):
        lines = [line for line in chunk.splitlines() if line.strip()]
        if not lines:
            continue
        seq = None
        event_name = None
        data_lines: list[str] = []
        for line in lines:
            if line.startswith("id:"):
                seq = int(line[3:].strip())
            elif line.startswith("event:"):
                event_name = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if data_lines:
            payload = json.loads("\n".join(data_lines))
            events.append({"seq": seq, "event": event_name, "data": payload})
    return events


@pytest.mark.asyncio
async def test_chat_multi_turn_tool_call_and_sse_reconnect(chat_api_env) -> None:
    runtime, client, model = chat_api_env
    _, username = await create_user(runtime, "chat-user", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-chat-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    created = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Kiểm tra đăng nhập", "profile_slug": "build"},
    )
    assert created.status_code == 201
    sid = created.json()["session_id"]

    model.enqueue(
        '```json\n{"tool_call": {"name": "list_workspace_resources", "arguments": {"limit": 10}}}\n```',
        "Workspace hiện chưa có ca kiểm thử nào. Bạn có muốn tôi đề xuất ca mới không?",
    )
    sent = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
        headers=headers,
        json={"content": "Liệt kê tài nguyên trong workspace"},
    )
    assert sent.status_code == 200
    body = sent.json()
    assert body["pending_approval"] is None
    assert body["meter"] is not None
    roles = [m["role"] for m in body["messages"]]
    assert "user" in roles
    all_parts = [part for msg in body["messages"] for part in msg["parts"]]
    assert any(p.get("type") == "tool_call" for p in all_parts)
    assert any(p.get("type") == "tool_result" for p in all_parts)
    assert "assistant" in roles

    stream_all = await client.get(f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/stream?after_seq=0")
    assert stream_all.status_code == 200
    events_all = _parse_sse(stream_all.text)
    assert len(events_all) >= 3
    seqs = [e["seq"] for e in events_all if e["seq"] is not None]
    assert seqs == sorted(seqs)
    assert len(seqs) == len(set(seqs))

    mid_seq = seqs[1]
    stream_resumed = await client.get(f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/stream?after_seq={mid_seq}")
    assert stream_resumed.status_code == 200
    resumed_events = _parse_sse(stream_resumed.text)
    assert [e["seq"] for e in resumed_events if e["seq"] is not None] == [s for s in seqs if s > mid_seq]


@pytest.mark.asyncio
async def test_plan_mode_blocks_write_and_approval_flow_with_if_match(chat_api_env) -> None:
    runtime, client, model = chat_api_env
    _, username = await create_user(runtime, "plan-user", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-plan-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    plan_session = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Plan mode check", "profile_slug": "plan"},
    )
    assert plan_session.status_code == 201
    plan_sid = plan_session.json()["session_id"]

    model.enqueue(
        "```json\n"
        + json.dumps(
            {"tool_call": {"name": "propose_case_create", "arguments": {"name": "Login", "content": {"version": 1}}}}
        )
        + "\n```",
        "Ở chế độ Plan tôi không thể ghi thay đổi nên chỉ nêu kế hoạch.",
    )
    plan_res = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{plan_sid}/messages",
        headers=headers,
        json={"content": "Tạo giúp tôi ca kiểm thử đăng nhập"},
    )
    assert plan_res.status_code == 200
    assert plan_res.json()["pending_approval"] is None
    plan_parts = [part for msg in plan_res.json()["messages"] for part in msg["parts"]]
    denied_parts = [
        p
        for p in plan_parts
        if p.get("type") == "error" and (p.get("data") or {}).get("tool_name") == "propose_case_create"
    ]
    assert len(denied_parts) >= 1

    build_session = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Build approval flow", "profile_slug": "build"},
    )
    assert build_session.status_code == 201
    build_sid = build_session.json()["session_id"]

    case_content = {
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
                    "name": "propose_case_create",
                    "arguments": {
                        "logical_key": "chat_login_smoke",
                        "title": "Đăng nhập hợp lệ",
                        "content": case_content,
                    },
                }
            }
        )
        + "\n```",
        "Đã tạo diff proposal cho ca kiểm thử đăng nhập.",
    )
    paused = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{build_sid}/messages",
        headers=headers,
        json={"content": "Đề xuất tạo ca đăng nhập"},
    )
    assert paused.status_code == 200
    approval = paused.json()["pending_approval"]
    assert approval is not None
    assert approval["status"] == "pending"
    approval_id = approval["approval_id"]

    resumed = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{build_sid}/approvals/{approval_id}",
        headers=headers,
        json={"decision": "approved_once"},
    )
    assert resumed.status_code == 200
    assert resumed.json()["pending_approval"] is None
    diff_parts = [
        part for msg in resumed.json()["messages"] for part in msg["parts"] if part.get("type") == "diff_proposal"
    ]
    assert len(diff_parts) == 1

    proposal_data = diff_parts[0]["data"]
    apply_resp = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{build_sid}/proposals/apply",
        headers=headers,
        json={
            "kind": proposal_data["kind"],
            "payload": proposal_data,
        },
    )
    assert apply_resp.status_code == 200
    applied = apply_resp.json()["result"]
    entity_id = applied["case_id"]
    edit_version = applied["edit_version"]

    stale_apply = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{build_sid}/proposals/apply",
        headers={**headers, "If-Match": '"999"'},
        json={
            "kind": "case_patch",
            "payload": {
                "case_id": entity_id,
                "title": "Đăng nhập hợp lệ v2",
                "content": case_content,
            },
        },
    )
    assert stale_apply.status_code == 412

    valid_apply = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{build_sid}/proposals/apply",
        headers={**headers, "If-Match": f'"{edit_version}"'},
        json={
            "kind": "case_patch",
            "payload": {
                "case_id": entity_id,
                "title": "Đăng nhập hợp lệ v2",
                "content": case_content,
            },
        },
    )
    assert valid_apply.status_code == 200
    assert valid_apply.json()["result"]["edit_version"] == edit_version + 1


@pytest.mark.asyncio
async def test_chat_compact_and_cancel(chat_api_env) -> None:
    runtime, client, model = chat_api_env
    _, username = await create_user(runtime, "compact-user", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-cmp-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    created = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Phiên dài", "profile_slug": "build"},
    )
    sid = created.json()["session_id"]

    for idx in range(4):
        model.enqueue(f"Phản hồi bước {idx}")
        r = await client.post(
            f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
            headers=headers,
            json={"content": f"Câu hỏi kiểm thử số {idx}"},
        )
        assert r.status_code == 200

    model.enqueue("Tóm tắt nén phiên: giữ nguyên các bước kiểm thử đã trao đổi.")
    compacted = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/compact",
        headers=headers,
    )
    assert compacted.status_code == 200
    assert compacted.json()["summary"]

    cancelled = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/cancel",
        headers=headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["session_id"] == sid


@pytest.mark.asyncio
async def test_chat_viewer_blocked_and_patch_profile_syncs_plan_mode(chat_api_env) -> None:
    runtime, client, model = chat_api_env
    _, owner_name = await create_user(runtime, "chat-owner", "pw-123456")
    viewer_id, viewer_name = await create_user(runtime, "chat-viewer", "pw-123456")
    owner_csrf = await login(client, owner_name, "pw-123456")
    ws_id = await create_workspace(client, owner_csrf, f"ws-rbac-{uuid4().hex[:8]}")
    owner_headers = {"x-csrf-token": owner_csrf}

    add_member = await client.post(
        f"/api/v1/workspaces/{ws_id}/memberships",
        headers=owner_headers,
        json={"user_id": str(viewer_id), "role": "viewer"},
    )
    assert add_member.status_code in (200, 201)

    created = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=owner_headers,
        json={"title": "Sync profile test", "profile_slug": "build"},
    )
    assert created.status_code == 201
    sid = created.json()["session_id"]
    assert created.json()["mode"] == "build"

    patched = await client.patch(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}",
        headers=owner_headers,
        json={"profile_slug": "plan"},
    )
    assert patched.status_code == 200
    assert patched.json()["profile_slug"] == "plan"
    assert patched.json()["mode"] == "plan"

    tool_payload = json.dumps(
        {"tool_call": {"name": "propose_case_create", "arguments": {"logical_key": "k1", "title": "T"}}}
    )
    model.enqueue(
        f"```json\n{tool_payload}\n```",
        "Chế độ Plan chỉ đọc.",
    )
    plan_turn = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
        headers=owner_headers,
        json={"content": "Thử ghi sau khi chuyển profile sang plan"},
    )
    assert plan_turn.status_code == 200
    plan_parts = [p for m in plan_turn.json()["messages"] for p in m["parts"]]
    assert any(p.get("type") == "error" for p in plan_parts)

    viewer_csrf = await login(client, viewer_name, "pw-123456")
    viewer_headers = {"x-csrf-token": viewer_csrf}
    assert (
        await client.post(
            f"/api/v1/workspaces/{ws_id}/chat/sessions",
            headers=viewer_headers,
            json={"title": "Viewer forbidden"},
        )
    ).status_code == 403
    assert (
        await client.post(
            f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
            headers=viewer_headers,
            json={"content": "hello"},
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}",
            headers=viewer_headers,
            json={"title": "nope"},
        )
    ).status_code == 403
    assert (
        await client.delete(
            f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}",
            headers=viewer_headers,
        )
    ).status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["case", "suite"])
@pytest.mark.parametrize("decision", ["approved_once", "approved_session"])
async def test_chat_run_resolves_entity_revision_through_approval(chat_api_env, monkeypatch, kind, decision):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import UUID

    from tests.support.authoring import authored_case

    runtime, client, model = chat_api_env
    user_id, username = await create_user(runtime, "revision-run", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    workspace_id = await create_workspace(client, csrf, f"revision-{uuid4().hex[:8]}")
    scope = {"workspace_id": UUID(workspace_id), "principal_id": user_id}
    entity = await runtime.revisions.create_entity(**scope, kind=kind, logical_key="chat_ready")
    content = (
        authored_case("chat_ready")
        if kind == "case"
        else {"schema_version": "suite/1", "logical_key": "chat_ready", "case_refs": []}
    )
    revision = await runtime.revisions.promote_content(
        **scope, actor=username, kind=kind, entity_id=entity.id, content=content
    )
    outcome = SimpleNamespace(run_id=uuid4(), status="queued", blocked=False, blocked_reasons=[], planned_executions=1)
    submit = AsyncMock(return_value=outcome)
    monkeypatch.setattr(runtime.runs, "submit", submit)
    headers = {"x-csrf-token": csrf}
    session = await client.post(
        f"/api/v1/workspaces/{workspace_id}/chat/sessions",
        headers=headers,
        json={"title": "Chạy revision", "profile_slug": "build"},
    )
    sid = session.json()["session_id"]
    base = f"/api/v1/workspaces/{workspace_id}/chat/sessions/{sid}"
    tool = {"tool_call": {"name": f"start_{kind}_run", "arguments": {f"{kind}_id": str(entity.id)}}}
    model.enqueue(json.dumps(tool), "Đã chạy.")
    pending = await client.post(base + "/messages", headers=headers, json={"content": "Chạy ca đã lưu"})
    assert pending.status_code == 200, pending.text
    approval = pending.json()["pending_approval"]
    assert approval is not None
    result = await client.post(
        base + f"/approvals/{approval['approval_id']}", headers=headers, json={"decision": decision}
    )
    assert result.status_code == 200, result.text
    cards = [part for msg in result.json()["messages"] for part in msg["parts"] if part["type"] == "run_card"]
    assert cards[-1]["data"]["run_id"] == str(outcome.run_id)
    request = submit.call_args.args[0]
    assert (request.case_revision_ids[0] if kind == "case" else request.suite_revision_id) == revision.revision_id
    if decision == "approved_session":
        model.enqueue(json.dumps(tool), "Đã chạy tiếp.")
        automatic = await client.post(base + "/messages", headers=headers, json={"content": "Chạy thêm lần nữa"})
        assert automatic.status_code == 200, automatic.text
        assert automatic.json()["pending_approval"] is None
        assert submit.await_count == 2
    read_result = await runtime.chat_tools._execute_builtin(
        **scope, actor=username, tool_name=f"get_{kind}", arguments={f"{kind}_id": str(entity.id)}
    )
    assert read_result[0]["revisions"][0]["revision_id"] == str(revision.revision_id)


@pytest.mark.asyncio
async def test_chat_read_requirement_serializes_revision_id(chat_api_env):
    from uuid import UUID

    runtime, client, _ = chat_api_env
    user_id, username = await create_user(runtime, "read-requirement", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    workspace_id = await create_workspace(client, csrf, f"read-{uuid4().hex[:8]}")
    scope = {"workspace_id": UUID(workspace_id), "principal_id": user_id}
    entity = await runtime.revisions.create_entity(**scope, kind="requirement", logical_key="read_req")
    revision = await runtime.revisions.promote_content(
        **scope,
        actor=username,
        kind="requirement",
        entity_id=entity.id,
        content={
            "schema_version": "requirement/1",
            "logical_key": "read_req",
            "text": "Yêu cầu hồi quy",
            "acceptance_statements": [],
            "source_refs": [],
        },
    )
    result, _, _ = await runtime.chat_tools._execute_builtin(
        **scope, actor=username, tool_name="get_requirement", arguments={"requirement_id": str(entity.id)}
    )
    assert result["revisions"][0]["revision_id"] == str(revision.revision_id)
