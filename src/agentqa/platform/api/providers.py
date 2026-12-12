from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request

from agentqa.contracts.providers import (
    AuthScheme,
    ConnectionStatus,
    DecisionMode,
    ProviderCapabilitiesReceipt,
    ProviderConnectionSpec,
    ProviderDefinition,
    ProviderRole,
    WireProtocol,
    WorkspaceModelBinding,
)
from agentqa.contracts.values import StrictModel
from agentqa.platform.api.deps import authenticate, enforce_browser_guard, get_runtime, to_api_error
from agentqa.platform.identity.models import IdentityError, Permission

router = APIRouter(prefix="/api/v1", tags=["providers"])


class ProviderCatalogResponse(StrictModel):
    items: list[ProviderDefinition]


class ProviderConnectionListResponse(StrictModel):
    items: list[ProviderConnectionSpec]


class ProviderConnectionCreateRequest(StrictModel):
    provider_id: str
    label: str
    api_key: str = ""
    driver: WireProtocol | None = None
    roles: list[ProviderRole] | None = None
    base_url: str | None = None
    auth_scheme: AuthScheme | None = None
    auth_header_name: str | None = None
    custom_headers_meta: list[str] = []
    enabled_models: list[str] = []
    default_model: str | None = None
    decision_mode: DecisionMode | None = None


class ProviderConnectionUpdateRequest(StrictModel):
    label: str | None = None
    base_url: str | None = None
    enabled_models: list[str] | None = None
    default_model: str | None = None
    status: ConnectionStatus | None = None
    custom_headers_meta: list[str] | None = None


class ProviderConnectionRotateRequest(StrictModel):
    api_key: str


class ProviderConnectionRevokeRequest(StrictModel):
    reason: str = "revoked_by_user"


class ProviderProbeResponse(StrictModel):
    connection: ProviderConnectionSpec
    receipt: ProviderCapabilitiesReceipt


class WorkspaceModelBindingUpdateRequest(StrictModel):
    llm_connection_id: UUID | None = None
    llm_model_id: str | None = None
    decision_connection_id: UUID | None = None
    decision_model_id: str | None = None


async def _require_permission(
    request: Request,
    workspace_id: UUID,
    *,
    permission: Permission,
    mutating: bool,
):
    principal = await authenticate(request)
    runtime = get_runtime(request)
    try:
        await runtime.authorization.require(
            workspace_id=workspace_id,
            user_id=principal.user_id,
            permission=permission,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    if mutating:
        enforce_browser_guard(request, principal)
    return principal, runtime


@router.get("/workspaces/{workspace_id}/providers/catalog", response_model=ProviderCatalogResponse)
async def list_provider_catalog(
    request: Request,
    workspace_id: UUID,
    role: ProviderRole | None = None,
) -> ProviderCatalogResponse:
    _, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.WORKSPACE_READ,
        mutating=False,
    )
    return ProviderCatalogResponse(items=runtime.providers.list_catalog(role=role))


@router.get("/workspaces/{workspace_id}/providers/connections", response_model=ProviderConnectionListResponse)
async def list_provider_connections(
    request: Request,
    workspace_id: UUID,
) -> ProviderConnectionListResponse:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.WORKSPACE_READ,
        mutating=False,
    )
    items = await runtime.providers.list_connections(
        workspace_id=workspace_id,
        principal_id=principal.user_id,
    )
    return ProviderConnectionListResponse(items=items)


