from __future__ import annotations

import asyncio
import base64
import json
import os
import socket
from dataclasses import dataclass
from typing import Any, Protocol


class BrowserFramePort(Protocol):
    async def latest_frame(self, session_key: str) -> dict[str, Any] | None: ...


class LiveBrowserPort(BrowserFramePort, Protocol):
    async def latest_overlay(self, session_key: str) -> dict[str, Any] | None: ...

    async def send_control(
        self,
        session_key: str,
        control_op: str,
        *,
        actor: str,
        read_only_reason: str | None = None,
    ) -> dict[str, Any]: ...

    async def send_input(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]: ...

    async def send_navigate(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]: ...

    async def pick_element(self, session_key: str, x: float, y: float) -> dict[str, Any] | None: ...


@dataclass(frozen=True)
class FrameEndpoint:
    host: str
    port: int
    token: str

    @classmethod
    def from_environment(cls) -> FrameEndpoint | None:
        host = os.environ.get("AGENTQA_SUPERVISOR_HOST", "")
        port_text = os.environ.get("AGENTQA_SUPERVISOR_PORT", "")
        token = os.environ.get("AGENTQA_SUPERVISOR_TOKEN", "")
        if not host or not port_text or not token:
            return None
        try:
            port = int(port_text)
        except ValueError:
            return None
        return cls(host=host, port=port, token=token)


