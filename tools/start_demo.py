from __future__ import annotations

import argparse
import asyncio
import json
import os
import secrets
import shutil
import subprocess
import sys
import webbrowser
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import httpx
import uvicorn
from playwright.async_api import Page, async_playwright, expect
from tests.support.replay import seed_environment_revision
from tests.support.taskboard import TaskboardServer, start_taskboard_server
from tools.demo import wikipedia
from tools.run_ui_e2e import _web_dist_stale
from tools.ui_harness.authoring_model import authored_taskboard_case
from tools.ui_harness.supervisor import sanitized_environment

from agentqa.contracts.canonical import digest_content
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


async def seed_demo(runtime: PlatformRuntime, board: TaskboardServer, key: str, *, wiki: bool) -> dict[str, str]:
    user = await runtime.users.create(username="demo", password=secrets.token_urlsafe(24))
    workspace = await runtime.authorization.create_workspace(
        actor_id=user.id,
        slug=wikipedia.SITE if wiki else "taskboard",
        name="Wikipedia tiếng Việt" if wiki else "Taskboard",
    )
    scope = {"workspace_id": workspace.id, "principal_id": user.id}
    namespace = f"demo-{uuid4().hex[:10]}"
    await seed_environment_revision(
        runtime.engines,
        **scope,
        website="taskboard",
        name="Taskboard",
        content={
            "target_base_url": f"{board.base_url}/{namespace}",
            "network_profile": "local",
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
    paths = {}
    entries = [("requirement", requirement), ("case", case)]
    if wiki:
        await runtime.revisions.register_environment(
            **scope,
            actor="demo",
            website=wikipedia.SITE,
            name="Wikipedia tiếng Việt",
            content={
                "schema_version": "environment/1",
                "base_url": wikipedia.URL,
                "network_profile": "staging",
                "allow_write_actions": False,
            },
        )
        print(f"Đã thêm Wikipedia tiếng Việt · {wikipedia.URL}")
        entries.extend(
            [
                ("requirement", wikipedia.requirement()),
                ("case", wikipedia.faq_case(stale=False)),
                ("case", wikipedia.faq_case(stale=True)),
            ]
        )
        if key:
            entries.append(("case", wikipedia.ai_faq_case()))
    for kind, content in entries:
        entity = await runtime.revisions.create_entity(**scope, kind=kind, logical_key=content["logical_key"])
        receipt = await runtime.revisions.promote_content(
            **scope, actor="demo", kind=kind, entity_id=entity.id, content=content
        )
        if entity.logical_key == wikipedia.AI_RECOVERY:
            runtime.runs.require_live_decision(receipt.revision_id)
        if kind == "case":
            paths[entity.logical_key] = f"/w/{workspace.id}/cases/{entity.id}"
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
    return paths


REPLAY = "Replay (Kịch bản cố định)"
HEALING = "Replay + Self-Healing (Decision)"


async def select_demo(page: Page, url: str, *, wiki: bool, policy: str) -> None:
    await page.goto(url)
    await page.get_by_role("link", name="Lượt chạy").wait_for()
    if page.url != url:
        await page.goto(url)
    await page.get_by_role("button", name="Chọn environment").click()
    await page.get_by_role("menuitem").filter(has_text=wikipedia.SITE if wiki else "127.0.0.1").click()
    await page.get_by_role("button", name="Chọn policy thực thi").click()
    await page.get_by_role("menuitem", name=policy, exact=True).click()
    run = page.get_by_role("button", name="Chạy revision sẵn sàng")
    await expect(run).to_be_enabled()
    print(f"Sẵn sàng · {policy} · {url}")


async def run_selected(page: Page) -> str:
    run = page.get_by_role("button", name="Chạy revision sẵn sàng")
    async with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/runs")) as pending:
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
    await page.get_by_role("heading", name=f"Kết luận lượt chạy {run_id[:8]}").wait_for()
    return run_id


async def check_wikipedia(page: Page, base: str, paths: dict[str, str]) -> None:
    folder = ROOT / "artifacts" / "wikipedia-demo" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    print(f"Bằng chứng · {folder}")
    for label, case, policy in (
        ("01-control", wikipedia.CONTROL, REPLAY),
        ("02-stale", wikipedia.RECOVERY, REPLAY),
        ("03-healed", wikipedia.RECOVERY, HEALING),
    ):
        await select_demo(page, base + paths[case], wiki=True, policy=policy)
        run_id = await run_selected(page)
        workspace = paths[case].split("/")[2]
        api = f"{base}/api/v1/workspaces/{workspace}/runs/{run_id}"
        detail = await (await page.request.get(api + "/detail", fail_on_status_code=True)).json()
        records = (await (await page.request.get(api + "/healing", fail_on_status_code=True)).json())["items"]
        evidence = {
            "url": wikipedia.URL,
            "case": wikipedia.faq_case(stale=case == wikipedia.RECOVERY),
            "detail": detail,
            "healing": records,
        }
        (folder / f"{label}.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        print(label, detail["status"], detail["verdict"], detail["gate"], detail["reasons"])
        if policy == HEALING:
            await expect(page.get_by_test_id("healing-record").filter(has_text="open_faq")).to_contain_text(
                "Đã phục hồi"
            )
            await expect(page.get_by_test_id("healing-record")).to_contain_text("#faq-old")
        await page.screenshot(path=folder / f"{label}.png", full_page=True)
        snapshot = detail["snapshot"]
        if snapshot["content_digests"] != [digest_content(evidence["case"])] or snapshot["policy"] != (
            "replay_healing" if policy == HEALING else "replay"
        ):
            raise StartupError("Lượt chạy dùng sai phiên bản ca hoặc chế độ thực thi.")
        await expect(page.get_by_role("row").filter(has_text="faq_link_visible")).to_contain_text("passed")
        if case == wikipedia.RECOVERY and policy == REPLAY:
            if detail["verdict"] != "inconclusive" or records or len(detail["executions"][0]["assertions"]) != 1:
                raise StartupError("Ca sai định vị phải dừng khi chưa cho phép phục hồi.")
        else:
            await expect(page.get_by_role("row").filter(has_text="faq_heading")).to_contain_text("passed")
            if detail["verdict"] != "passed" or bool(records) != (policy == HEALING):
                raise StartupError("Kết quả Wikipedia không khớp với chế độ đã chọn.")
        if detail["gate"] != ("passed" if case == wikipedia.CONTROL else "refused"):
            raise StartupError("Cổng kiểm tra nghiêm ngặt trả về kết quả ngoài dự kiến.")
    print("OK · Đã kiểm tra ca đúng, ca sai và ca phục hồi trên Wikipedia.")


async def check_wikipedia_ai(page: Page, base: str, paths: dict[str, str], count: int) -> None:
    folder = ROOT / "artifacts" / "wikipedia-demo" / datetime.now().strftime("%Y%m%d-%H%M%S-%f-ai")
    folder.mkdir(parents=True)
    print(f"Bằng chứng · {folder}")
    path = paths[wikipedia.AI_RECOVERY]
    workspace = path.split("/")[2]
    results = []
    for index in range(1, count + 1):
        label = f"{index:02d}-ai"
        run_id = None
        summary = {"verified": False}
        try:
            await select_demo(page, base + path, wiki=True, policy=HEALING)
            if index == 1:
                await page.screenshot(path=folder / "00-ready.png", full_page=True)
            run_id = await run_selected(page)
            api = f"{base}/api/v1/workspaces/{workspace}/runs/{run_id}"
            detail = await (await page.request.get(api + "/detail", fail_on_status_code=True)).json()
            records = (await (await page.request.get(api + "/healing", fail_on_status_code=True)).json())["items"]
            evidence = {"url": wikipedia.URL, "case": wikipedia.ai_faq_case(), "detail": detail, "healing": records}
            (folder / f"{label}.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
            summary = wikipedia.summarize_ai_run(evidence)
            if summary["verified"]:
                report = page.get_by_test_id("healing-record")
                await expect(report).to_contain_text(summary["model"])
                await expect(report).to_contain_text("Đã phục hồi")
                await expect(report).to_contain_text("#help-questions-old")
                await expect(page.get_by_role("row").filter(has_text="faq_heading")).to_contain_text("passed")
            await page.screenshot(path=folder / f"{label}.png", full_page=True)
        except Exception as exc:
            summary.update(verified=False, run_id=run_id, error=type(exc).__name__)
            print(f"{label} · Lỗi thu thập bằng chứng: {type(exc).__name__}")
        results.append({"label": label, **summary})
        (folder / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(
            label,
            run_id,
            "Đạt" if summary["verified"] else "Chưa đủ bằng chứng",
            summary.get("confidence"),
            summary.get("margin"),
        )
    if not all(item["verified"] for item in results):
        raise StartupError("Có lượt chưa đủ bằng chứng. Xem summary.json trong thư mục vừa tạo.")


async def open_case(url: str, paths: dict[str, str], *, live: bool, check: bool, ai_runs: int = 0) -> None:
    async with async_playwright() as playwright:
        if not Path(playwright.chromium.executable_path).is_file():
            print("Đang cài Chromium lần đầu...")
            subprocess.run(
                [sys.executable, "-m", "playwright", "install", "chromium"], check=True, env=sanitized_environment()
            )
        browser = await playwright.chromium.launch(headless=check, channel="chromium", env=sanitized_environment())
        page = await browser.new_page(no_viewport=True)
        wiki = wikipedia.RECOVERY in paths
        if wiki and check:
            await page.set_viewport_size({"width": 1440, "height": 1500})
            if ai_runs:
                await check_wikipedia_ai(page, url, paths, ai_runs)
            else:
                await check_wikipedia(page, url, paths)
            await browser.close()
            return
        policy = HEALING if wiki else ("Decision\u2013LLM Cascade" if live else REPLAY)
        selected = wikipedia.AI_RECOVERY if wiki and live else wikipedia.RECOVERY if wiki else CASE
        await select_demo(page, url + paths[selected], wiki=wiki, policy=policy)
        if check:
            run_id = await run_selected(page)
            await expect(page.get_by_text("Cổng kiểm tra: passed")).to_be_visible()
            await expect(page.get_by_role("row").filter(has_text="item_exists_once")).to_contain_text("count=1")
            print(f"OK · {run_id[:8]} · item_exists_once count=1 · Cổng kiểm tra đạt")
            await browser.close()
        else:
            print("Giữ cửa sổ này mở. Đóng Chromium khi kết thúc để dọn phiên demo.")
            while browser.is_connected():
                await asyncio.sleep(0.5)


async def serve(runtime: PlatformRuntime, paths: dict[str, str], *, live: bool, check: bool, ai_runs: int = 0) -> None:
    config = uvicorn.Config(
        create_application(runtime), host="127.0.0.1", port=0 if paths else 8000, log_level="warning"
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
        if paths:
            factory = asyncio.ProactorEventLoop if sys.platform == "win32" else asyncio.new_event_loop
            await asyncio.to_thread(
                asyncio.run, open_case(url, paths, live=live, check=check, ai_runs=ai_runs), loop_factory=factory
            )
        else:
            print("Workspace local · Dừng bằng Ctrl+C.")
            webbrowser.open(url)
            await task
    finally:
        server.should_exit = True
        await task


async def resolve_wikipedia() -> str:
    for attempt in range(1, 4):
        endpoint = await asyncio.to_thread(wikipedia.public_endpoint)
        if endpoint:
            return endpoint
        if attempt < 3:
            print(f"Chưa lấy được địa chỉ công khai của vi.wikipedia.org (lần {attempt}/3). Đang thử lại...")
            await asyncio.sleep(attempt)
    raise StartupError(
        "Không lấy được địa chỉ công khai của vi.wikipedia.org sau 3 lần thử. "
        "Kiểm tra mạng rồi chạy lại start-demo.cmd. Nếu chỉ cần Taskboard, dùng start-demo.cmd --taskboard."
    )


async def start(args: argparse.Namespace) -> None:
    print("2/3 · Khởi tạo dữ liệu và worker...")
    wiki = not (args.app or args.offline or args.check or args.taskboard)
    if wiki:
        os.environ["AGENTQA_TEST_ORIGINS"] = await resolve_wikipedia()
    if args.check_wikipedia_ai and not go_key():
        raise StartupError("Cần khóa OpenCode Go trong .env để chạy ca Wikipedia bằng AI.")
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
                if not (args.offline or args.check or args.check_wikipedia):
                    key = go_key()
                    if not key:
                        print("Không tìm thấy khóa OpenCode Go. Chạy theo kịch bản, không gọi mô hình.")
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
                paths = await seed_demo(runtime, board, key, wiki=wiki) if board else {}
                if paths:
                    sites = "Taskboard và Wikipedia tiếng Việt" if wiki else "Taskboard"
                    print(f"Đã nạp {sites} · {len(paths)} ca kiểm thử.")
            except BaseException:
                await runtime.aclose()
                raise
            await serve(
                runtime,
                paths,
                live=bool(key),
                check=args.check or args.check_wikipedia or bool(args.check_wikipedia_ai),
                ai_runs=args.check_wikipedia_ai,
            )
    finally:
        if not args.app:
            await roles.drop_database(admin, database)
            print("Đã dọn database demo.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Mở AgentQA với Wikipedia tiếng Việt và Taskboard.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--app", action="store_true", help="Mở workspace local trên cổng 8000")
    modes.add_argument("--taskboard", action="store_true", help="Mở ca Taskboard với cấu hình mô hình hiện có")
    modes.add_argument("--offline", action="store_true", help="Dùng Replay, bỏ qua khóa")
    modes.add_argument("--check", action="store_true", help="Tự kiểm tra Replay bằng Chromium ẩn")
    modes.add_argument(
        "--check-wikipedia", action="store_true", help="Kiểm tra phục hồi trên Wikipedia, không nạp khóa"
    )
    modes.add_argument(
        "--check-wikipedia-ai",
        type=int,
        nargs="?",
        const=3,
        default=0,
        choices=range(1, 7),
        help="Chạy Wikipedia với mô hình thật, có thể tính phí (mặc định 3 lượt)",
    )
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