@router.post(
    "/workspaces/{workspace_id}/providers/connections",
    response_model=ProviderConnectionSpec,
    status_code=201,
)
async def create_provider_connection(
    request: Request,
    workspace_id: UUID,
    body: ProviderConnectionCreateRequest,
) -> ProviderConnectionSpec:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        return await runtime.providers.create_connection(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=str(principal.user_id),
            provider_id=body.provider_id,
            label=body.label,
            api_key=body.api_key,
            driver=body.driver,
            roles=body.roles,
            base_url=body.base_url,
            auth_scheme=body.auth_scheme,
            auth_header_name=body.auth_header_name,
            custom_headers_meta=body.custom_headers_meta,
            enabled_models=body.enabled_models,
            default_model=body.default_model,
            decision_mode=body.decision_mode,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.patch(
    "/workspaces/{workspace_id}/providers/connections/{connection_id}",
    response_model=ProviderConnectionSpec,
)
async def update_provider_connection(
    request: Request,
    workspace_id: UUID,
    connection_id: UUID,
    body: ProviderConnectionUpdateRequest,
) -> ProviderConnectionSpec:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        return await runtime.providers.update_connection(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            connection_id=connection_id,
            label=body.label,
            base_url=body.base_url,
            enabled_models=body.enabled_models,
            default_model=body.default_model,
            status=body.status,
            custom_headers_meta=body.custom_headers_meta,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post(
    "/workspaces/{workspace_id}/providers/connections/{connection_id}/probe",
    response_model=ProviderProbeResponse,
)
async def probe_provider_connection(
    request: Request,
    workspace_id: UUID,
    connection_id: UUID,
) -> ProviderProbeResponse:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        connection, receipt = await runtime.providers.probe_connection(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            connection_id=connection_id,
        )
        return ProviderProbeResponse(connection=connection, receipt=receipt)
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post(
    "/workspaces/{workspace_id}/providers/connections/{connection_id}/rotate",
    response_model=ProviderConnectionSpec,
)
async def rotate_provider_connection_key(
    request: Request,
    workspace_id: UUID,
    connection_id: UUID,
    body: ProviderConnectionRotateRequest,
) -> ProviderConnectionSpec:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        return await runtime.providers.rotate_connection_key(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            connection_id=connection_id,
            api_key=body.api_key,
            actor=str(principal.user_id),
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post(
    "/workspaces/{workspace_id}/providers/connections/{connection_id}/revoke",
    response_model=ProviderConnectionSpec,
)
async def revoke_provider_connection(
    request: Request,
    workspace_id: UUID,
    connection_id: UUID,
    body: ProviderConnectionRevokeRequest,
) -> ProviderConnectionSpec:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        return await runtime.providers.revoke_connection(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            connection_id=connection_id,
            reason=body.reason,
            actor=str(principal.user_id),
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.get("/workspaces/{workspace_id}/providers/bindings", response_model=WorkspaceModelBinding)
async def get_workspace_model_bindings(
    request: Request,
    workspace_id: UUID,
) -> WorkspaceModelBinding:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.WORKSPACE_READ,
        mutating=False,
    )
    return await runtime.providers.get_bindings(
        workspace_id=workspace_id,
        principal_id=principal.user_id,
    )


class ProviderOAuthStartRequest(StrictModel):
    provider_id: str
    method_id: str
    label: str | None = None


class ProviderOAuthFlowResponse(StrictModel):
    flow_id: str
    provider_id: str
    method_id: str
    mode: str
    status: str
    authorize_url: str
    instructions: str
    user_code: str | None = None
    error: str | None = None
    connection: ProviderConnectionSpec | None = None


@router.put("/workspaces/{workspace_id}/providers/bindings", response_model=WorkspaceModelBinding)
async def update_workspace_model_bindings(
    request: Request,
    workspace_id: UUID,
    body: WorkspaceModelBindingUpdateRequest,
) -> WorkspaceModelBinding:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        return await runtime.providers.set_bindings(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            llm_connection_id=body.llm_connection_id,
            llm_model_id=body.llm_model_id,
            decision_connection_id=body.decision_connection_id,
            decision_model_id=body.decision_model_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


def _oauth_response(flow) -> ProviderOAuthFlowResponse:
    return ProviderOAuthFlowResponse(
        flow_id=flow.flow_id,
        provider_id=flow.provider_id,
        method_id=flow.method_id,
        mode=flow.mode,
        status=flow.status,
        authorize_url=flow.authorize_url,
        instructions=flow.instructions,
        user_code=flow.user_code,
        error=flow.error,
        connection=flow.connection,
    )


@router.post("/workspaces/{workspace_id}/providers/oauth/start", response_model=ProviderOAuthFlowResponse)
async def start_provider_oauth(
    request: Request,
    workspace_id: UUID,
    body: ProviderOAuthStartRequest,
) -> ProviderOAuthFlowResponse:
    principal, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        flow = await runtime.provider_oauth.start_flow(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=str(principal.user_id),
            provider_id=body.provider_id,
            method_id=body.method_id,
            label=body.label,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return _oauth_response(flow)


@router.get("/workspaces/{workspace_id}/providers/oauth/{flow_id}", response_model=ProviderOAuthFlowResponse)
async def get_provider_oauth_status(
    request: Request,
    workspace_id: UUID,
    flow_id: str,
) -> ProviderOAuthFlowResponse:
    _, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=False,
    )
    try:
        flow = runtime.provider_oauth.get_flow(workspace_id=workspace_id, flow_id=flow_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return _oauth_response(flow)


@router.post("/workspaces/{workspace_id}/providers/oauth/{flow_id}/cancel", response_model=ProviderOAuthFlowResponse)
async def cancel_provider_oauth(
    request: Request,
    workspace_id: UUID,
    flow_id: str,
) -> ProviderOAuthFlowResponse:
    _, runtime = await _require_permission(
        request,
        workspace_id,
        permission=Permission.SETTINGS_MANAGE,
        mutating=True,
    )
    try:
        flow = runtime.provider_oauth.cancel_flow(workspace_id=workspace_id, flow_id=flow_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return _oauth_response(flow)
