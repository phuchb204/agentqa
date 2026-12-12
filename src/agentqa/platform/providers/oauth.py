from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import secrets
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse
from uuid import UUID, uuid4

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.providers import AuthScheme, ProviderConnectionSpec, ProviderRole, WireProtocol
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.service import ProviderService

OPENAI_ISSUER = "https://auth.openai.com"
OPENAI_TOKEN_URL = f"{OPENAI_ISSUER}/api/accounts/oauth/token"
OPENAI_DEVICE_CODE_URL = f"{OPENAI_ISSUER}/api/accounts/deviceauth/usercode"
OPENAI_DEVICE_TOKEN_URL = f"{OPENAI_ISSUER}/api/accounts/deviceauth/token"
OPENAI_CODEX_CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"
OPENAI_CHATGPT_CLIENT_ID = "dynamic_agent_client"
OPENAI_CODEX_BASE_URL = "https://chatgpt.com/backend-api/codex"
OPENAI_API_BASE_URL = "https://api.openai.com/v1"


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


@dataclass
class OAuthFlowState:
    flow_id: str
    workspace_id: UUID
    principal_id: UUID
    provider_id: str
    method_id: str
    mode: str
    authorize_url: str
    instructions: str
    user_code: str | None = None
    status: str = "pending"
    error: str | None = None
    connection: ProviderConnectionSpec | None = None
    state_token: str = ""
    verifier: str = ""
    redirect_uri: str = ""
    server: HTTPServer | None = None
    task: asyncio.Task[None] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class ProviderOAuthManager:
    def __init__(self, provider_service: ProviderService) -> None:
        self._providers = provider_service
        self._flows: dict[str, OAuthFlowState] = {}

    def get_flow(self, *, workspace_id: UUID, flow_id: str) -> OAuthFlowState:
        flow = self._flows.get(flow_id)
        if flow is None or flow.workspace_id != workspace_id:
            raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy phiên OAuth")
        return flow

    async def start_flow(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        provider_id: str,
        method_id: str,
        label: str | None = None,
    ) -> OAuthFlowState:
        if provider_id != "openai" or method_id not in {
            "chatgpt-token-sharing",
            "chatgpt-browser",
            "chatgpt-headless",
        }:
            raise IdentityError(
                ErrorCode.INPUT_INVALID,
                f"Phương thức OAuth '{method_id}' chưa được hỗ trợ cho '{provider_id}'",
            )
        if method_id == "chatgpt-headless":
            return await self._start_openai_device_flow(
                workspace_id=workspace_id,
                principal_id=principal_id,
                actor=actor,
                label=label or "OpenAI (Codex Device)",
            )
        return await self._start_openai_browser_flow(
            workspace_id=workspace_id,
            principal_id=principal_id,
            actor=actor,
            method_id=method_id,
            label=label or ("OpenAI (ChatGPT)" if method_id == "chatgpt-token-sharing" else "OpenAI (Codex)"),
        )

    async def _start_openai_browser_flow(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        method_id: str,
        label: str,
    ) -> OAuthFlowState:
        flow_id = uuid4().hex
        verifier, challenge = _pkce_pair()
        state_token = secrets.token_urlsafe(24)
        loop = asyncio.get_running_loop()
        code_future: asyncio.Future[tuple[str, str | None]] = loop.create_future()

        class _CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path != "/auth/callback":
                    self.send_response(404)
                    self.end_headers()
                    self.wfile.write(b"Not found")
                    return
                params = parse_qs(parsed.query)
                err = (params.get("error_description") or params.get("error") or [None])[0]
                code = (params.get("code") or [None])[0]
                cb_state = (params.get("state") or [None])[0]
                issued_client = (params.get("client_id") or [None])[0]
                if err:
                    if not code_future.done():
                        loop.call_soon_threadsafe(code_future.set_exception, RuntimeError(err))
                    self.send_response(400)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(f"<html><body><h3>Xác thực thất bại: {err}</h3></body></html>".encode())
                    return
                if not code or cb_state != state_token:
                    msg = "Invalid OAuth state" if code else "Missing authorization code"
                    if not code_future.done():
                        loop.call_soon_threadsafe(code_future.set_exception, RuntimeError(msg))
                    self.send_response(400)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(f"<html><body><h3>{msg}</h3></body></html>".encode())
                    return
                if not code_future.done():
                    loop.call_soon_threadsafe(code_future.set_result, (code, issued_client))
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    "<html><body style='font-family:sans-serif;background:#111;color:#eee;padding:32px'>"
                    "<h3>Đã kết nối OpenAI thành công</h3><p>Bạn có thể đóng tab này và quay lại AgentQA.</p>"
                    "</body></html>".encode()
                )

            def log_message(self, format: str, *args: Any) -> None:
                return

        ports = (0,) if method_id == "chatgpt-token-sharing" else (1455, 1457, 0)
        server: HTTPServer | None = None
        for port in ports:
            try:
                server = HTTPServer(("127.0.0.1", port), _CallbackHandler)
                break
            except OSError:
                continue
        if server is None:
            raise IdentityError(
                ErrorCode.CAPABILITY_UNAVAILABLE, "Không thể mở cổng loopback cục bộ để nhận callback OAuth"
            )

        bound_port = server.server_address[1]
        host_label = "127.0.0.1" if method_id == "chatgpt-token-sharing" else "localhost"
        redirect_uri = f"http://{host_label}:{bound_port}/auth/callback"
        if method_id == "chatgpt-token-sharing":
            params = {
                "response_type": "code",
                "client_id": OPENAI_CHATGPT_CLIENT_ID,
                "redirect_uri": redirect_uri,
                "scope": "openid profile email offline_access chatgpt.tokens.use.direct",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": state_token,
                "resource": OPENAI_API_BASE_URL,
                "agent_name": "AgentQA",
            }
        else:
            params = {
                "response_type": "code",
                "client_id": OPENAI_CODEX_CLIENT_ID,
                "redirect_uri": redirect_uri,
                "scope": "openid profile email offline_access",
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": state_token,
                "id_token_add_organizations": "true",
                "codex_cli_simplified_flow": "true",
                "originator": "opencode",
            }
        authorize_url = f"{OPENAI_ISSUER}/oauth/authorize?{urlencode(params)}"

        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        flow = OAuthFlowState(
            flow_id=flow_id,
            workspace_id=workspace_id,
            principal_id=principal_id,
            provider_id="openai",
            method_id=method_id,
            mode="browser",
            authorize_url=authorize_url,
            instructions="Hoàn tất đăng nhập trên trình duyệt vừa mở; AgentQA sẽ tự động nhận kết nối.",
            state_token=state_token,
            verifier=verifier,
            redirect_uri=redirect_uri,
            server=server,
        )
        self._flows[flow_id] = flow

        async def _finish() -> None:
            try:
                auth_code, issued_client_id = await asyncio.wait_for(code_future, timeout=300.0)
                client_id = issued_client_id or (
                    OPENAI_CHATGPT_CLIENT_ID if method_id == "chatgpt-token-sharing" else OPENAI_CODEX_CLIENT_ID
                )
                async with httpx.AsyncClient(timeout=20.0) as client:
                    resp = await client.post(
                        OPENAI_TOKEN_URL,
                        data={
                            "grant_type": "authorization_code",
                            "code": auth_code,
                            "redirect_uri": redirect_uri,
                            "client_id": client_id,
                            "code_verifier": verifier,
                        },
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                    )
                if resp.status_code >= 300:
                    raise RuntimeError(f"Đổi OAuth token thất bại (HTTP {resp.status_code})")
                token_data = resp.json()
                access_token = str(token_data.get("access_token") or "").strip()
                if not access_token:
                    raise RuntimeError("Không nhận được access_token từ OpenAI OAuth")
                base_url = OPENAI_API_BASE_URL if method_id == "chatgpt-token-sharing" else OPENAI_CODEX_BASE_URL
                conn = await self._providers.create_connection(
                    workspace_id=workspace_id,
                    principal_id=principal_id,
                    actor=actor,
                    provider_id="openai",
                    label=label,
                    api_key=access_token,
                    driver=WireProtocol.OPENAI_CHAT,
                    roles=[ProviderRole.LLM],
                    base_url=base_url,
                    auth_scheme=AuthScheme.BEARER,
                    default_model="gpt-4.1-mini",
                    enabled_models=["gpt-4.1-mini", "gpt-4.1", "o4-mini"],
                )
                flow.connection = conn
                flow.status = "completed"
            except Exception as exc:
                if flow.status == "pending":
                    flow.status = "failed"
                    flow.error = str(exc)
            finally:
                self._shutdown_server(flow)

        flow.task = asyncio.create_task(_finish())
        return flow

    async def _start_openai_device_flow(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        label: str,
    ) -> OAuthFlowState:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                OPENAI_DEVICE_CODE_URL,
                json={"client_id": OPENAI_CODEX_CLIENT_ID},
                headers={"Content-Type": "application/json"},
            )
        if resp.status_code >= 300:
            raise IdentityError(
                ErrorCode.PROVIDER_AUTH,
                f"Không thể khởi tạo Codex device code (HTTP {resp.status_code})",
            )
        data = resp.json()
        device_auth_id = str(data.get("device_auth_id") or "")
        user_code = str(data.get("user_code") or "")
        interval = max(3, int(data.get("interval") or 5))
        if not device_auth_id or not user_code:
            raise IdentityError(ErrorCode.PROVIDER_SCHEMA, "Phản hồi device code từ OpenAI không hợp lệ")

        flow_id = uuid4().hex
        authorize_url = f"{OPENAI_ISSUER}/codex/device"
        flow = OAuthFlowState(
            flow_id=flow_id,
            workspace_id=workspace_id,
            principal_id=principal_id,
            provider_id="openai",
            method_id="chatgpt-headless",
            mode="device",
            authorize_url=authorize_url,
            user_code=user_code,
            instructions=f"Mở {authorize_url} và nhập mã thiết bị {user_code} để hoàn tất kết nối.",
        )
        self._flows[flow_id] = flow

        async def _poll_device() -> None:
            try:
                async with httpx.AsyncClient(timeout=20.0) as client:
                    for _ in range(60):
                        await asyncio.sleep(interval)
                        if flow.status != "pending":
                            return
                        poll = await client.post(
                            OPENAI_DEVICE_TOKEN_URL,
                            json={"device_auth_id": device_auth_id, "user_code": user_code},
                            headers={"Content-Type": "application/json"},
                        )
                        if poll.status_code in (403, 404):
                            continue
                        if poll.status_code >= 300:
                            raise RuntimeError(f"Device auth thất bại (HTTP {poll.status_code})")
                        body = poll.json()
                        auth_code = str(body.get("authorization_code") or "")
                        code_verifier = str(body.get("code_verifier") or "")
                        if not auth_code:
                            continue
                        token_resp = await client.post(
                            OPENAI_TOKEN_URL,
                            data={
                                "grant_type": "authorization_code",
                                "code": auth_code,
                                "redirect_uri": f"{OPENAI_ISSUER}/deviceauth/callback",
                                "client_id": OPENAI_CODEX_CLIENT_ID,
                                "code_verifier": code_verifier,
                            },
                            headers={"Content-Type": "application/x-www-form-urlencoded"},
                        )
                        if token_resp.status_code >= 300:
                            raise RuntimeError(f"Đổi device token thất bại (HTTP {token_resp.status_code})")
                        access_token = str(token_resp.json().get("access_token") or "").strip()
                        if not access_token:
                            raise RuntimeError("Thiếu access_token từ device auth")
                        conn = await self._providers.create_connection(
                            workspace_id=workspace_id,
                            principal_id=principal_id,
                            actor=actor,
                            provider_id="openai",
                            label=label,
                            api_key=access_token,
                            driver=WireProtocol.OPENAI_CHAT,
                            roles=[ProviderRole.LLM],
                            base_url=OPENAI_CODEX_BASE_URL,
                            auth_scheme=AuthScheme.BEARER,
                            default_model="gpt-4.1-mini",
                            enabled_models=["gpt-4.1-mini", "gpt-4.1", "o4-mini"],
                        )
                        flow.connection = conn
                        flow.status = "completed"
                        return
                flow.status = "failed"
                flow.error = "Hết thời gian chờ xác nhận mã thiết bị"
            except Exception as exc:
                if flow.status == "pending":
                    flow.status = "failed"
                    flow.error = str(exc)

        flow.task = asyncio.create_task(_poll_device())
        return flow

    def cancel_flow(self, *, workspace_id: UUID, flow_id: str) -> OAuthFlowState:
        flow = self.get_flow(workspace_id=workspace_id, flow_id=flow_id)
        flow.status = "cancelled"
        if flow.task is not None and not flow.task.done():
            flow.task.cancel()
        self._shutdown_server(flow)
        return flow

    def _shutdown_server(self, flow: OAuthFlowState) -> None:
        if flow.server is not None:
            server = flow.server
            flow.server = None
            with contextlib.suppress(Exception):
                server.shutdown()
            with contextlib.suppress(Exception):
                server.server_close()

    async def aclose(self) -> None:
        for flow in list(self._flows.values()):
            if flow.task is not None and not flow.task.done():
                flow.task.cancel()
            self._shutdown_server(flow)
        self._flows.clear()