class SupervisorFrameClient:
    def __init__(self, endpoint: FrameEndpoint, *, timeout: float = 10.0) -> None:
        self._endpoint = endpoint
        self._timeout = timeout

    async def latest_frame(self, session_key: str) -> dict[str, Any] | None:
        return await asyncio.to_thread(self._latest_frame_blocking, session_key)

    async def latest_overlay(self, session_key: str) -> dict[str, Any] | None:
        response = await asyncio.to_thread(self._call_blocking, {"op": "browser_overlay", "session_key": session_key})
        if response is None or response.get("ok") is not True:
            return None
        return response.get("result", {}).get("overlay")

    async def send_control(
        self,
        session_key: str,
        control_op: str,
        *,
        actor: str,
        read_only_reason: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "op": "browser_control",
            "session_key": session_key,
            "control_op": control_op,
            "actor": actor,
        }
        if read_only_reason is not None:
            payload["read_only_reason"] = read_only_reason
        response = await asyncio.to_thread(self._call_blocking, payload)
        if response is None:
            raise OSError("supervisor không phản hồi")
        if response.get("ok") is not True:
            error = response.get("error") or {}
            raise PermissionError(str(error.get("message") or error.get("code") or "control_rejected"))
        return dict(response.get("result") or {})

    async def send_input(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        response = await asyncio.to_thread(
            self._call_blocking,
            {"op": "browser_input", "session_key": session_key, "command": command},
        )
        if response is None:
            raise OSError("supervisor không phản hồi")
        if response.get("ok") is not True:
            error = response.get("error") or {}
            raise PermissionError(str(error.get("message") or error.get("code") or "input_rejected"))
        return dict(response.get("result") or {})

    async def send_navigate(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        response = await asyncio.to_thread(
            self._call_blocking,
            {"op": "browser_navigate", "session_key": session_key, "command": command},
        )
        if response is None:
            raise OSError("supervisor không phản hồi")
        if response.get("ok") is not True:
            error = response.get("error") or {}
            raise PermissionError(str(error.get("message") or error.get("code") or "navigate_rejected"))
        return dict(response.get("result") or {})

    async def pick_element(self, session_key: str, x: float, y: float) -> dict[str, Any] | None:
        response = await asyncio.to_thread(
            self._call_blocking,
            {"op": "browser_pick_element", "session_key": session_key, "x": x, "y": y},
        )
        if response is None or response.get("ok") is not True:
            return None
        return response.get("result", {}).get("picked")

    def _latest_frame_blocking(self, session_key: str) -> dict[str, Any] | None:
        response = self._call_blocking({"op": "latest_frame", "session_key": session_key})
        if response is None or response.get("ok") is not True:
            return None
        result = response.get("result") or {}
        frame = result.get("frame")
        if not frame:
            return None
        fmt = str(frame.get("format") or "png")
        media_type = str(frame.get("media_type") or f"image/{fmt}")
        data_b64 = str(frame.get("data_b64") or frame.get("png_b64") or "")
        png_b64 = str(frame.get("png_b64") or (data_b64 if fmt == "png" else ""))
        normalized: dict[str, Any] = {
            "seq": int(frame.get("seq", 0)),
            "format": fmt,
            "media_type": media_type,
            "data_b64": data_b64,
            "png_b64": png_b64,
            "viewport": frame.get("viewport") or {},
            "dpr": float(frame.get("dpr", 1.0)),
            "url": str(frame.get("url") or ""),
            "title": str(frame.get("title") or ""),
            "tabs": list(frame.get("tabs") or []),
            "active_tab_id": str(frame.get("active_tab_id") or "tab-0"),
        }
        if result.get("overlay") is not None:
            normalized["overlay"] = result["overlay"]
        if result.get("control_state") is not None:
            normalized["control_state"] = result["control_state"]
        return normalized

    def _call_blocking(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        try:
            with socket.create_connection((self._endpoint.host, self._endpoint.port), timeout=self._timeout) as sock:
                sock.settimeout(self._timeout)
                stream = sock.makefile("rwb")
                hello = self._exchange(stream, {"token": self._endpoint.token})
                if hello.get("ok") is not True:
                    return None
                return self._exchange(stream, payload)
        except OSError:
            return None

    def _exchange(self, stream, payload: dict[str, Any]) -> dict[str, Any]:
        stream.write((json.dumps(payload) + "\n").encode("utf-8"))
        stream.flush()
        line = stream.readline()
        if not line:
            raise OSError("supervisor đóng kết nối")
        return json.loads(line.decode("utf-8"))


class DynamicSupervisorFrameClient:
    def __init__(self, default_endpoint: FrameEndpoint | None = None, *, timeout: float = 10.0) -> None:
        self._default_endpoint = default_endpoint
        self._active_endpoint: FrameEndpoint | None = None
        self._endpoints_by_session: dict[str, FrameEndpoint] = {}
        self._timeout = timeout

    def register(self, endpoint: FrameEndpoint, *, session_key: str | None = None) -> None:
        self._active_endpoint = endpoint
        if session_key:
            self._endpoints_by_session[session_key] = endpoint

    def unregister(self, endpoint: FrameEndpoint, *, session_key: str | None = None) -> None:
        if session_key and self._endpoints_by_session.get(session_key) == endpoint:
            self._endpoints_by_session.pop(session_key, None)
        if self._active_endpoint == endpoint:
            self._active_endpoint = None

    def _client_for(self, session_key: str) -> SupervisorFrameClient | None:
        endpoint = self._endpoints_by_session.get(session_key) or self._active_endpoint or self._default_endpoint
        if endpoint is None:
            return None
        return SupervisorFrameClient(endpoint, timeout=self._timeout)

    async def latest_frame(self, session_key: str) -> dict[str, Any] | None:
        client = self._client_for(session_key)
        if client is None:
            return None
        return await client.latest_frame(session_key)

    async def latest_overlay(self, session_key: str) -> dict[str, Any] | None:
        client = self._client_for(session_key)
        if client is None:
            return None
        return await client.latest_overlay(session_key)

    async def send_control(
        self,
        session_key: str,
        control_op: str,
        *,
        actor: str,
        read_only_reason: str | None = None,
    ) -> dict[str, Any]:
        client = self._client_for(session_key)
        if client is None:
            raise OSError("chưa có supervisor đang hoạt động")
        return await client.send_control(
            session_key,
            control_op,
            actor=actor,
            read_only_reason=read_only_reason,
        )

    async def send_input(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        client = self._client_for(session_key)
        if client is None:
            raise OSError("chưa có supervisor đang hoạt động")
        return await client.send_input(session_key, command)

    async def send_navigate(self, session_key: str, command: dict[str, Any]) -> dict[str, Any]:
        client = self._client_for(session_key)
        if client is None:
            raise OSError("chưa có supervisor đang hoạt động")
        return await client.send_navigate(session_key, command)

    async def pick_element(self, session_key: str, x: float, y: float) -> dict[str, Any] | None:
        client = self._client_for(session_key)
        if client is None:
            return None
        return await client.pick_element(session_key, x, y)


def encode_frame(png_bytes: bytes) -> str:
    return base64.b64encode(png_bytes).decode("ascii")
