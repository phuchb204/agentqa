from __future__ import annotations

import argparse
import asyncio
import os
import secrets
import shutil
import subprocess
import sys
import webbrowser
from contextlib import nullcontext
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn
from playwright.async_api import async_playwright, expect
from tests.support.replay import seed_environment_revision
from tests.support.taskboard import TaskboardServer, start_taskboard_server
from tools.run_ui_e2e import _web_dist_stale
from tools.ui_harness.authoring_model import authored_taskboard_case
from tools.ui_harness.supervisor import sanitized_environment

from agentqa.platform.api.application import create_application
from agentqa.platform.api.runtime import PlatformRuntime, RuntimeProfile
from agentqa.platform.artifacts.store import FileSystemBlobStore
from agentqa.platform.security.credentials import DATA_KEY_BYTES, MasterKeyring
from agentqa.platform.storage import roles
from agentqa.platform.storage.migrate import upgrade

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "apps/web/dist"
CASE = "taskboard_create_item"
GO_URL = "https://opencode.ai/inference/go/openai/v1"
DECISION_URL = "https://opencode.ai/inference/go/systemone/v1"


class StartupError(Exception):
    pass


def prepare_services() -> None:
    print("1/3 · Kiểm tra Docker và PostgreSQL...")
    if not shutil.which("docker"):
        raise StartupError("Cần cài Docker Desktop.")
    if subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        raise StartupError("Mở Docker Desktop, chờ Engine chạy rồi mở lại start-demo.cmd.")
    compose = ["docker", "compose", "-f", "infra/compose.test.yml"]
    os.environ["COMPOSE_DISABLE_ENV_FILE"] = "1"
    subprocess.run([*compose, "up", "-d", "--no-recreate", "--wait", "postgres"], check=True)
    address = subprocess.check_output([*compose, "port", "postgres", "5432"], text=True).strip()
    if address != "127.0.0.1:" + os.environ.get("AGENTQA_TEST_PGPORT", "55432"):
        raise StartupError("Cổng PostgreSQL khác profile test. Kiểm tra AGENTQA_TEST_PGPORT.")
    if _web_dist_stale(DIST / "index.html"):
        pnpm = shutil.which("pnpm")
        if not pnpm:
            raise StartupError("Cần Node 24 và pnpm 10 để build giao diện.")
        print("Đang chuẩn bị giao diện...")
        subprocess.run([pnpm, "--dir", "apps/web", "install", "--frozen-lockfile"], check=True)
        subprocess.run([pnpm, "--dir", "apps/web", "build"], check=True)
    os.environ["AGENTQA_WEB_DIST"] = str(DIST)


def go_key() -> str:
    path = ROOT / ".env"
    if not path.is_file():
        return ""
    fields = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, _, value = line.partition("=")
        if name.strip() in {"AGENTQA_LLM_PROVIDER", "AGENTQA_LLM_API_KEY"}:
            fields[name.strip()] = value.strip().strip("\"'")
    if fields.get("AGENTQA_LLM_PROVIDER", "opencode_go") != "opencode_go":
        return ""
    return fields.get("AGENTQA_LLM_API_KEY", "")


