from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Request

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    AgentProfileSpec,
    CommandArgSpec,
    McpServerSpec,
    McpTransport,
    PermissionEffect,
    SkillSource,
    SkillSpec,
    SlashCommandSpec,
    WorkspaceAgentSettings,
)
from agentqa.contracts.errors import AgentQAValidationError, ErrorCode
from agentqa.contracts.values import StrictModel
from agentqa.platform.api.deps import authenticate, enforce_browser_guard, get_runtime, to_api_error
from agentqa.platform.api.error_models import ApiError
from agentqa.platform.chat.commands import list_all_commands
from agentqa.platform.chat.profiles import merge_workspace_profiles
from agentqa.platform.chat.skills import export_skill_markdown, merge_workspace_skills, parse_skill_markdown
from agentqa.platform.identity.models import IdentityError, Permission

router = APIRouter(prefix="/api/v1", tags=["agent_runtime"])


class AgentSettingsUpdateRequest(StrictModel):
    instructions_markdown: str | None = None
    default_profile_id: UUID | None = None
    default_profile_slug: str | None = None
    permission_rules: dict[str, PermissionEffect] | None = None
    compaction_threshold_pct: int | None = None


class SkillListResponse(StrictModel):
    items: list[SkillSpec]


class SkillCreateRequest(StrictModel):
    slug: str
    name: str
    description: str
    allowed_tools: list[str] = []
    body_markdown: str
    enabled: bool = True


class SkillImportRequest(StrictModel):
    skill_markdown: str
    enabled: bool = True


class SkillUpdateRequest(StrictModel):
    name: str | None = None
    description: str | None = None
    allowed_tools: list[str] | None = None
    body_markdown: str | None = None
    enabled: bool | None = None


class SkillExportResponse(StrictModel):
    slug: str
    skill_markdown: str


class ProfileListResponse(StrictModel):
    items: list[AgentProfileSpec]


class ProfileCreateRequest(StrictModel):
    slug: str
    name: str
    description: str = ""
    base_mode: AgentBaseMode = AgentBaseMode.BUILD
    system_prompt: str = ""
    allowed_tools: list[str] = []
    default_skills: list[str] = []
    permission_overrides: dict[str, PermissionEffect] = {}
    preferred_llm_connection_id: UUID | None = None
    preferred_llm_model_id: str | None = None


class ProfileUpdateRequest(StrictModel):
    name: str | None = None
    description: str | None = None
    base_mode: AgentBaseMode | None = None
    system_prompt: str | None = None
    allowed_tools: list[str] | None = None
    default_skills: list[str] | None = None
    permission_overrides: dict[str, PermissionEffect] | None = None
    preferred_llm_connection_id: UUID | None = None
    preferred_llm_model_id: str | None = None


class McpServerListResponse(StrictModel):
    items: list[McpServerSpec]


class McpServerCreateRequest(StrictModel):
    name: str
    transport: McpTransport = McpTransport.STREAMABLE_HTTP
    url: str
    auth_token: str | None = None
    custom_headers_meta: list[str] = []
    enabled: bool = True


class McpServerUpdateRequest(StrictModel):
    enabled: bool | None = None
    url: str | None = None


class CommandListResponse(StrictModel):
    items: list[SlashCommandSpec]


class CommandCreateRequest(StrictModel):
    slug: str
    description: str
    template_markdown: str
    arg_schema: list[CommandArgSpec] = []
    default_profile_slug: str | None = None
    enabled: bool = True


class DeletedResponse(StrictModel):
    deleted: bool = True


async def _require(request: Request, workspace_id: UUID, *, permission: Permission, mutating: bool):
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


