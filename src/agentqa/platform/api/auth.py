from __future__ import annotations

import secrets
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Request, Response

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.values import StrictModel
from agentqa.platform.api.deps import (
    SESSION_COOKIE,
    authenticate,
    enforce_browser_guard,
    enforce_origin,
    get_runtime,
    session_cookie_value,
    to_api_error,
)
from agentqa.platform.api.error_models import ApiError
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.security.origin import is_loopback_host
from agentqa.platform.security.taint import SecurityError

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

SESSION_MAX_AGE_SECONDS = 12 * 60 * 60


class AuthModeResponse(StrictModel):
    local_auto_login: bool


class LoginRequest(StrictModel):
    username: str
    password: str


class BootstrapRequest(StrictModel):
    nonce: str


class TokenCreateRequest(StrictModel):
    name: str
    scopes: list[str] = []
    permission_flags: list[str] = []
    expires_at: datetime | None = None


class SessionResponse(StrictModel):
    user_id: UUID
    username: str
    csrf_token: str | None = None
    expires_at: datetime
    local_mode: bool = False


class PrincipalResponse(StrictModel):
    user_id: UUID
    username: str
    session_id: UUID | None = None
    token_id: UUID | None = None
    local_mode: bool = False


class TokenIssuedResponse(StrictModel):
    token_id: UUID
    token: str


class CsrfResponse(StrictModel):
    csrf_token: str


def _is_local_mode(runtime) -> bool:
    return bool(runtime.profile.kind == "local" and runtime.profile.auto_login)


def _set_session_cookie(response: Response, request: Request, raw_token: str) -> None:
    runtime = get_runtime(request)
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="strict",
        secure=runtime.profile.origin_policy().secure_cookies,
        path="/",
    )


@router.post("/login", response_model=SessionResponse)
async def login(request: Request, payload: LoginRequest, response: Response) -> SessionResponse:
    enforce_origin(request)
    runtime = get_runtime(request)
    try:
        result = await runtime.sessions.login(username=payload.username, password=payload.password)
    except IdentityError as error:
        raise to_api_error(error) from error
    _set_session_cookie(response, request, result.raw_token)
    return SessionResponse(
        user_id=result.user_id,
        username=result.username,
        csrf_token=result.csrf_token,
        expires_at=result.expires_at,
        local_mode=_is_local_mode(runtime),
    )


@router.post("/local-bootstrap", response_model=SessionResponse)
async def local_bootstrap(request: Request, payload: BootstrapRequest, response: Response) -> SessionResponse:
    enforce_origin(request)
    runtime = get_runtime(request)
    owner = await runtime.users.first_user()
    if owner is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "Chưa có owner local")
    try:
        result = await runtime.bootstrap.exchange(
            nonce=payload.nonce,
            origin=request.headers.get("origin"),
            request_host=request.headers.get("host"),
            client_host=request.client.host if request.client else None,
            owner_user_id=owner.id,
            owner_username=owner.username,
        )
    except (IdentityError, SecurityError) as error:
        raise to_api_error(error) from error
    _set_session_cookie(response, request, result.raw_token)
    return SessionResponse(
        user_id=result.user_id,
        username=result.username,
        csrf_token=result.csrf_token,
        expires_at=result.expires_at,
        local_mode=_is_local_mode(runtime),
    )


@router.get("/mode", response_model=AuthModeResponse)
async def auth_mode(request: Request) -> AuthModeResponse:
    runtime = get_runtime(request)
    client_host = request.client.host if request.client else None
    return AuthModeResponse(local_auto_login=_is_local_mode(runtime) and is_loopback_host(client_host))


@router.post("/local-session", response_model=SessionResponse)
async def local_session(request: Request, response: Response) -> SessionResponse:
    enforce_origin(request)
    runtime = get_runtime(request)
    client_host = request.client.host if request.client else None
    if runtime.profile.kind != "local" or not runtime.profile.auto_login or not is_loopback_host(client_host):
        raise ApiError(403, ErrorCode.PERMISSION_DENIED, "Đăng nhập tự động cục bộ không được bật")
    owner = await runtime.users.first_user()
    if owner is None:
        owner = await runtime.users.create(username="workspace", password=secrets.token_urlsafe(24))
        await runtime.authorization.create_workspace(actor_id=owner.id, slug="main", name="Workspace chính")
    else:
        existing_workspaces = await runtime.authorization.list_workspaces(user_id=owner.id)
        if not existing_workspaces:
            await runtime.authorization.create_workspace(actor_id=owner.id, slug="main", name="Workspace chính")
        else:
            for item in existing_workspaces:
                if item.name == "AgentQA Demo" or (item.slug == "demo" and "demo" in item.name.lower()):
                    await runtime.authorization.rename_workspace(
                        workspace_id=item.id, user_id=owner.id, name="Workspace chính"
                    )
    result = await runtime.sessions.create_for_user(user_id=owner.id, username=owner.username)
    _set_session_cookie(response, request, result.raw_token)
    return SessionResponse(
        user_id=result.user_id,
        username=result.username,
        csrf_token=result.csrf_token,
        expires_at=result.expires_at,
        local_mode=True,
    )


@router.post("/csrf", response_model=CsrfResponse)
async def refresh_csrf(request: Request) -> CsrfResponse:
    await authenticate(request)
    enforce_origin(request)
    raw_token = session_cookie_value(request)
    if raw_token is None:
        raise ApiError(400, ErrorCode.INPUT_INVALID, "Cần session cookie để lấy CSRF token")
    runtime = get_runtime(request)
    csrf_token = await runtime.sessions.refresh_csrf(raw_token)
    return CsrfResponse(csrf_token=csrf_token)


@router.get("/session", response_model=PrincipalResponse)
async def current_session(request: Request) -> PrincipalResponse:
    principal = await authenticate(request)
    runtime = get_runtime(request)
    return PrincipalResponse(
        user_id=principal.user_id,
        username=principal.username,
        session_id=principal.session_id,
        token_id=principal.token_id,
        local_mode=_is_local_mode(runtime),
    )


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response) -> None:
    principal = await authenticate(request)
    enforce_browser_guard(request, principal)
    raw_token = session_cookie_value(request)
    if raw_token is None:
        raise ApiError(400, ErrorCode.INPUT_INVALID, "Logout cần session cookie")
    runtime = get_runtime(request)
    await runtime.sessions.logout(raw_token)
    response.delete_cookie(SESSION_COOKIE, path="/")


@router.post("/tokens", response_model=TokenIssuedResponse)
async def create_token(request: Request, payload: TokenCreateRequest) -> TokenIssuedResponse:
    principal = await authenticate(request)
    enforce_browser_guard(request, principal)
    runtime = get_runtime(request)
    issued = await runtime.tokens.create(
        user_id=principal.user_id,
        name=payload.name,
        scopes=tuple(payload.scopes),
        permission_flags=tuple(payload.permission_flags),
        expires_at=payload.expires_at,
    )
    return TokenIssuedResponse(token_id=issued.record.id, token=issued.raw_token)