async def seed_demo(runtime: PlatformRuntime, board: TaskboardServer, key: str) -> str:
    user = await runtime.users.create(username="demo", password=secrets.token_urlsafe(24))
    workspace = await runtime.authorization.create_workspace(actor_id=user.id, slug="taskboard", name="Taskboard")
    scope = {"workspace_id": workspace.id, "principal_id": user.id}
    namespace = f"demo-{uuid4().hex[:10]}"
    await seed_environment_revision(
        runtime.engines,
        **scope,
        content={
            "target_base_url": f"{board.base_url}/{namespace}",
            "fixture_ref": "taskboard@1",
            "namespace": namespace,
            "parameters": {"item_name": "Việc UI E2E"},
        },
    )
    requirement = {
        "schema_version": "requirement/1",
        "logical_key": "create_item",
        "text": "Người dùng tạo việc mới và việc xuất hiện đúng một lần",
        "source_refs": ["flow_source"],
        "acceptance_statements": ["Việc mới xuất hiện đúng một lần"],
    }
    case = authored_taskboard_case({"settle_seconds": 2})
    case["logical_key"] = CASE
    for kind, content in (("requirement", requirement), ("case", case)):
        entity = await runtime.revisions.create_entity(**scope, kind=kind, logical_key=content["logical_key"])
        await runtime.revisions.promote_content(**scope, actor="demo", kind=kind, entity_id=entity.id, content=content)
    if key:
        connections = []
        for provider, label, url, model in (
            ("opencode_go", "OpenCode Go", GO_URL, "deepseek-v4.1-flash"),
            ("opencode_go_decision", "OpenCode Go Decision", DECISION_URL, "gemini-decision-2"),
        ):
            connection = await runtime.providers.create_connection(
                **scope,
                actor="demo",
                provider_id=provider,
                label=label,
                api_key=key,
                base_url=url,
                enabled_models=[model],
                default_model=model,
            )
            connections.append(connection.connection_id)
        await runtime.providers.set_bindings(
            **scope, llm_connection_id=connections[0], decision_connection_id=connections[1]
        )
        print("Đã cấu hình OpenCode Go · DeepSeek V4.1 Flash + Gemini Decision 2. Chat và chạy AI có thể tính phí.")
    return f"/w/{workspace.id}/cases/{entity.id}"


async def open_case(url: str, *, live: bool, check: bool) -> None:
    async with async_playwright() as playwright:
        if not Path(playwright.chromium.executable_path).is_file():
            print("Đang cài Chromium lần đầu...")
            subprocess.run(
                [sys.executable, "-m", "playwright", "install", "chromium"], check=True, env=sanitized_environment()
            )
        browser = await playwright.chromium.launch(headless=check, channel="chromium", env=sanitized_environment())
        page = await browser.new_page(no_viewport=True)
        await page.goto(url)
        await page.get_by_role("link", name="Lượt chạy").wait_for()
        if page.url != url:
            await page.goto(url)
        await page.get_by_role("button", name="Chọn environment").click()
        await page.get_by_role("menuitem").filter(has_text="127.0.0.1").click()
        await page.get_by_role("button", name="Chọn policy thực thi").click()
        policy = "Decision\u2013LLM Cascade" if live else "Replay (Kịch bản cố định)"
        await page.get_by_role("menuitem", name=policy, exact=True).click()
        run = page.get_by_role("button", name="Chạy revision sẵn sàng")
        await expect(run).to_be_enabled()
        print(f"Sẵn sàng · {policy} · {url}")
        if check:
            async with page.expect_response(
                lambda r: r.request.method == "POST" and r.url.endswith("/runs")
            ) as pending:
                await run.click()
            response = await pending.value
            receipt = await response.json()
            if response.status != 202 or receipt.get("blocked"):
                raise StartupError(f"Không tiếp nhận được ca mẫu, HTTP {response.status}.")
            run_id = receipt["run_id"]
            await page.get_by_role("link", name="run " + run_id[:8]).click()
            print(f"Đã tiếp nhận {run_id[:8]} · Đang chờ kết quả...")
            await page.get_by_text("Lượt chạy đã kết thúc", exact=True).first.wait_for(timeout=120000)
            print("Đang kiểm tra báo cáo...")
            await page.get_by_role("link", name="Xem chi tiết").first.click()
            await expect(page.get_by_text("Gate: passed", exact=True)).to_be_visible()
            await expect(page.get_by_role("row").filter(has_text="item_exists_once")).to_contain_text("count=1")
            print(f"OK · {run_id[:8]} · HTTP 202 · item_exists_once count=1 · Gate passed")
            await browser.close()
        else:
            print("Giữ cửa sổ này mở. Đóng Chromium khi kết thúc để dọn phiên demo.")
            while browser.is_connected():
                await asyncio.sleep(0.5)


