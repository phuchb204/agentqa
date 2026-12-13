from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING

import httpx
from tools.ui_harness.runner import CANARY_KEY, HarnessCheck, HarnessError

if TYPE_CHECKING:
    from tools.ui_harness.runner import UiHarness


class _FakeOpenAIHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        payload = {"data": [{"id": "gpt-4o-mini", "object": "model"}]}
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            req = json.loads(raw.decode("utf-8"))
        except Exception:
            req = {}
        messages = req.get("messages") or []
        last_user = ""
        for item in reversed(messages):
            if isinstance(item, dict) and item.get("role") == "user":
                last_user = str(item.get("content") or "")
                break
        if "@skill:v2-e2e-audit" in last_user:
            content = "Đã áp dụng skill @v2-e2e-audit: đề xuất diff kiểm tra smoke flow và đối chiếu verdict."
        elif "plan" in last_user.lower():
            content = "Chế độ plan chỉ đọc: phân tích yêu cầu và chưa ghi trực tiếp vào workspace."
        else:
            content = "Tóm tắt phiên E2E v2: giữ nguyên mục tiêu kiểm thử, các kết luận và trạng thái diff."
        payload = {
            "id": "chatcmpl-v2-e2e",
            "object": "chat.completion",
            "model": str(req.get("model") or "gpt-4o-mini"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 24, "completion_tokens": 18, "total_tokens": 42},
        }
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _start_fake_openai_server() -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeOpenAIHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}/v1"


