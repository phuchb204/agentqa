from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from types import SimpleNamespace
from unittest.mock import AsyncMock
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

    assert events_all[0]["data"]["completed_seq"] == seqs[-1]
    assert events_all[0]["data"]["latest_seq"] == seqs[-1]
    mid_seq = seqs[1]
    stream_resumed = await client.get(f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/stream?after_seq={mid_seq}")
    assert stream_resumed.status_code == 200
    resumed_events = _parse_sse(stream_resumed.text)
    assert [e["seq"] for e in resumed_events if e["seq"] is not None] == [s for s in seqs if s > mid_seq]


@pytest.mark.asyncio
async def test_chat_agent_loop_has_no_fixed_turn_limit(chat_api_env) -> None:
    runtime, client, model = chat_api_env
    _, username = await create_user(runtime, "chat-unbounded", "pw-123456")
    csrf = await login(client, username, "pw-123456")
    ws_id = await create_workspace(client, csrf, f"ws-unbounded-{uuid4().hex[:8]}")
    headers = {"x-csrf-token": csrf}

    created = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions",
        headers=headers,
        json={"title": "Không giới hạn vòng Chat", "profile_slug": "build"},
    )
    assert created.status_code == 201
    sid = created.json()["session_id"]

    model.enqueue(
        *[
            "```json\n"
            + json.dumps(
                {
                    "tool_call": {
                        "name": "list_sources",
                        "arguments": {"query": f"step-{idx}"},
                    }
                }
            )
            + "\n```"
            for idx in range(7)
        ],
        "Đã hoàn tất sau bảy vòng công cụ.",
    )
    result = await client.post(
        f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/messages",
        headers=headers,
        json={"content": "Thực hiện chuỗi tra cứu"},
    )

    assert result.status_code == 200
    assert len(model.calls) == 8
    parts = [part for message in result.json()["messages"] for part in message["parts"]]
    assert sum(part.get("type") == "tool_result" for part in parts) == 7
    texts = [part.get("text", "") for part in parts]
    assert not any("hết số vòng cho phép" in text for text in texts)
    assert any("Đã hoàn tất sau bảy vòng công cụ." in text for text in texts)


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
async def test_chat_compact_and_cancel(chat_api_env, monkeypatch) -> None:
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

    async def stalled(request):
        await asyncio.sleep(1)
        return GenerationResult(model="stub", raw_text="Trễ")

    with monkeypatch.context() as patch:
        patch.setattr(runtime.chat, "_model_timeout", 0.03)
        patch.setattr(model, "generate", stalled)
        timeout = await client.post(f"/api/v1/workspaces/{ws_id}/chat/sessions/{sid}/compact", headers=headers)
        assert timeout.status_code == 504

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
@pytest.mark.parametrize("decision", ["approved_once", "approved_session", "cancel"])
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
    intervening = await client.post(base + "/messages", headers=headers, json={"content": "Tin xen ngang"})
    assert intervening.status_code == 422
    assert submit.await_count == 0
    if decision == "cancel":
        assert (await client.post(base + "/cancel", headers=headers, json={})).status_code == 200
        stale = await client.post(
            base + f"/approvals/{approval['approval_id']}", headers=headers, json={"decision": "approved_once"}
        )
        assert stale.status_code == 422
        assert submit.await_count == 0
        return
    result = await client.post(
        base + f"/approvals/{approval['approval_id']}", headers=headers, json={"decision": decision}
    )
    assert result.status_code == 200, result.text
    duplicate = await client.post(
        base + f"/approvals/{approval['approval_id']}", headers=headers, json={"decision": decision}
    )
    assert duplicate.status_code == 422
    assert submit.await_count == 1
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