@router.get("/workspaces/{workspace_id}/agent/settings", response_model=WorkspaceAgentSettings)
async def get_agent_settings(request: Request, workspace_id: UUID) -> WorkspaceAgentSettings:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        return await runtime.agent_repo.get_settings(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error


@router.put("/workspaces/{workspace_id}/agent/settings", response_model=WorkspaceAgentSettings)
async def update_agent_settings(
    request: Request,
    workspace_id: UUID,
    body: AgentSettingsUpdateRequest,
) -> WorkspaceAgentSettings:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.upsert_settings(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            instructions_markdown=body.instructions_markdown,
            default_profile_id=body.default_profile_id,
            default_profile_slug=body.default_profile_slug,
            permission_rules=body.permission_rules,
            compaction_threshold_pct=body.compaction_threshold_pct,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.get("/workspaces/{workspace_id}/agent/skills", response_model=SkillListResponse)
async def list_agent_skills(request: Request, workspace_id: UUID) -> SkillListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        custom = await runtime.agent_repo.list_skills(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return SkillListResponse(items=merge_workspace_skills(custom))


@router.post("/workspaces/{workspace_id}/agent/skills", response_model=SkillSpec, status_code=201)
async def create_agent_skill(request: Request, workspace_id: UUID, body: SkillCreateRequest) -> SkillSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.create_skill(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            slug=body.slug,
            name=body.name,
            description=body.description,
            allowed_tools=body.allowed_tools,
            body_markdown=body.body_markdown,
            enabled=body.enabled,
            source=SkillSource.CUSTOM,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post("/workspaces/{workspace_id}/agent/skills/import", response_model=SkillSpec, status_code=201)
async def import_agent_skill(request: Request, workspace_id: UUID, body: SkillImportRequest) -> SkillSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        slug, name, description, allowed_tools, body_markdown = parse_skill_markdown(body.skill_markdown)
        return await runtime.agent_repo.create_skill(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            slug=slug,
            name=name,
            description=description,
            allowed_tools=allowed_tools,
            body_markdown=body_markdown,
            enabled=body.enabled,
            source=SkillSource.CUSTOM,
        )
    except AgentQAValidationError as error:
        raise ApiError(status_code=400, code=ErrorCode.INPUT_INVALID, message=str(error)) from error
    except IdentityError as error:
        raise to_api_error(error) from error


@router.get("/workspaces/{workspace_id}/agent/skills/{skill_id}/export", response_model=SkillExportResponse)
async def export_agent_skill(request: Request, workspace_id: UUID, skill_id: UUID) -> SkillExportResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    custom = await runtime.agent_repo.list_skills(workspace_id=workspace_id, principal_id=principal.user_id)
    all_skills = merge_workspace_skills(custom)
    matched = next((s for s in all_skills if s.skill_id == skill_id), None)
    if matched is None:
        raise to_api_error(IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy skill"))
    return SkillExportResponse(slug=matched.slug, skill_markdown=export_skill_markdown(matched))


@router.patch("/workspaces/{workspace_id}/agent/skills/{skill_id}", response_model=SkillSpec)
async def update_agent_skill(
    request: Request,
    workspace_id: UUID,
    skill_id: UUID,
    body: SkillUpdateRequest,
) -> SkillSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.update_skill(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            skill_id=skill_id,
            name=body.name,
            description=body.description,
            allowed_tools=body.allowed_tools,
            body_markdown=body.body_markdown,
            enabled=body.enabled,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.delete("/workspaces/{workspace_id}/agent/skills/{skill_id}", response_model=DeletedResponse)
async def delete_agent_skill(request: Request, workspace_id: UUID, skill_id: UUID) -> DeletedResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        await runtime.agent_repo.delete_skill(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            skill_id=skill_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return DeletedResponse(deleted=True)


@router.get("/workspaces/{workspace_id}/agent/profiles", response_model=ProfileListResponse)
async def list_agent_profiles(request: Request, workspace_id: UUID) -> ProfileListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        custom = await runtime.agent_repo.list_profiles(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return ProfileListResponse(items=merge_workspace_profiles(custom))


@router.post("/workspaces/{workspace_id}/agent/profiles", response_model=AgentProfileSpec, status_code=201)
async def create_agent_profile(
    request: Request,
    workspace_id: UUID,
    body: ProfileCreateRequest,
) -> AgentProfileSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.create_profile(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            slug=body.slug,
            name=body.name,
            description=body.description,
            base_mode=body.base_mode,
            system_prompt=body.system_prompt,
            allowed_tools=body.allowed_tools,
            default_skills=body.default_skills,
            permission_overrides=body.permission_overrides,
            preferred_llm_connection_id=body.preferred_llm_connection_id,
            preferred_llm_model_id=body.preferred_llm_model_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.patch("/workspaces/{workspace_id}/agent/profiles/{profile_id}", response_model=AgentProfileSpec)
async def update_agent_profile(
    request: Request,
    workspace_id: UUID,
    profile_id: UUID,
    body: ProfileUpdateRequest,
) -> AgentProfileSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.update_profile(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            profile_id=profile_id,
            name=body.name,
            description=body.description,
            base_mode=body.base_mode,
            system_prompt=body.system_prompt,
            allowed_tools=body.allowed_tools,
            default_skills=body.default_skills,
            permission_overrides=body.permission_overrides,
            preferred_llm_connection_id=body.preferred_llm_connection_id,
            preferred_llm_model_id=body.preferred_llm_model_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.delete("/workspaces/{workspace_id}/agent/profiles/{profile_id}", response_model=DeletedResponse)
async def delete_agent_profile(request: Request, workspace_id: UUID, profile_id: UUID) -> DeletedResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        await runtime.agent_repo.delete_profile(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            profile_id=profile_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return DeletedResponse(deleted=True)


@router.get("/workspaces/{workspace_id}/agent/mcp-servers", response_model=McpServerListResponse)
async def list_mcp_servers(request: Request, workspace_id: UUID) -> McpServerListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        items = await runtime.agent_repo.list_mcp_servers(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return McpServerListResponse(items=items)


@router.post("/workspaces/{workspace_id}/agent/mcp-servers", response_model=McpServerSpec, status_code=201)
async def create_mcp_server(request: Request, workspace_id: UUID, body: McpServerCreateRequest) -> McpServerSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.mcp.register_server(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            name=body.name,
            transport=body.transport,
            url=body.url,
            auth_token=body.auth_token,
            custom_headers_meta=body.custom_headers_meta,
            enabled=body.enabled,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.post("/workspaces/{workspace_id}/agent/mcp-servers/{server_id}/sync", response_model=McpServerSpec)
async def sync_mcp_server(request: Request, workspace_id: UUID, server_id: UUID) -> McpServerSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.mcp.sync_server(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            server_id=server_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.patch("/workspaces/{workspace_id}/agent/mcp-servers/{server_id}", response_model=McpServerSpec)
async def update_mcp_server(
    request: Request,
    workspace_id: UUID,
    server_id: UUID,
    body: McpServerUpdateRequest,
) -> McpServerSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.update_mcp_server(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            server_id=server_id,
            enabled=body.enabled,
            url=body.url,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.delete("/workspaces/{workspace_id}/agent/mcp-servers/{server_id}", response_model=DeletedResponse)
async def delete_mcp_server(request: Request, workspace_id: UUID, server_id: UUID) -> DeletedResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        await runtime.agent_repo.delete_mcp_server(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            server_id=server_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return DeletedResponse(deleted=True)


@router.get("/workspaces/{workspace_id}/agent/commands", response_model=CommandListResponse)
async def list_agent_commands(request: Request, workspace_id: UUID) -> CommandListResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_READ, mutating=False)
    try:
        custom = await runtime.agent_repo.list_commands(workspace_id=workspace_id, principal_id=principal.user_id)
    except IdentityError as error:
        raise to_api_error(error) from error
    return CommandListResponse(items=list_all_commands(custom))


@router.post("/workspaces/{workspace_id}/agent/commands", response_model=SlashCommandSpec, status_code=201)
async def create_agent_command(
    request: Request,
    workspace_id: UUID,
    body: CommandCreateRequest,
) -> SlashCommandSpec:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        return await runtime.agent_repo.create_command(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            slug=body.slug,
            description=body.description,
            template_markdown=body.template_markdown,
            arg_schema=body.arg_schema,
            default_profile_slug=body.default_profile_slug,
            enabled=body.enabled,
        )
    except IdentityError as error:
        raise to_api_error(error) from error


@router.delete("/workspaces/{workspace_id}/agent/commands/{command_id}", response_model=DeletedResponse)
async def delete_agent_command(request: Request, workspace_id: UUID, command_id: UUID) -> DeletedResponse:
    principal, runtime = await _require(request, workspace_id, permission=Permission.WORKSPACE_MANAGE, mutating=True)
    try:
        await runtime.agent_repo.delete_command(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            command_id=command_id,
        )
    except IdentityError as error:
        raise to_api_error(error) from error
    return DeletedResponse(deleted=True)
