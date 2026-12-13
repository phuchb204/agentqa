from __future__ import annotations

import asyncio
import json
import socket
import threading
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agentqa.contracts.errors import ErrorCode
from agentqa.platform.api import streams
from agentqa.platform.api.deps import SESSION_COOKIE
from agentqa.platform.frames import FrameEndpoint, SupervisorFrameClient
from agentqa.platform.identity.models import IdentityError, Permission
from agentqa.platform.storage.roles import ROLE_API


class FakeSupervisorSocket:
    def __init__(self, token: str, frames: dict[str, dict[str, Any]]) -> None:
        self._token = token
        self._frames = frames
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(2)
        self.port = self._server.getsockname()[1]
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        try:
            connection, _ = self._server.accept()
        except OSError:
            return
        with connection, connection.makefile("rwb") as stream:
            hello = json.loads(stream.readline().decode("utf-8"))
            if hello.get("token") != self._token:
                stream.write((json.dumps({"ok": False}) + "\n").encode("utf-8"))
                stream.flush()
                return
            stream.write((json.dumps({"ok": True, "result": {"supervisor_id": "fake"}}) + "\n").encode("utf-8"))
            stream.flush()
            request = json.loads(stream.readline().decode("utf-8"))
            frame = self._frames.get(request.get("session_key"))
            stream.write((json.dumps({"ok": True, "result": {"frame": frame}}) + "\n").encode("utf-8"))
            stream.flush()

    def close(self) -> None:
        self._server.close()


