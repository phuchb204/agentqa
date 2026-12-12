from __future__ import annotations

import asyncio
import base64
import io
from typing import Any

import pytest
from PIL import Image

from agentqa.platform.frames import FrameEndpoint, SupervisorFrameClient
from agentqa.platform.supervisor.commands import ActionOverlayEvent, OverlayStatus
from agentqa.platform.supervisor.runtime import (
    CdpScreencastController,
    RuntimeConfig,
    SupervisorRuntime,
    build_target_descriptor_from_dom,
)
from agentqa.platform.supervisor.server import SupervisorServer


def _make_white_jpeg(width: int = 120, height: int = 80) -> bytes:
    image = Image.new("RGB", (width, height), (255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


class FakeCdpSession:
    def __init__(self) -> None:
        self.handlers: dict[str, Any] = {}
        self.sent: list[tuple[str, dict[str, Any]]] = []
        self.detached = False

    def on(self, event_name: str, handler: Any) -> None:
        self.handlers[event_name] = handler

    async def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.sent.append((method, dict(params or {})))
        return {}

    async def detach(self) -> None:
        self.detached = True


class FakeContext:
    def __init__(self, cdp: FakeCdpSession) -> None:
        self._cdp = cdp
        self.pages: list[Any] = []

    async def new_cdp_session(self, page: Any) -> FakeCdpSession:
        return self._cdp


class FakePage:
    def __init__(self, cdp: FakeCdpSession, url: str = "http://localhost:3000/login", title: str = "Login") -> None:
        self.context = FakeContext(cdp)
        self.context.pages.append(self)
        self.url = url
        self._title = title
        self.viewport_size = {"width": 120, "height": 80}

    async def title(self) -> str:
        return self._title

    async def evaluate(self, script: str, arg: Any = None) -> Any:
        return [{"x": 10, "y": 10, "width": 40, "height": 20}]

    async def screenshot(self, **kwargs: Any) -> bytes:
        return _make_white_jpeg()


class FakeJournal:
    async def open_session(self, **kwargs: Any) -> dict[str, Any]:
        return {"session_key": kwargs["session_key"], "scene_version": 1}

    async def close_session(self, session_key: str, **kwargs: Any) -> dict[str, Any]:
        return {"session_key": session_key}

    async def session_view(self, session_key: str) -> dict[str, Any] | None:
        return {"session_key": session_key, "scene_version": 1}

    async def receipts(self, attempt_id: Any) -> list[Any]:
        return []


class FakeExecutor:
    async def dispatch(self, command: Any) -> Any:
        raise NotImplementedError


def test_cdp_screencast_acks_and_masks_sensitive_regions() -> None:
    async def scenario() -> None:
        cdp = FakeCdpSession()
        page = FakePage(cdp, url="http://127.0.0.1:4173/tasks", title="Taskboard")
        controller = CdpScreencastController(image_format="jpeg", quality=75, max_fps=12)

        started = await controller.ensure_started("run-1", page)
        assert started is True
        assert any(method == "Page.startScreencast" for method, _ in cdp.sent)

        raw_b64 = base64.b64encode(_make_white_jpeg()).decode("ascii")
        await controller._on_screencast_frame(
            "run-1",
            page,
            cdp,
            {
                "sessionId": 42,
                "data": raw_b64,
                "metadata": {"deviceWidth": 120, "deviceHeight": 80, "pageScaleFactor": 2.0},
            },
        )
        assert ("Page.screencastFrameAck", {"sessionId": 42}) in cdp.sent

        frame = await controller.capture_frame("run-1", page)
        assert frame is not None
        assert frame["seq"] == 1
        assert frame["format"] == "jpeg"
        assert frame["media_type"] == "image/jpeg"
        assert frame["url"] == "http://127.0.0.1:4173/tasks"
        assert frame["title"] == "Taskboard"
        assert frame["dpr"] == 2.0
        assert frame["active_tab_id"] == "tab-0"
        assert len(frame["tabs"]) == 1

        decoded = Image.open(io.BytesIO(base64.b64decode(frame["data_b64"]))).convert("RGB")
        masked_pixel = decoded.getpixel((20, 15))
        unmasked_pixel = decoded.getpixel((100, 60))
        assert max(masked_pixel) < 25
        assert min(unmasked_pixel) > 230

        await controller.stop("run-1")
        assert cdp.detached is True

    asyncio.run(scenario())


def test_runtime_pause_step_takeover_and_research_hard_lock() -> None:
    async def scenario() -> None:
        runtime = SupervisorRuntime(FakeJournal(), FakeExecutor(), RuntimeConfig(supervisor_id="sup-1"))

        paused = runtime.apply_browser_control("run-1", "pause", actor="user-1")
        assert paused["control_state"]["paused"] is True

        progressed: list[int] = []

        async def worker() -> None:
            await runtime.wait_if_paused("run-1")
            progressed.append(1)
            await runtime.wait_if_paused("run-1")
            progressed.append(2)

        task = asyncio.create_task(worker())
        await asyncio.sleep(0.02)
        assert progressed == []

        runtime.apply_browser_control("run-1", "step", actor="user-1")
        await asyncio.sleep(0.02)
        assert progressed == [1]

        runtime.apply_browser_control("run-1", "resume", actor="user-1")
        await asyncio.wait_for(task, timeout=1.0)
        assert progressed == [1, 2]

        taken = runtime.apply_browser_control("run-1", "take_control", actor="user-1")
        assert taken["control_state"]["takeover_active"] is True
        assert taken["control_state"]["tainted_by_human"] is True
        assert taken["intervention"]["phase"] == "started"

        assert runtime.record_human_input("run-1") == 1
        released = runtime.apply_browser_control("run-1", "release_control", actor="user-1")
        assert released["control_state"]["takeover_active"] is False
        assert released["control_state"]["tainted_by_human"] is True
        assert released["intervention"]["phase"] == "ended"
        assert released["intervention"]["action_count"] == 1

        runtime.set_read_only("run-research", "research_run")
        with pytest.raises(PermissionError, match="research_run"):
            runtime.apply_browser_control("run-research", "take_control", actor="user-1")
        with pytest.raises(PermissionError, match="research_run"):
            runtime.record_human_input("run-research")

    asyncio.run(scenario())


def test_element_picker_builds_valid_target_descriptor_and_redacts_password() -> None:
    descriptor, preview, box = build_target_descriptor_from_dom(
        {
            "tag": "button",
            "role": "button",
            "name": "Tạo việc",
            "test_id": "create-task-btn",
            "css_selector": '[data-testid="create-task-btn"]',
            "is_password": False,
            "box": {"x": 12, "y": 34, "w": 100, "h": 36},
        }
    )
    assert descriptor.role == "button"
    assert descriptor.name == "Tạo việc"
    assert any(loc.kind.value == "test_id" and loc.value == "create-task-btn" for loc in descriptor.locators)
    assert "Tạo việc" in preview
    assert box == {"x": 12.0, "y": 34.0, "w": 100.0, "h": 36.0}

    pw_descriptor, _, _ = build_target_descriptor_from_dom(
        {
            "tag": "input",
            "role": "textbox",
            "name": "super-secret-password",
            "test_id": "login-password",
            "css_selector": '[data-testid="login-password"]',
            "is_password": True,
            "box": {"x": 0, "y": 0, "w": 120, "h": 30},
        }
    )
    assert pw_descriptor.name == "[REDACTED]"
    assert "super-secret-password" not in pw_descriptor.model_dump_json()


def test_supervisor_server_and_frame_client_live_browser_roundtrip() -> None:
    async def scenario() -> None:
        runtime = SupervisorRuntime(FakeJournal(), FakeExecutor(), RuntimeConfig(supervisor_id="sup-rt"))
        recorded_inputs: list[dict[str, Any]] = []
        recorded_navs: list[dict[str, Any]] = []

        async def frame_provider(session_key: str) -> dict[str, Any] | None:
            return {
                "seq": 3,
                "format": "jpeg",
                "media_type": "image/jpeg",
                "data_b64": base64.b64encode(_make_white_jpeg()).decode("ascii"),
                "viewport": {"width": 1280, "height": 720},
                "dpr": 1.0,
                "url": "http://127.0.0.1:4173/",
                "title": "Demo",
                "tabs": [{"tab_id": "tab-0", "url": "http://127.0.0.1:4173/", "title": "Demo", "active": True}],
                "active_tab_id": "tab-0",
            }

        async def input_handler(session_key: str, command: Any) -> None:
            recorded_inputs.append(command.model_dump(mode="json"))

        async def navigate_handler(session_key: str, command: Any) -> dict[str, Any]:
            recorded_navs.append(command.model_dump(mode="json"))
            return {"url": command.url or "http://127.0.0.1:4173/"}

        async def picker_handler(session_key: str, x: float, y: float) -> dict[str, Any]:
            descriptor, preview, box = build_target_descriptor_from_dom(
                {
                    "tag": "button",
                    "role": "button",
                    "name": "Lưu",
                    "test_id": "save-btn",
                    "css_selector": '[data-testid="save-btn"]',
                    "is_password": False,
                    "box": {"x": x, "y": y, "w": 80, "h": 32},
                }
            )
            return {"descriptor": descriptor.model_dump(mode="json"), "preview_text": preview, "box": box}

        server = SupervisorServer(
            runtime,
            token="tok-live",
            frame_provider=frame_provider,
            input_handler=input_handler,
            navigate_handler=navigate_handler,
            picker_handler=picker_handler,
        )
        port = await server.start()
        try:
            runtime.publish_overlay(
                "run-live",
                ActionOverlayEvent(
                    step_seq=2,
                    action_kind="click",
                    label="click save-btn",
                    cursor={"x": 40.0, "y": 50.0},
                    target_box={"x": 10.0, "y": 30.0, "w": 60.0, "h": 40.0},
                    status=OverlayStatus.ACTING,
                ),
            )
            client = SupervisorFrameClient(FrameEndpoint(host="127.0.0.1", port=port, token="tok-live"))
            frame = await client.latest_frame("run-live")
            assert frame is not None
            assert frame["format"] == "jpeg"
            assert frame["url"] == "http://127.0.0.1:4173/"
            assert frame["overlay"]["status"] == "acting"

            ctrl = await client.send_control("run-live", "take_control", actor="qa-user")
            assert ctrl["control_state"]["takeover_active"] is True

            await client.send_input("run-live", {"kind": "mouse_down", "x": 100.0, "y": 200.0, "button": "left"})
            assert len(recorded_inputs) == 1
            assert recorded_inputs[0]["kind"] == "mouse_down"

            nav = await client.send_navigate("run-live", {"op": "goto", "url": "http://127.0.0.1:4173/next"})
            assert nav["url"] == "http://127.0.0.1:4173/next"
            assert len(recorded_navs) == 1

            picked = await client.pick_element("run-live", 150.0, 220.0)
            assert picked is not None
            assert picked["descriptor"]["role"] == "button"
            assert picked["descriptor"]["name"] == "Lưu"
        finally:
            await server.stop()

    asyncio.run(scenario())