async def serve(runtime: PlatformRuntime, path: str, *, live: bool, check: bool) -> None:
    config = uvicorn.Config(
        create_application(runtime), host="127.0.0.1", port=0 if path else 8000, log_level="warning"
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if task.done():
                await task
                raise StartupError("API không khởi động được.")
            await asyncio.sleep(0.1)
        port = server.servers[0].sockets[0].getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        async with httpx.AsyncClient(trust_env=False) as client:
            if (await client.get(url + "/health/ready")).status_code != 200:
                raise StartupError("API chưa sẵn sàng. Kiểm tra PostgreSQL và thư mục artifacts.")
        print(f"3/3 · AgentQA {url}")
        if path:
            factory = asyncio.ProactorEventLoop if sys.platform == "win32" else asyncio.new_event_loop
            await asyncio.to_thread(asyncio.run, open_case(url + path, live=live, check=check), loop_factory=factory)
        else:
            print("Workspace local · Dừng bằng Ctrl+C.")
            webbrowser.open(url)
            await task
    finally:
        server.should_exit = True
        await task


async def start(args: argparse.Namespace) -> None:
    print("2/3 · Khởi tạo dữ liệu và worker...")
    database = "agentqa" if args.app else "agentqa_demo_" + uuid4().hex
    admin = roles.admin_dsn()
    await roles.bootstrap_profile(admin)
    await roles.create_database(admin, database)
    try:
        await upgrade(roles.role_dsn(roles.ROLE_MIGRATE, database))
        with nullcontext() if args.app else start_taskboard_server() as board:
            key = ""
            keyring = None
            if board:
                os.environ["AGENTQA_FIXTURE_BASE_URL"] = board.base_url
                os.environ["AGENTQA_FIXTURE_ORIGIN"] = board.base_url.removeprefix("http://")
                os.environ["AGENTQA_FIXTURE_CONTROL_TOKEN"] = board.control_token
                if not args.offline and not args.check:
                    key = go_key()
                    if not key:
                        print("Không tìm thấy khóa OpenCode Go trong .env. Dùng Replay.")
                master = secrets.token_bytes(DATA_KEY_BYTES)
                keyring = MasterKeyring({1: master}, 1)
                os.environ["AGENTQA_DEMO_MASTER_KEY"] = master.hex()
                os.environ["AGENTQA_AGENT_MODELS"] = "byok" if key else "none"
            runtime = PlatformRuntime.build(
                profile=RuntimeProfile.local(auto_login=True, embedded_worker=True),
                dsn_by_role={
                    role: roles.role_dsn(role, database)
                    for role in (roles.ROLE_API, roles.ROLE_WORKER, roles.ROLE_SUPERVISOR)
                },
                master_keyring=keyring,
                artifact_store=FileSystemBlobStore(ROOT / "artifacts" / "local" / database),
            )
            try:
                path = await seed_demo(runtime, board, key) if board else ""
            except BaseException:
                await runtime.aclose()
                raise
            await serve(runtime, path, live=bool(key), check=args.check)
    finally:
        if not args.app:
            await roles.drop_database(admin, database)
            print("Đã dọn database demo.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Mở AgentQA với ca mẫu Taskboard và OpenCode Go.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--app", action="store_true", help="Mở workspace local trên cổng 8000")
    modes.add_argument("--offline", action="store_true", help="Dùng Replay, bỏ qua khóa")
    modes.add_argument("--check", action="store_true", help="Tự kiểm tra Replay bằng Chromium ẩn")
    args = parser.parse_args()
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "benchmarks/apps/taskboard"))
    for name in list(os.environ):
        if name.startswith("AGENTQA_") and name != "AGENTQA_TEST_PGPORT":
            os.environ.pop(name)
    try:
        prepare_services()
        asyncio.run(start(args), loop_factory=asyncio.SelectorEventLoop)
    except KeyboardInterrupt:
        return 0
    except StartupError as exc:
        print(exc)
        return 1
    except Exception as exc:
        print(f"Khởi động thất bại ({type(exc).__name__}). Kiểm tra Docker, Chromium và chạy start-demo.cmd --check.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