class FakeLiveBrowserPort:
    def __init__(self) -> None:
        self.controls: list[tuple[str, str]] = []
        self.inputs: list[dict[str, Any]] = []
        self.navigates: list[dict[str, Any]] = []
        self.takeover_active = False

    async def latest_frame(self, session_key: str) -> dict[str, Any] | None:
        return {
            "seq": 5,
            "format": "jpeg",
            "media_type": "image/jpeg",
            "data_b64": "/9j/4AAQ",
            "png_b64": "",
            "viewport": {"width": 1280, "height": 720},
            "dpr": 1.0,
            "url": "http://127.0.0.1:4173/app",
            "title": "App",
            "tabs": [{"tab_id": "tab-0", "url": "http://127.0.0.1:4173/app", "title": "App", "active": True}],
            "active_tab_id": "tab-0",
            "overlay": {
                "overlay_seq": 1,
                "step_seq": 1,
                "action_kind": "click",
                "label": "click submit",
                "cursor": {"x": 200.0, "y": 140.0},
                "target_box": {"x": 160.0, "y": 120.0, "w": 80.0, "h": 40.0},
                "status": "acting",
            },
        }

    async def send_control(
        self,
        session_key: str,
        control_op: str,
        *,
        actor: str,
        read_only_reason: str | None = None,
    ) -> dict[str, Any]:
        if read_only_reason is not None:
            raise PermissionError(read_only_reason)
        self.controls.append((session_key, control_op))
        if control_op == "take_control":
            self.takeover_active = True
            return {
                "control_state": {
                    "paused": True,
                    "takeover_active": True,
                    "takeover_by": actor,
                    "read_only_reason": None,
                    "tainted_by_human": True,
                },
                "intervention": {
                    "phase": "started",
                    "actor": actor,
                    "started_at": "2026-12-12T00:00:00+00:00",
                    "ended_at": None,
                    "action_count": 0,
                    "tainted_by_human": True,
                },
            }
        self.takeover_active = False
        return {
            "control_state": {
                "paused": control_op == "pause",
                "takeover_active": False,
                "takeover_by": None,
                "read_only_reason": None,
                "tainted_by_human": True,
            },
            "intervention": None,
        }

    async def send_input(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        self.inputs.append(command)
        return {"action_count": len(self.inputs)}

    async def send_navigate(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        self.navigates.append(command)
        return {"url": command.get("url") or "http://127.0.0.1:4173/app"}

    async def pick_element(self, session_key: str, x: float, y: float) -> dict[str, Any] | None:
        return {
            "descriptor": {
                "intent": "button: Lưu",
                "role": "button",
                "name": "Lưu",
                "attributes": {"tag": "button", "data-testid": "save"},
                "locators": [{"kind": "test_id", "value": "save"}],
            },
            "preview_text": "button · Lưu",
            "box": {"x": x, "y": y, "w": 64.0, "h": 32.0},
        }


def _build_ws_app(
    monkeypatch,
    *,
    can_run: bool = True,
    is_research: bool = False,
    browser_frames: Any = None,
) -> tuple[FastAPI, list[dict[str, Any]]]:
    interventions: list[dict[str, Any]] = []
    user_id = uuid4()

    class _OriginPolicy:
        def check(self, origin: str | None, request_host: str | None = None) -> None:
            return None

    class _Profile:
        def origin_policy(self) -> _OriginPolicy:
            return _OriginPolicy()

    class _Sessions:
        async def authenticate(self, cookie: str) -> Any:
            return SimpleNamespace(user_id=user_id)

    class _Authorization:
        async def require(self, *, workspace_id: Any, user_id: Any, permission: Permission) -> None:
            if permission == Permission.RUN_CONTROL and not can_run:
                raise IdentityError(ErrorCode.PERMISSION_DENIED, "read only")

    class _ReadModel:
        def __init__(self, engine: Any) -> None:
            pass

        async def run_state(self, *, workspace_id: Any, principal_id: Any, run_id: Any) -> dict[str, Any]:
            return {
                "run_id": run_id,
                "status": "running",
                "verdict": None,
                "gate": None,
                "reasons": [],
                "tainted_by_human": False,
                "last_run_seq": 1,
                "executions": [],
                "controls": [],
            }

        async def is_research_run(self, *, workspace_id: Any, principal_id: Any, run_id: Any) -> bool:
            return is_research

    async def _fake_record_intervention(runtime: Any, **kwargs: Any) -> None:
        interventions.append(kwargs)

    monkeypatch.setattr(streams, "RunReadModel", _ReadModel)
    monkeypatch.setattr(streams, "_record_human_intervention", _fake_record_intervention)

    app = FastAPI()
    app.include_router(streams.router)
    app.state.runtime = SimpleNamespace(
        profile=_Profile(),
        sessions=_Sessions(),
        authorization=_Authorization(),
        engines={ROLE_API: object()},
        browser_frames=browser_frames,
    )
    return app, interventions


def test_frame_client_parses_frame_and_returns_none_for_unknown_session() -> None:
    server = FakeSupervisorSocket(
        token="secret-token",
        frames={
            "run-1": {
                "seq": 7,
                "viewport": {"width": 1280, "height": 720},
                "dpr": 1.0,
                "png_b64": "iVBORw0KGgo=",
            }
        },
    )
    try:
        client = SupervisorFrameClient(FrameEndpoint(host="127.0.0.1", port=server.port, token="secret-token"))
        frame = asyncio.run(client.latest_frame("run-1"))
        assert frame is not None
        assert frame["seq"] == 7
        assert frame["media_type"] == "image/png"
        assert frame["png_b64"].startswith("iVBOR")

        missing = asyncio.run(client.latest_frame("run-unknown"))
        assert missing is None
    finally:
        server.close()


def test_frame_client_returns_none_when_supervisor_unreachable() -> None:
    client = SupervisorFrameClient(FrameEndpoint(host="127.0.0.1", port=1, token="x"), timeout=1.0)
    assert asyncio.run(client.latest_frame("run-1")) is None


def test_browser_stream_ws_screencast_overlay_takeover_and_picker(monkeypatch) -> None:
    port = FakeLiveBrowserPort()
    app, interventions = _build_ws_app(monkeypatch, can_run=True, is_research=False, browser_frames=port)
    client = TestClient(app)
    ws_id = uuid4()
    run_id = uuid4()
    with client.websocket_connect(
        f"/api/v1/workspaces/{ws_id}/runs/{run_id}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        initial = ws.receive_json()
        assert initial["type"] == "control_state"
        assert initial["read_only_reason"] is None

        frame = ws.receive_json()
        assert frame["type"] == "frame"
        assert frame["format"] == "jpeg"
        assert frame["url"] == "http://127.0.0.1:4173/app"

        overlay = ws.receive_json()
        assert overlay["type"] == "action_overlay"
        assert overlay["status"] == "acting"

        ws.send_json({"type": "control", "op": "take_control"})
        updated = ws.receive_json()
        assert updated["type"] == "control_state"
        assert updated["takeover_active"] is True
        assert updated["tainted_by_human"] is True
        assert len(interventions) == 1

        ws.send_json({"type": "input", "kind": "mouse_down", "x": 100, "y": 200, "button": "left"})
        ws.send_json({"type": "navigate", "op": "goto", "url": "http://127.0.0.1:4173/tasks"})
        ws.send_json({"type": "picker", "enabled": True, "x": 300, "y": 120})
        picked = ws.receive_json()
        assert picked["type"] == "picked_element"
        assert picked["descriptor"]["role"] == "button"
        assert len(port.inputs) == 1
        assert len(port.navigates) == 1


def test_browser_stream_ws_rejects_control_on_research_run_and_read_only_role(monkeypatch) -> None:
    port = FakeLiveBrowserPort()
    app_research, interventions_r = _build_ws_app(monkeypatch, can_run=True, is_research=True, browser_frames=port)
    client_r = TestClient(app_research)
    ws_id = uuid4()
    run_id = uuid4()
    with client_r.websocket_connect(
        f"/api/v1/workspaces/{ws_id}/runs/{run_id}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        initial = ws.receive_json()
        assert initial["type"] == "control_state"
        assert initial["read_only_reason"] == "research_run"
        ws.send_json({"type": "control", "op": "take_control"})
        rejected = None
        for _ in range(5):
            msg = ws.receive_json()
            if msg["type"] == "control_rejected":
                rejected = msg
                break
        assert rejected == {"type": "control_rejected", "reason": "research_run"}
        assert interventions_r == []

    app_ro, _ = _build_ws_app(monkeypatch, can_run=False, is_research=False, browser_frames=port)
    client_ro = TestClient(app_ro)
    with client_ro.websocket_connect(
        f"/api/v1/workspaces/{ws_id}/runs/{run_id}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        initial = ws.receive_json()
        assert initial["type"] == "control_state"
        assert initial["read_only_reason"] == "insufficient_role"
        ws.send_json({"type": "control", "op": "take_control"})
        rejected = None
        for _ in range(5):
            msg = ws.receive_json()
            if msg["type"] == "control_rejected":
                rejected = msg
                break
        assert rejected == {"type": "control_rejected", "reason": "insufficient_role"}


def test_browser_stream_ws_fails_closed_when_provenance_write_fails(monkeypatch) -> None:
    port = FakeLiveBrowserPort()
    app, _ = _build_ws_app(monkeypatch, can_run=True, is_research=False, browser_frames=port)

    async def _failing_record(runtime: Any, **kwargs: Any) -> None:
        raise RuntimeError("db unavailable")

    monkeypatch.setattr(streams, "_record_human_intervention", _failing_record)
    client = TestClient(app)
    ws_id = uuid4()
    run_id = uuid4()
    with client.websocket_connect(
        f"/api/v1/workspaces/{ws_id}/runs/{run_id}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        ws.receive_json()
        ws.send_json({"type": "control", "op": "take_control"})
        rejected = None
        for _ in range(6):
            msg = ws.receive_json()
            if msg["type"] == "control_rejected":
                rejected = msg
                break
        assert rejected == {"type": "control_rejected", "reason": "provenance_record_failed"}
        assert port.takeover_active is False


def test_workspace_browser_url_normalization_and_stream(monkeypatch) -> None:
    import pytest

    from agentqa.platform.browser_engine import normalize_browser_url

    assert normalize_browser_url("example.com", allow_local=True) == "https://example.com"
    assert normalize_browser_url("127.0.0.1:5173/w/1", allow_local=True) == "http://127.0.0.1:5173/w/1"
    assert normalize_browser_url("playwright docs", allow_local=True) == "https://duckduckgo.com/?q=playwright+docs"
    assert normalize_browser_url("about:blank", allow_local=False) == "about:blank"
    with pytest.raises(ValueError):
        normalize_browser_url("file:///etc/passwd", allow_local=True)
    with pytest.raises(ValueError):
        normalize_browser_url("javascript:alert(1)", allow_local=True)
    with pytest.raises(ValueError):
        normalize_browser_url("http://127.0.0.1:5173", allow_local=False)

    class _FakeBrowserEngine:
        def __init__(self) -> None:
            self.navs: list[tuple[str, str | None]] = []

        async def capture_frame(self, workspace_key: str, *, force: bool = False, quality: int = 72) -> dict | None:
            if not force:
                return None
            return {
                "type": "frame",
                "seq": 1,
                "format": "jpeg",
                "media_type": "image/jpeg",
                "data_b64": "/9j/4AAQ",
                "viewport": {"width": 1280, "height": 800},
                "dpr": 1.0,
                "url": "about:blank",
                "title": "Tab mới",
                "tabs": [{"tab_id": "tab-0", "url": "about:blank", "title": "Tab mới", "active": True}],
                "active_tab_id": "tab-0",
            }

        async def navigate(
            self, workspace_key: str, op: str, *, url: str | None = None, tab_id: str | None = None
        ) -> dict:
            self.navs.append((op, url))
            return {
                "type": "frame",
                "seq": 2,
                "format": "jpeg",
                "media_type": "image/jpeg",
                "data_b64": "/9j/4AAQ",
                "viewport": {"width": 1280, "height": 800},
                "dpr": 1.0,
                "url": url or "https://example.com",
                "title": "Example",
                "tabs": [{"tab_id": "tab-0", "url": url or "https://example.com", "title": "Example", "active": True}],
                "active_tab_id": "tab-0",
            }

        def latest_overlay(self, workspace_key: str) -> dict | None:
            return {
                "overlay_seq": 1,
                "step_seq": 1,
                "action_kind": "click",
                "label": "click Đăng nhập",
                "cursor": {"x": 140.0, "y": 66.0},
                "target_box": {"x": 100.0, "y": 50.0, "w": 80.0, "h": 32.0},
                "status": "acting",
            }

        async def inspect_element(self, workspace_key: str, x: float, y: float) -> dict:
            return {
                "descriptor": {"intent": "button: Lưu", "role": "button", "name": "Lưu", "locators": []},
                "preview_text": "button · Lưu",
                "selector_label": "button.primary",
                "role": "button",
                "name": "Lưu",
                "focusable": True,
                "box": {"x": x, "y": y, "w": 80.0, "h": 32.0},
            }

    fake_engine = _FakeBrowserEngine()
    app, _ = _build_ws_app(monkeypatch, can_run=True, is_research=False, browser_frames=None)
    app.state.runtime.browser_engine = fake_engine
    client = TestClient(app)
    ws_id = uuid4()
    with client.websocket_connect(
        f"/api/v1/workspaces/{ws_id}/browser/stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        initial = ws.receive_json()
        assert initial["type"] == "frame"
        overlay_msg = ws.receive_json()
        assert overlay_msg["type"] == "action_overlay"
        assert overlay_msg["status"] == "acting"
        assert overlay_msg["cursor"] == {"x": 140.0, "y": 66.0}
        ws.send_json({"type": "navigate", "op": "goto", "url": "https://example.com"})
        nav_frame = ws.receive_json()
        assert nav_frame["url"] == "https://example.com"
        ws.send_json({"type": "inspect_hover", "x": 100, "y": 50})
        hl = ws.receive_json()
        assert hl["type"] == "inspect_highlight"
        assert hl["element"]["selector_label"] == "button.primary"
        ws.send_json({"type": "inspect_pick", "x": 100, "y": 50})
        picked = ws.receive_json()
        assert picked["type"] == "picked_element"
        assert picked["descriptor"]["role"] == "button"


@pytest.mark.parametrize("status", ["succeeded", "failed", "cancelled", "error", "inconclusive"])
def test_terminal_browser_stream_rejects_all_interactions(monkeypatch, status):
    class WaitingFrames(FakeLiveBrowserPort):
        async def latest_frame(self, session_key):
            await asyncio.Event().wait()

    port = WaitingFrames()
    app, interventions = _build_ws_app(monkeypatch, browser_frames=port)
    base_model = streams.RunReadModel

    class TerminalReadModel(base_model):
        async def run_state(self, **kwargs):
            state = await super().run_state(**kwargs)
            return {**state, "status": status}

    monkeypatch.setattr(streams, "RunReadModel", TerminalReadModel)
    with TestClient(app).websocket_connect(
        f"/api/v1/workspaces/{uuid4()}/runs/{uuid4()}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        assert ws.receive_json()["read_only_reason"] == "run_terminal"
        commands = [{"type": "control", "op": op} for op in ("take_control", "pause", "resume", "step")]
        commands += [{"type": "input"}, {"type": "navigate"}, {"type": "picker"}]
        for command in commands:
            ws.send_json(command)
            assert ws.receive_json() == {"type": "control_rejected", "reason": "run_terminal"}
    assert port.controls == []
    assert port.inputs == []
    assert port.navigates == []
    assert interventions == []


def test_browser_stream_rechecks_terminal_status_before_control(monkeypatch):
    class WaitingFrames(FakeLiveBrowserPort):
        async def latest_frame(self, session_key):
            await asyncio.Event().wait()

    port = WaitingFrames()
    app, interventions = _build_ws_app(monkeypatch, browser_frames=port)
    base_model = streams.RunReadModel
    current_status = {"value": "running"}

    class ChangingReadModel(base_model):
        async def run_state(self, **kwargs):
            state = await super().run_state(**kwargs)
            return {**state, "status": current_status["value"]}

    monkeypatch.setattr(streams, "RunReadModel", ChangingReadModel)
    with TestClient(app).websocket_connect(
        f"/api/v1/workspaces/{uuid4()}/runs/{uuid4()}/browser-stream",
        cookies={SESSION_COOKIE: "session-token"},
    ) as ws:
        assert ws.receive_json()["read_only_reason"] is None
        current_status["value"] = "succeeded"
        ws.send_json({"type": "control", "op": "take_control"})
        assert ws.receive_json() == {"type": "control_rejected", "reason": "run_terminal"}
    assert port.controls == []
    assert interventions == []