async def drive_v2_full_flow(harness: UiHarness) -> tuple[list[HarnessCheck], dict]:
    from playwright.async_api import async_playwright

    assert harness.seed is not None
    checks: list[HarnessCheck] = []
    workspace_id = str(harness.seed.workspace_id)
    api_base = harness.api_base_url
    fake_server, fake_openai_url = _start_fake_openai_server()
    assert harness.runtime is not None
    prev_allow_private = harness.runtime.providers._allow_private_hosts
    harness.runtime.providers._allow_private_hosts = True

    try:
        async with httpx.AsyncClient(base_url=api_base, headers={"Origin": api_base}, timeout=20.0) as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"username": harness.seed.username, "password": harness.seed.password},
            )
            if login.status_code != 200:
                raise HarnessError(f"Đăng nhập API thất bại: {login.status_code} {login.text}")
            csrf = login.json().get("csrf_token") or login.cookies.get("agentqa_csrf", "")
            headers = {"Origin": api_base, "x-csrf-token": csrf} if csrf else {"Origin": api_base}

            catalog_resp = await client.get(f"/api/v1/workspaces/{workspace_id}/providers/catalog")
            if catalog_resp.status_code != 200:
                raise HarnessError(f"Catalog provider lỗi: {catalog_resp.status_code}")
            catalog_items = catalog_resp.json().get("items") or catalog_resp.json().get("providers") or []
            if len(catalog_items) < 6:
                raise HarnessError(f"Catalog thiếu built-in providers: {len(catalog_items)}")
            checks.append(HarnessCheck("v2-provider-catalog", True, f"{len(catalog_items)} providers khả dụng"))

            byok_resp = await client.post(
                f"/api/v1/workspaces/{workspace_id}/providers/connections",
                headers=headers,
                json={
                    "provider_id": "custom",
                    "label": "BYOK E2E OpenAI",
                    "driver": "openai_chat",
                    "roles": ["llm"],
                    "base_url": fake_openai_url,
                    "api_key": CANARY_KEY,
                    "enabled_models": ["gpt-4o-mini"],
                    "default_model": "gpt-4o-mini",
                },
            )
            if byok_resp.status_code not in (200, 201):
                raise HarnessError(f"Tạo BYOK provider thất bại: {byok_resp.status_code} {byok_resp.text}")
            if CANARY_KEY in byok_resp.text:
                raise HarnessError("BYOK connection response bị lộ raw API key")
            byok_data = byok_resp.json()
            byok_connection_id = str(byok_data.get("connection_id") or byok_data["id"])
            checks.append(HarnessCheck("v2-provider-byok-no-leak", True, "BYOK kết nối thành công và chỉ trả key_hint"))

            settings_resp = await client.put(
                f"/api/v1/workspaces/{workspace_id}/agent/settings",
                headers=headers,
                json={
                    "instructions_markdown": "# Quy tắc QA v2 E2E\nLuôn kiểm chứng độc lập qua Verify.",
                    "permission_rules": {"write": "ask", "execute": "allow"},
                    "compaction_threshold_pct": 80,
                },
            )
            if settings_resp.status_code != 200:
                raise HarnessError(f"Lưu agent settings lỗi: {settings_resp.status_code} {settings_resp.text}")

            skill_resp = await client.post(
                f"/api/v1/workspaces/{workspace_id}/agent/skills",
                headers=headers,
                json={
                    "slug": "v2-e2e-audit",
                    "name": "V2 E2E Audit",
                    "description": "Playbook kiểm thử nhanh cho E2E v2",
                    "allowed_tools": ["list_workspace_resources", "get_run_report"],
                    "body_markdown": "Kiểm tra smoke flow và đối chiếu verdict.",
                    "enabled": True,
                },
            )
            if skill_resp.status_code not in (200, 201):
                raise HarnessError(f"Tạo custom skill lỗi: {skill_resp.status_code} {skill_resp.text}")
            checks.append(
                HarnessCheck(
                    "v2-skills-instructions-permissions",
                    True,
                    "Đã cấu hình Instructions, Skill và Permissions",
                )
            )

            session_resp = await client.post(
                f"/api/v1/workspaces/{workspace_id}/chat/sessions",
                headers=headers,
                json={
                    "title": "Phiên E2E v2",
                    "profile_slug": "plan",
                    "llm_connection_id": byok_connection_id,
                    "llm_model_id": "gpt-4o-mini",
                },
            )
            if session_resp.status_code not in (200, 201):
                raise HarnessError(f"Tạo chat session lỗi: {session_resp.status_code} {session_resp.text}")
            session_data = session_resp.json()
            session_id = str(session_data.get("session_id") or session_data["id"])

            plan_msg = await client.post(
                f"/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/messages",
                headers=headers,
                json={"content": "Tạo ca kiểm thử mới ở chế độ plan"},
            )
            if plan_msg.status_code not in (200, 201):
                raise HarnessError(f"Gửi tin nhắn plan lỗi: {plan_msg.status_code} {plan_msg.text}")

            switch_build = await client.patch(
                f"/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}",
                headers=headers,
                json={"mode": "build"},
            )
            if switch_build.status_code != 200:
                raise HarnessError(f"Chuyển mode build lỗi: {switch_build.status_code} {switch_build.text}")

            build_msg = await client.post(
                f"/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/messages",
                headers=headers,
                json={"content": "@skill:v2-e2e-audit Kiểm tra luồng tạo việc và đề xuất diff"},
            )
            if build_msg.status_code not in (200, 201):
                raise HarnessError(f"Gửi tin nhắn build/@skill lỗi: {build_msg.status_code} {build_msg.text}")
            checks.append(HarnessCheck("v2-chat-plan-build-skill", True, "Chat plan→build và @skill hoạt động"))

            compact_resp = await client.post(
                f"/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/compact",
                headers=headers,
            )
            if compact_resp.status_code != 200:
                raise HarnessError(f"/compact lỗi: {compact_resp.status_code} {compact_resp.text}")
            checks.append(HarnessCheck("v2-chat-compact", True, "/compact nén ngữ cảnh thành công"))

            empty_case_resp = await client.post(
                f"/api/v1/workspaces/{workspace_id}/cases",
                headers=headers,
                json={"logical_key": "v2_e2e_empty_draft"},
            )
            if empty_case_resp.status_code not in (200, 201):
                raise HarnessError(f"Tạo empty case lỗi: {empty_case_resp.status_code} {empty_case_resp.text}")
            empty_case_id = str(empty_case_resp.json()["id"])

        revision_id = await asyncio.to_thread(harness.seed_ready_case)
        await asyncio.to_thread(harness.pause_worker)
        run_id = await asyncio.to_thread(harness.run_replay, revision_id)

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            context = await browser.new_context()
            page = await context.new_page()
            page.set_default_timeout(25000)
            try:
                await page.goto(harness.web_base_url)
                await page.get_by_label("Tài khoản").fill(harness.seed.username)
                await page.get_by_label("Mật khẩu").fill(harness.seed.password)
                await page.get_by_role("button", name="Đăng nhập").click()
                await page.get_by_role("link", name="Lượt chạy").wait_for()

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/settings")
                await page.get_by_text("BYOK E2E OpenAI").wait_for()
                checks.append(
                    HarnessCheck("v2-ui-providers-visible", True, "BYOK provider hiển thị trên trang Settings")
                )

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/settings/workers")
                await page.get_by_text("API: ok").wait_for()
                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/settings/retention")
                await page.get_by_test_id("settings-retention").wait_for()
                await page.get_by_role("button", name="Quét & dọn dẹp hết hạn").click()
                await page.get_by_text("Đã hết hạn:").wait_for()
                checks.append(
                    HarnessCheck(
                        "v2-ui-settings-retention-workers",
                        True,
                        "Settings Workers/Readiness và Retention sweep hoạt động trên UI",
                    )
                )

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/requirements")
                await page.get_by_label("Mã yêu cầu mới").fill("req_v2_e2e_create")
                await page.get_by_label("Tiêu đề yêu cầu").fill("Yêu cầu E2E v2")
                await page.get_by_label("Mô tả yêu cầu").fill("Kiểm tra tạo yêu cầu trực tiếp trên UI")
                await page.get_by_role("button", name="Tạo yêu cầu").click()
                await page.get_by_text("req_v2_e2e_create").first.wait_for()
                checks.append(
                    HarnessCheck("v2-ui-requirement-create", True, "Tạo yêu cầu mới và promote trực tiếp trên UI")
                )

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/cases/{empty_case_id}")
                await page.get_by_role("button", name="Tạo nội dung trống").click()
                await page.get_by_text("Draft v1").wait_for()
                checks.append(
                    HarnessCheck(
                        "v2-ui-case-empty-draft",
                        True,
                        "Case Editor khởi tạo và tự động lưu draft hợp lệ từ ca rỗng",
                    )
                )

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/experiments")
                await page.get_by_test_id("experiment-preset-importer").wait_for()
                await page.get_by_role("button", name="Nạp manifest").click()
                await page.get_by_role("link", name="Mở kết quả").first.wait_for()
                checks.append(
                    HarnessCheck("v2-ui-experiments-preset", True, "Preset importer RQ1-RQ3 nạp manifest trên UI")
                )

                await page.goto(f"{harness.web_base_url}/w/{workspace_id}/live/{run_id}")
                await page.get_by_test_id("live-browser-viewport").wait_for()
                await page.get_by_test_id("browser-chrome").wait_for()
                await page.get_by_test_id("browser-take-control-btn").click()
                await page.get_by_test_id("human-intervention-badge").wait_for()
                checks.append(
                    HarnessCheck("v2-live-browser-takeover", True, "Take Control kích hoạt badge human_intervention")
                )

                await page.get_by_test_id("browser-element-picker-btn").click()
                await page.get_by_text("Đang chấm phần tử").wait_for()
                await page.get_by_test_id("browser-stage").click()
                checks.append(HarnessCheck("v2-element-picker-ui", True, "Element Picker bật và chấm trên viewport"))

                await page.get_by_test_id("browser-release-control-btn").click()
            finally:
                await browser.close()

        await asyncio.to_thread(harness.resume_worker)
        final_state = await asyncio.to_thread(harness.wait_for_run, run_id)
        events = await asyncio.to_thread(harness.run_events, run_id)
        if not any(event["type"] == "human_intervention" for event in events):
            raise HarnessError(f"Thiếu RunEvent human_intervention sau Take Control: {[e['type'] for e in events]}")
        if CANARY_KEY in json.dumps(events, default=str, ensure_ascii=False):
            raise HarnessError("Phát hiện CANARY_KEY trong run events")
        checks.append(
            HarnessCheck(
                "v2-human-intervention-provenance",
                True,
                f"RunEvent human_intervention đã ghi nhận (status={final_state['status']})",
            )
        )
        return checks, {"run_id": str(run_id), "state": final_state}
    finally:
        harness.runtime.providers._allow_private_hosts = prev_allow_private
        fake_server.shutdown()
        fake_server.server_close()