@pytest.mark.asyncio
async def test_chat_site_tools_resolve_only_unambiguous_workspace_environment(chat_api_env):
    from uuid import UUID

    from agentqa.platform.identity.models import IdentityError

    runtime, client, _ = chat_api_env
    uid, name = await create_user(runtime, "site-tools", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    workspace_id = await create_workspace(client, csrf, f"site-{uuid4().hex[:8]}")
    scope = {"workspace_id": UUID(workspace_id), "principal_id": uid}
    app = await runtime.revisions.create_entity(**scope, kind="environment", logical_key="shop", name="Shop")
    for profile in ("dev", "staging"):
        revision = await runtime.revisions.promote_content(
            **scope,
            actor=name,
            kind="environment",
            entity_id=app.id,
            content={
                "schema_version": "environment/1",
                "network_profile": profile,
                "base_url": f"https://{profile}.example.org/",
            },
        )
    tools = runtime.chat_tools
    rows, _, _ = await tools._execute_builtin(**scope, actor=name, tool_name="list_test_environments", arguments={})
    assert len(rows["environments"]) == 2
    assert await tools._environment_id(**scope, raw="staging") == revision.revision_id
    for raw in ("shop", None, str(uuid4())):
        with pytest.raises(IdentityError):
            await tools._environment_id(**scope, raw=raw)
    sources, _, _ = await tools._execute_builtin(**scope, actor=name, tool_name="list_sources", arguments={})
    assert sources["sources"] == []


@pytest.mark.asyncio
async def test_runner_cannot_use_site_authoring_tools(chat_api_env):
    from uuid import UUID

    from agentqa.platform.identity.models import ErrorCode, IdentityError

    runtime, client, _ = chat_api_env
    _, owner = await create_user(runtime, "site-owner", "pw-123456")
    runner_id, runner = await create_user(runtime, "site-runner", "pw-123456")
    csrf = await login(client, owner, "pw-123456")
    workspace = await create_workspace(client, csrf, f"site-rbac-{uuid4().hex[:8]}")
    member = await client.post(
        f"/api/v1/workspaces/{workspace}/memberships",
        headers={"x-csrf-token": csrf},
        json={"user_id": str(runner_id), "role": "runner"},
    )
    assert member.is_success
    for tool, arguments in (
        ("register_test_environment", {"website": "moc_shop", "base_url": "http://127.0.0.1:8765/"}),
        ("explore_site", {"environment_revision_id": "moc_shop"}),
        ("propose_test_cases", {"goal": "Thêm Sổ tay vào giỏ hàng"}),
    ):
        with pytest.raises(IdentityError) as error:
            await runtime.chat_tools._execute_builtin(
                workspace_id=UUID(workspace),
                principal_id=runner_id,
                actor=runner,
                tool_name=tool,
                arguments=arguments,
            )
        assert error.value.code == ErrorCode.PERMISSION_DENIED


@pytest.mark.asyncio
async def test_chat_can_register_environment_and_delegate_exploration(chat_api_env, monkeypatch):
    from uuid import UUID

    runtime, client, _ = chat_api_env
    uid, name = await create_user(runtime, "site-register", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    workspace_id = await create_workspace(client, csrf, f"site-register-{uuid4().hex[:8]}")
    scope = {"workspace_id": UUID(workspace_id), "principal_id": uid}
    registered, _, _ = await runtime.chat_tools._execute_builtin(
        **scope,
        actor=name,
        tool_name="register_test_environment",
        arguments={"website": "moc_store", "name": "Mộc store", "base_url": "http://127.0.0.1:8765/"},
    )
    assert registered["status"] == "ready"
    assert registered["network_profile"] == "dev"
    listed, _, _ = await runtime.chat_tools._execute_builtin(
        **scope, actor=name, tool_name="list_test_environments", arguments={}
    )
    assert listed["environments"][0]["website"] == "moc_store"

    async def register_again():
        result, _, _ = await runtime.chat_tools._execute_builtin(
            **scope,
            actor=name,
            tool_name="register_test_environment",
            arguments={"website": "moc_store", "base_url": "http://127.0.0.1:8765/shop/"},
        )
        return result

    first, second = await asyncio.gather(register_again(), register_again())
    assert first == second
    assert first["revision"] == 2
    assert first["base_url"] == "http://127.0.0.1:8765/shop/"

    fake_explore = AsyncMock(
        return_value=SimpleNamespace(
            job_id=uuid4(),
            state="succeeded",
            pages=[{"url": "http://127.0.0.1:8765/", "controls": [{"name": "Thêm vào giỏ"}]}],
            coverage_gaps=[],
            proposals=[{"title": "Kiểm tra giỏ hàng"}],
            write_allowed=False,
        )
    )
    monkeypatch.setattr(runtime.chat_tools._exploration, "create_job", fake_explore)
    explored, _, _ = await runtime.chat_tools._execute_builtin(
        **scope,
        actor=name,
        tool_name="explore_site",
        arguments={
            "environment_revision_id": registered["environment_revision_id"],
            "goal": "Khám phá giỏ hàng",
            "max_depth": 0,
        },
    )
    assert explored["state"] == "succeeded"
    assert explored["write_allowed"] is False
    fake_explore.assert_awaited_once()
    assert fake_explore.await_args.kwargs["max_depth"] == 0


@pytest.mark.asyncio
async def test_chat_can_request_multiple_case_proposals(chat_api_env, monkeypatch):
    from uuid import UUID

    runtime, client, _ = chat_api_env
    uid, name = await create_user(runtime, "multi-author", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    workspace_id = await create_workspace(client, csrf, f"multi-author-{uuid4().hex[:8]}")
    scope = {"workspace_id": UUID(workspace_id), "principal_id": uid}
    fake_job = SimpleNamespace(
        job_id=uuid4(),
        state="succeeded",
        model_requested="fake-chat-1",
        proposals=[
            SimpleNamespace(
                proposal_id=uuid4(),
                title="Thêm sản phẩm",
                case_kind="positive",
                requirement_keys=["cart"],
                content={"logical_key": "cart_add"},
                provenance=[],
                status="pending",
                rejection_reason=None,
            ),
            SimpleNamespace(
                proposal_id=uuid4(),
                title="Xóa sản phẩm",
                case_kind="negative",
                requirement_keys=["cart"],
                content={"logical_key": "cart_clear"},
                provenance=[],
                status="pending",
                rejection_reason=None,
            ),
        ],
    )
    fake_authoring = AsyncMock(return_value=fake_job)
    monkeypatch.setattr(runtime.chat_tools._authoring, "create_job", fake_authoring)
    result, _, _ = await runtime.chat_tools._execute_builtin(
        **scope,
        actor=name,
        tool_name="propose_test_cases",
        arguments={"goal": "Đề xuất ca cho giỏ hàng", "requirement_keys": ["cart"]},
    )
    assert len(result["proposals"]) == 2
    assert result["proposals"][0]["status"] == "pending"
    fake_authoring.assert_awaited_once()


@pytest.mark.asyncio
async def test_chat_committed_id_resume_cancel_and_provider_timeout(chat_api_env, monkeypatch):
    import asyncio

    runtime, client, model = chat_api_env
    _, name = await create_user(runtime, "chat-stop", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    wid = await create_workspace(client, csrf, f"stop-{uuid4().hex[:6]}")
    base = f"/api/v1/workspaces/{wid}/chat/sessions"
    headers = {"x-csrf-token": csrf}
    sid = (await client.post(base, headers=headers, json={"title": "Stop", "profile_slug": "build"})).json()[
        "session_id"
    ]
    base += f"/{sid}"
    started = asyncio.Event()

    async def slow(request):
        started.set()
        await asyncio.sleep(5)
        return GenerationResult(model="stub", raw_text="Trễ")

    monkeypatch.setattr(model, "generate", slow)
    mid = str(uuid4())

    async def send(key):
        return await client.post(
            base + "/messages", headers={**headers, "X-Chat-Message-Id": key}, json={"content": "Lặp"}
        )

    task = asyncio.create_task(send(mid))
    await asyncio.wait_for(started.wait(), 3)
    assert (await client.post(base + "/cancel", headers=headers, json={})).status_code == 200
    done = await asyncio.wait_for(task, 1.5)
    assert done.json()["session"]["status"] == "cancelled"
    assert [m["message_id"] for m in done.json()["messages"]] == [mid]
    assert (await send(mid)).status_code >= 400
    monkeypatch.setattr(runtime.chat, "_model_timeout", 0.05)
    assert (await send(str(uuid4()))).status_code >= 400
    messages = (await client.get(base + "/messages")).json()["items"]
    assert [m["role"] for m in messages] == ["user", "user"]
    frames = _parse_sse((await client.get(base + "/stream", headers={"Last-Event-ID": "2"})).text)
    assert all(item["seq"] > 2 for item in frames if item["seq"])
    assert frames[-2]["event"] == "turn.failed"


@pytest.mark.asyncio
async def test_repeated_reads_execute_and_missing_target_is_rejected(chat_api_env, monkeypatch):
    from agentqa.contracts.models import ToolCallSpec

    runtime, client, model = chat_api_env
    _, name = await create_user(runtime, "chat-tools", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    wid = await create_workspace(client, csrf, f"tools-{uuid4().hex[:6]}")
    base = f"/api/v1/workspaces/{wid}/chat/sessions"
    headers = {"x-csrf-token": csrf}
    sid = (await client.post(base, headers=headers, json={"title": "Tools", "profile_slug": "build"})).json()[
        "session_id"
    ]

    async def generate(request):
        model.calls.append(request)
        if len(model.calls) == 1:
            return GenerationResult(
                model="fake",
                tool_calls=[
                    ToolCallSpec(call_id=str(i), name=t, arguments={})
                    for i, t in enumerate(["list_workspace_resources", "list_workspace_resources", "start_case_run"])
                ],
            )
        if len(model.calls) == 2:
            return GenerationResult(
                model="fake",
                tool_calls=[ToolCallSpec(call_id="3", name="list_workspace_resources", arguments={})],
            )
        return GenerationResult(model="fake", raw_text="Cần mã ca.")

    monkeypatch.setattr(model, "generate", generate)
    result = await client.post(base + f"/{sid}/messages", headers=headers, json={"content": "Xem workspace"})
    assert result.status_code == 200
    assert result.json()["pending_approval"] is None
    parts = [p for msg in result.json()["messages"] for p in msg["parts"]]
    results = [p["data"] for p in parts if p["type"] == "tool_result"]
    assert [data["tool_call_id"] for data in results] == ["0", "1", "3"]
    assert all(data["ok"] for data in results)
    assert any(p["type"] == "error" and "start_case_run" in p["text"] for p in parts)
    assert parts[-1]["text"] == "Cần mã ca."
    assert result.json()["warnings"] == []
    assert len(model.calls) == 3
    assert "list_workspace_resources" in str(model.calls[-1].messages)


@pytest.mark.parametrize(
    ("tool_name", "arguments"),
    [("start_case_run", {"logical_key": "login"}), ("propose_test_cases", {"goal": "Đăng nhập"})],
)
@pytest.mark.asyncio
async def test_repeated_tool_respects_approval_scope(chat_api_env, monkeypatch, tool_name, arguments):
    runtime, client, model = chat_api_env
    _, name = await create_user(runtime, f"approval-{uuid4().hex[:8]}", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    wid = await create_workspace(client, csrf, f"repeat-{uuid4().hex[:6]}")
    base = f"/api/v1/workspaces/{wid}/chat/sessions"
    headers = {"x-csrf-token": csrf}
    session = await client.post(base, headers=headers, json={"title": "Duyệt công cụ", "profile_slug": "build"})
    base += f"/{session.json()['session_id']}"
    execute = AsyncMock(return_value=({"ok": True}, [], None))
    monkeypatch.setattr(runtime.chat_tools, "_execute_builtin", execute)
    call = json.dumps({"tool_call": {"name": tool_name, "arguments": arguments}})
    model.enqueue(call, call, call, "Đã xử lý ba lần.")

    sent = await client.post(f"{base}/messages", headers=headers, json={"content": "Thực hiện ba lần"})
    first = sent.json()["pending_approval"]
    assert first["tool_name"] == tool_name
    execute.assert_not_awaited()
    once = await client.post(
        f"{base}/approvals/{first['approval_id']}", headers=headers, json={"decision": "approved_once"}
    )
    execute.assert_awaited_once()
    second = once.json()["pending_approval"]
    assert second is not None
    assert second["tool_name"] == tool_name
    assert second["approval_id"] != first["approval_id"]
    resumed = await client.post(
        f"{base}/approvals/{second['approval_id']}", headers=headers, json={"decision": "approved_session"}
    )
    assert resumed.json()["pending_approval"] is None
    assert resumed.json()["messages"][-1]["parts"][-1]["text"] == "Đã xử lý ba lần."
    assert execute.await_count == 3
    assert all(tool_name in {tool.name for tool in request.tools} for request in model.calls)


@pytest.mark.asyncio
async def test_driver_usage_counted_once_per_generation_and_compaction(chat_api_env, monkeypatch):
    from datetime import UTC, datetime

    from agentqa.contracts.models import ModelCallRecord
    from agentqa.models.usage import CallLedger

    runtime, client, model = chat_api_env
    ledger = CallLedger()
    monkeypatch.setattr(runtime.chat, "_ledger", ledger)

    async def resolve(*, ledger, **kwargs):
        async def generate(request):
            result = await model.generate(request)
            ledger.record(
                ModelCallRecord(
                    call_id=uuid4(),
                    group_id=uuid4(),
                    requested_model=result.model,
                    started_at=datetime.now(UTC),
                    usage=result.usage,
                    purpose=request.purpose,
                )
            )
            return result

        return SimpleNamespace(model=SimpleNamespace(generate=generate))

    monkeypatch.setattr(runtime.provider_resolver, "resolve_llm", resolve)
    _, name = await create_user(runtime, "usage", "pw-123456")
    csrf = await login(client, name, "pw-123456")
    wid = await create_workspace(client, csrf, f"usage-{uuid4().hex[:6]}")
    base = f"/api/v1/workspaces/{wid}/chat/sessions"
    headers = {"x-csrf-token": csrf}
    sid = (await client.post(base, headers=headers, json={"title": "Usage"})).json()["session_id"]
    for path, data in [("messages", {"content": "Chào"}), ("compact", {})]:
        response = await client.post(f"{base}/{sid}/{path}", headers=headers, json=data)
        assert response.status_code == 200, response.text
    assert len(model.calls) == 2
    assert len(ledger.records) == 2
    assert all(record.group_id for record in ledger.records)
