from __future__ import annotations

import argparse
import hashlib
import secrets
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import uvicorn

ROOT = Path(__file__).resolve().parents[1]


def add_fixture_paths() -> None:
    for name in ("taskboard", "shopflow", "canvasdesk"):
        path = str(ROOT / "benchmarks" / "apps" / name)
        if path not in sys.path:
            sys.path.insert(0, path)


@dataclass
class FixtureRuntime:
    name: str
    base_url: str
    login_url: str
    username: str
    password: str
    control_token: str
    server: uvicorn.Server
    thread: threading.Thread


def prepare_taskboard(namespace: str) -> tuple[Any, str]:
    from taskboard import TaskboardStore, create_taskboard_app

    from agentqa.platform.fixtures.taskboard import synthetic_accounts

    control_token = secrets.token_urlsafe(16)
    store = TaskboardStore()
    store.prepare(namespace, accounts=synthetic_accounts(namespace), items=[], duplicate_policy="allow")
    return create_taskboard_app(control_token, store=store), control_token


def prepare_shopflow(namespace: str) -> tuple[Any, str]:
    from shopflow import ShopflowStore, create_shopflow_app

    from agentqa.platform.fixtures.definitions import SHOPFLOW_CATALOG
    from agentqa.platform.fixtures.shopflow import synthetic_accounts

    control_token = secrets.token_urlsafe(16)
    store = ShopflowStore()
    store.prepare(namespace, accounts=synthetic_accounts(namespace), catalog=SHOPFLOW_CATALOG)
    return create_shopflow_app(control_token, store=store), control_token


def prepare_canvasdesk(namespace: str) -> tuple[Any, str]:
    from canvasdesk import CanvasdeskStore, create_canvasdesk_app, default_cells

    from agentqa.platform.fixtures.canvasdesk import synthetic_accounts

    control_token = secrets.token_urlsafe(16)
    store = CanvasdeskStore()
    store.prepare(namespace, accounts=synthetic_accounts(namespace), cells=default_cells())
    return create_canvasdesk_app(control_token, store=store), control_token


PREPARERS: dict[str, Callable[[str], tuple[Any, str]]] = {
    "taskboard": prepare_taskboard,
    "shopflow": prepare_shopflow,
    "canvasdesk": prepare_canvasdesk,
}

DEFAULT_PORTS = {"taskboard": 8101, "shopflow": 8102, "canvasdesk": 8103}
LOGIN_PATHS = {name: "/{namespace}/login" for name in PREPARERS}


def configure_output_encoding() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def start_fixture(name: str, host: str, port: int, namespace: str, log_level: str) -> FixtureRuntime:
    app, control_token = PREPARERS[name](namespace)
    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level=log_level,
        access_log=False,
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name=f"{name}-server", daemon=True)
    thread.start()
    deadline = time.monotonic() + 15
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError(f"{name} không khởi động được trên cổng {port}")
        if time.monotonic() >= deadline:
            server.should_exit = True
            thread.join(timeout=5)
            raise TimeoutError(f"{name} không sẵn sàng sau 15 giây")
        time.sleep(0.05)
    base_url = f"http://{host if host not in {'0.0.0.0', '::'} else '127.0.0.1'}:{port}"
    password_prefix = {"taskboard": "tb-", "shopflow": "sf-", "canvasdesk": "cd-"}[name]
    password = f"{password_prefix}{hashlib.sha256(f'{name}-synthetic:{namespace}:alice'.encode()).hexdigest()[:20]}"
    return FixtureRuntime(
        name=name,
        base_url=base_url,
        login_url=base_url + LOGIN_PATHS[name].format(namespace=namespace),
        username="alice",
        password=password,
        control_token=control_token,
        server=server,
        thread=thread,
    )


def stop_fixture(runtime: FixtureRuntime) -> None:
    runtime.server.should_exit = True
    runtime.thread.join(timeout=10)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Khởi chạy các ứng dụng fixture của AgentQA")
    parser.add_argument("--app", choices=["all", *PREPARERS], default="all")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--namespace", default="demo")
    parser.add_argument("--port", type=int, help="Cổng khi chạy một ứng dụng")
    parser.add_argument("--taskboard-port", type=int, default=DEFAULT_PORTS["taskboard"])
    parser.add_argument("--shopflow-port", type=int, default=DEFAULT_PORTS["shopflow"])
    parser.add_argument("--canvasdesk-port", type=int, default=DEFAULT_PORTS["canvasdesk"])
    parser.add_argument("--log-level", choices=["critical", "error", "warning", "info", "debug"], default="warning")
    return parser.parse_args()


def main() -> int:
    configure_output_encoding()
    add_fixture_paths()
    args = parse_args()
    names = list(PREPARERS) if args.app == "all" else [args.app]
    ports = {
        "taskboard": args.taskboard_port,
        "shopflow": args.shopflow_port,
        "canvasdesk": args.canvasdesk_port,
    }
    if args.app != "all" and args.port is not None:
        ports[args.app] = args.port
    if len({ports[name] for name in names}) != len(names):
        raise SystemExit("Các ứng dụng phải dùng các cổng khác nhau")

    runtimes: list[FixtureRuntime] = []
    try:
        for name in names:
            runtimes.append(start_fixture(name, args.host, ports[name], args.namespace, args.log_level))
        print(f"Namespace: {args.namespace}")
        print("Tài khoản: alice")
        for runtime in runtimes:
            print(f"{runtime.name}: {runtime.login_url}")
            print(f"  Mật khẩu: {runtime.password}")
            print(f"  Control token: {runtime.control_token}")
        print("Nhấn Ctrl+C để dừng các server.", flush=True)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng các server...")
    finally:
        for runtime in reversed(runtimes):
            stop_fixture(runtime)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
