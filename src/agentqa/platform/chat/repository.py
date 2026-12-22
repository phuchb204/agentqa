from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    AgentProfileSpec,
    CommandArgSpec,
    McpDiscoveredTool,
    McpServerSpec,
    McpServerStatus,
    McpTransport,
    PermissionEffect,
    SkillSource,
    SkillSpec,
    SlashCommandSpec,
    ToolRiskLevel,
    ToolSource,
    WorkspaceAgentSettings,
)
from agentqa.contracts.chat import (
    ApprovalStatus,
    ChatMessagePart,
    ChatMessageRole,
    ChatMessageSpec,
    ChatSessionSpec,
    ChatSessionStatus,
    ContextPin,
    ToolApprovalSpec,
)
from agentqa.contracts.errors import ErrorCode
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.scope import set_scope


def _parse_rules(raw: Any) -> dict[str, PermissionEffect]:
    if not isinstance(raw, dict):
        return {}
    result: dict[str, PermissionEffect] = {}
    for key, value in raw.items():
        try:
            result[str(key)] = PermissionEffect(str(value))
        except ValueError:
            continue
    return result


def _row_to_settings(workspace_id: UUID, row: Any | None) -> WorkspaceAgentSettings:
    if row is None:
        return WorkspaceAgentSettings(workspace_id=workspace_id)
    return WorkspaceAgentSettings(
        workspace_id=row.workspace_id,
        instructions_markdown=row.instructions_markdown or "",
        default_profile_id=row.default_profile_id,
        default_profile_slug=row.default_profile_slug or "build",
        permission_rules=_parse_rules(row.permission_rules),
        compaction_threshold_pct=int(row.compaction_threshold_pct),
        updated_at=row.updated_at,
    )


def _row_to_skill(row: Any) -> SkillSpec:
    return SkillSpec(
        skill_id=row.id,
        workspace_id=row.workspace_id,
        slug=row.slug,
        name=row.name,
        description=row.description,
        allowed_tools=[str(item) for item in (row.allowed_tools or [])],
        body_markdown=row.body_markdown or "",
        enabled=bool(row.enabled),
        source=SkillSource(row.source),
        version=int(row.version),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_profile(row: Any) -> AgentProfileSpec:
    return AgentProfileSpec(
        profile_id=row.id,
        workspace_id=row.workspace_id,
        slug=row.slug,
        name=row.name,
        description=row.description or "",
        base_mode=AgentBaseMode(row.base_mode),
        system_prompt=row.system_prompt or "",
        allowed_tools=[str(item) for item in (row.allowed_tools or [])],
        default_skills=[str(item) for item in (row.default_skills or [])],
        permission_overrides=_parse_rules(row.permission_overrides),
        preferred_llm_connection_id=row.preferred_llm_connection_id,
        preferred_llm_model_id=row.preferred_llm_model_id,
        is_builtin=bool(row.is_builtin),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_mcp(row: Any) -> McpServerSpec:
    tools_raw = row.discovered_tools or []
    tools = [McpDiscoveredTool.model_validate(item) for item in tools_raw if isinstance(item, dict)]
    return McpServerSpec(
        server_id=row.id,
        workspace_id=row.workspace_id,
        name=row.name,
        transport=McpTransport(row.transport),
        url=row.url,
        credential_ref=row.credential_ref,
        key_hint=row.key_hint,
        custom_headers_meta=[str(item) for item in (row.custom_headers_meta or [])],
        enabled=bool(row.enabled),
        discovered_tools=tools,
        status=McpServerStatus(row.status),
        last_error=row.last_error,
        last_synced_at=row.last_synced_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_command(row: Any) -> SlashCommandSpec:
    args_raw = row.arg_schema or []
    args = [CommandArgSpec.model_validate(item) for item in args_raw if isinstance(item, dict)]
    return SlashCommandSpec(
        command_id=row.id,
        workspace_id=row.workspace_id,
        slug=row.slug,
        description=row.description,
        template_markdown=row.template_markdown or "",
        arg_schema=args,
        default_profile_slug=row.default_profile_slug,
        enabled=bool(row.enabled),
        is_system=False,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_session(row: Any) -> ChatSessionSpec:
    pins_raw = row.pinned_context or []
    pins = [ContextPin.model_validate(item) for item in pins_raw if isinstance(item, dict)]
    return ChatSessionSpec(
        session_id=row.id,
        workspace_id=row.workspace_id,
        created_by=row.created_by,
        title=row.title,
        profile_id=row.profile_id,
        profile_slug=row.profile_slug or "build",
        mode=AgentBaseMode(row.mode),
        permission_overrides=_parse_rules(row.permission_overrides),
        llm_connection_id=row.llm_connection_id,
        llm_model_id=row.llm_model_id,
        decision_connection_id=row.decision_connection_id,
        decision_model_id=row.decision_model_id,
        pinned_context=pins,
        active_skills=[str(item) for item in (row.active_skills or [])],
        compacted_summary=row.compacted_summary,
        compacted_up_to_seq=int(row.compacted_up_to_seq or 0),
        context_tokens_used=int(row.context_tokens_used or 0),
        context_tokens_limit=int(row.context_tokens_limit or 128000),
        status=ChatSessionStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_message(row: Any) -> ChatMessageSpec:
    parts_raw = row.parts or []
    parts = [ChatMessagePart.model_validate(item) for item in parts_raw if isinstance(item, dict)]
    return ChatMessageSpec(
        message_id=row.id,
        session_id=row.session_id,
        workspace_id=row.workspace_id,
        seq=int(row.seq),
        role=ChatMessageRole(row.role),
        parts=parts,
        model_call_id=row.model_call_id,
        usage_snapshot=row.usage_snapshot if isinstance(row.usage_snapshot, dict) else None,
        created_at=row.created_at,
    )


def _row_to_approval(row: Any) -> ToolApprovalSpec:
    return ToolApprovalSpec(
        approval_id=row.id,
        session_id=row.session_id,
        workspace_id=row.workspace_id,
        message_id=row.message_id,
        tool_call_id=row.tool_call_id,
        tool_name=row.tool_name,
        tool_source=ToolSource(row.tool_source),
        arguments_preview=row.arguments_preview if isinstance(row.arguments_preview, dict) else {},
        risk_level=ToolRiskLevel(row.risk_level),
        status=ApprovalStatus(row.status),
        decided_by=row.decided_by,
        decided_at=row.decided_at,
        created_at=row.created_at,
    )


class AgentRuntimeRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._factory = create_session_factory(engine)

    async def get_settings(self, *, workspace_id: UUID, principal_id: UUID) -> WorkspaceAgentSettings:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.select(tables.workspace_agent_settings).where(
                        tables.workspace_agent_settings.c.workspace_id == workspace_id
                    )
                )
            ).first()
            return _row_to_settings(workspace_id, row)

    async def upsert_settings(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        instructions_markdown: str | None = None,
        default_profile_id: UUID | None = None,
        default_profile_slug: str | None = None,
        permission_rules: dict[str, PermissionEffect] | None = None,
        compaction_threshold_pct: int | None = None,
    ) -> WorkspaceAgentSettings:
        current = await self.get_settings(workspace_id=workspace_id, principal_id=principal_id)
        merged = WorkspaceAgentSettings(
            workspace_id=workspace_id,
            instructions_markdown=(
                instructions_markdown if instructions_markdown is not None else current.instructions_markdown
            ),
            default_profile_id=default_profile_id if default_profile_id is not None else current.default_profile_id,
            default_profile_slug=(
                default_profile_slug if default_profile_slug is not None else current.default_profile_slug
            ),
            permission_rules=permission_rules if permission_rules is not None else current.permission_rules,
            compaction_threshold_pct=(
                compaction_threshold_pct if compaction_threshold_pct is not None else current.compaction_threshold_pct
            ),
        )
        now = datetime.now(UTC)
        stmt = (
            pg_insert(tables.workspace_agent_settings)
            .values(
                id=uuid4(),
                workspace_id=workspace_id,
                instructions_markdown=merged.instructions_markdown,
                default_profile_id=merged.default_profile_id,
                default_profile_slug=merged.default_profile_slug,
                permission_rules={k: v.value for k, v in merged.permission_rules.items()},
                compaction_threshold_pct=merged.compaction_threshold_pct,
                updated_at=now,
            )
            .on_conflict_do_update(
                index_elements=["workspace_id"],
                set_={
                    "instructions_markdown": merged.instructions_markdown,
                    "default_profile_id": merged.default_profile_id,
                    "default_profile_slug": merged.default_profile_slug,
                    "permission_rules": {k: v.value for k, v in merged.permission_rules.items()},
                    "compaction_threshold_pct": merged.compaction_threshold_pct,
                    "updated_at": now,
                },
            )
            .returning(tables.workspace_agent_settings)
        )
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (await session.execute(stmt)).one()
            return _row_to_settings(workspace_id, row)

    async def list_skills(self, *, workspace_id: UUID, principal_id: UUID) -> list[SkillSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.workspace_skills)
                    .where(tables.workspace_skills.c.workspace_id == workspace_id)
                    .order_by(tables.workspace_skills.c.slug.asc())
                )
            ).all()
            return [_row_to_skill(row) for row in rows]

    async def create_skill(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        slug: str,
        name: str,
        description: str,
        allowed_tools: list[str],
        body_markdown: str,
        enabled: bool = True,
        source: SkillSource = SkillSource.CUSTOM,
    ) -> SkillSpec:
        validated = SkillSpec(
            skill_id=uuid4(),
            workspace_id=workspace_id,
            slug=slug,
            name=name,
            description=description,
            allowed_tools=allowed_tools,
            body_markdown=body_markdown,
            enabled=enabled,
            source=source,
            version=1,
        )
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_skills.c.id).where(
                        tables.workspace_skills.c.workspace_id == workspace_id,
                        tables.workspace_skills.c.slug == validated.slug,
                    )
                )
            ).first()
            if existing is not None:
                raise IdentityError(ErrorCode.INPUT_INVALID, f"Skill '{validated.slug}' đã tồn tại")
            row = (
                await session.execute(
                    sa.insert(tables.workspace_skills)
                    .values(
                        id=validated.skill_id,
                        workspace_id=workspace_id,
                        slug=validated.slug,
                        name=validated.name,
                        description=validated.description,
                        allowed_tools=list(validated.allowed_tools),
                        body_markdown=validated.body_markdown,
                        enabled=validated.enabled,
                        source=validated.source.value,
                        version=1,
                        created_at=now,
                        updated_at=now,
                    )
                    .returning(tables.workspace_skills)
                )
            ).one()
            return _row_to_skill(row)

    async def update_skill(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        skill_id: UUID,
        name: str | None = None,
        description: str | None = None,
        allowed_tools: list[str] | None = None,
        body_markdown: str | None = None,
        enabled: bool | None = None,
    ) -> SkillSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_skills).where(
                        tables.workspace_skills.c.workspace_id == workspace_id,
                        tables.workspace_skills.c.id == skill_id,
                    )
                )
            ).first()
            if existing is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy skill")
            values: dict[str, Any] = {"updated_at": datetime.now(UTC), "version": int(existing.version) + 1}
            if name is not None:
                values["name"] = name.strip()
            if description is not None:
                values["description"] = description.strip()
            if allowed_tools is not None:
                values["allowed_tools"] = list(allowed_tools)
            if body_markdown is not None:
                values["body_markdown"] = body_markdown
            if enabled is not None:
                values["enabled"] = enabled
            row = (
                await session.execute(
                    sa.update(tables.workspace_skills)
                    .where(
                        tables.workspace_skills.c.workspace_id == workspace_id,
                        tables.workspace_skills.c.id == skill_id,
                    )
                    .values(**values)
                    .returning(tables.workspace_skills)
                )
            ).one()
            return _row_to_skill(row)

    async def delete_skill(self, *, workspace_id: UUID, principal_id: UUID, skill_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            result = await session.execute(
                sa.delete(tables.workspace_skills).where(
                    tables.workspace_skills.c.workspace_id == workspace_id,
                    tables.workspace_skills.c.id == skill_id,
                )
            )
            if result.rowcount == 0:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy skill để xoá")

    async def list_profiles(self, *, workspace_id: UUID, principal_id: UUID) -> list[AgentProfileSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.workspace_agent_profiles)
                    .where(tables.workspace_agent_profiles.c.workspace_id == workspace_id)
                    .order_by(tables.workspace_agent_profiles.c.slug.asc())
                )
            ).all()
            return [_row_to_profile(row) for row in rows]

    async def create_profile(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        slug: str,
        name: str,
        description: str,
        base_mode: AgentBaseMode,
        system_prompt: str,
        allowed_tools: list[str],
        default_skills: list[str],
        permission_overrides: dict[str, PermissionEffect],
        preferred_llm_connection_id: UUID | None = None,
        preferred_llm_model_id: str | None = None,
    ) -> AgentProfileSpec:
        validated = AgentProfileSpec(
            profile_id=uuid4(),
            workspace_id=workspace_id,
            slug=slug,
            name=name,
            description=description,
            base_mode=base_mode,
            system_prompt=system_prompt,
            allowed_tools=allowed_tools,
            default_skills=default_skills,
            permission_overrides=permission_overrides,
            preferred_llm_connection_id=preferred_llm_connection_id,
            preferred_llm_model_id=preferred_llm_model_id,
            is_builtin=False,
        )
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_agent_profiles.c.id).where(
                        tables.workspace_agent_profiles.c.workspace_id == workspace_id,
                        tables.workspace_agent_profiles.c.slug == validated.slug,
                    )
                )
            ).first()
            if existing is not None:
                raise IdentityError(ErrorCode.INPUT_INVALID, f"Profile '{validated.slug}' đã tồn tại")
            row = (
                await session.execute(
                    sa.insert(tables.workspace_agent_profiles)
                    .values(
                        id=validated.profile_id,
                        workspace_id=workspace_id,
                        slug=validated.slug,
                        name=validated.name,
                        description=validated.description,
                        base_mode=validated.base_mode.value,
                        system_prompt=validated.system_prompt,
                        allowed_tools=list(validated.allowed_tools),
                        default_skills=list(validated.default_skills),
                        permission_overrides={k: v.value for k, v in validated.permission_overrides.items()},
                        preferred_llm_connection_id=validated.preferred_llm_connection_id,
                        preferred_llm_model_id=validated.preferred_llm_model_id,
                        is_builtin=False,
                        created_at=now,
                        updated_at=now,
                    )
                    .returning(tables.workspace_agent_profiles)
                )
            ).one()
            return _row_to_profile(row)

    async def update_profile(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        profile_id: UUID,
        name: str | None = None,
        description: str | None = None,
        base_mode: AgentBaseMode | None = None,
        system_prompt: str | None = None,
        allowed_tools: list[str] | None = None,
        default_skills: list[str] | None = None,
        permission_overrides: dict[str, PermissionEffect] | None = None,
        preferred_llm_connection_id: UUID | None = None,
        preferred_llm_model_id: str | None = None,
    ) -> AgentProfileSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_agent_profiles).where(
                        tables.workspace_agent_profiles.c.workspace_id == workspace_id,
                        tables.workspace_agent_profiles.c.id == profile_id,
                    )
                )
            ).first()
            if existing is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy profile")
            values: dict[str, Any] = {"updated_at": datetime.now(UTC)}
            if name is not None:
                values["name"] = name.strip()
            if description is not None:
                values["description"] = description
            if base_mode is not None:
                values["base_mode"] = base_mode.value
            if system_prompt is not None:
                values["system_prompt"] = system_prompt
            if allowed_tools is not None:
                values["allowed_tools"] = list(allowed_tools)
            if default_skills is not None:
                values["default_skills"] = list(default_skills)
            if permission_overrides is not None:
                values["permission_overrides"] = {k: v.value for k, v in permission_overrides.items()}
            if preferred_llm_connection_id is not None:
                values["preferred_llm_connection_id"] = preferred_llm_connection_id
            if preferred_llm_model_id is not None:
                values["preferred_llm_model_id"] = preferred_llm_model_id
            row = (
                await session.execute(
                    sa.update(tables.workspace_agent_profiles)
                    .where(
                        tables.workspace_agent_profiles.c.workspace_id == workspace_id,
                        tables.workspace_agent_profiles.c.id == profile_id,
                    )
                    .values(**values)
                    .returning(tables.workspace_agent_profiles)
                )
            ).one()
            return _row_to_profile(row)

    async def delete_profile(self, *, workspace_id: UUID, principal_id: UUID, profile_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            result = await session.execute(
                sa.delete(tables.workspace_agent_profiles).where(
                    tables.workspace_agent_profiles.c.workspace_id == workspace_id,
                    tables.workspace_agent_profiles.c.id == profile_id,
                )
            )
            if result.rowcount == 0:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy profile để xoá")

    async def list_mcp_servers(self, *, workspace_id: UUID, principal_id: UUID) -> list[McpServerSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.workspace_mcp_servers)
                    .where(tables.workspace_mcp_servers.c.workspace_id == workspace_id)
                    .order_by(tables.workspace_mcp_servers.c.name.asc())
                )
            ).all()
            return [_row_to_mcp(row) for row in rows]

    async def get_mcp_server(self, *, workspace_id: UUID, principal_id: UUID, server_id: UUID) -> McpServerSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.select(tables.workspace_mcp_servers).where(
                        tables.workspace_mcp_servers.c.workspace_id == workspace_id,
                        tables.workspace_mcp_servers.c.id == server_id,
                    )
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy MCP server")
            return _row_to_mcp(row)

    async def create_mcp_server(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        name: str,
        transport: McpTransport,
        url: str,
        credential_ref: str | None = None,
        key_hint: str | None = None,
        custom_headers_meta: list[str] | None = None,
        enabled: bool = True,
    ) -> McpServerSpec:
        now = datetime.now(UTC)
        server_id = uuid4()
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_mcp_servers.c.id).where(
                        tables.workspace_mcp_servers.c.workspace_id == workspace_id,
                        tables.workspace_mcp_servers.c.name == name.strip(),
                    )
                )
            ).first()
            if existing is not None:
                raise IdentityError(ErrorCode.INPUT_INVALID, f"MCP server '{name}' đã tồn tại")
            row = (
                await session.execute(
                    sa.insert(tables.workspace_mcp_servers)
                    .values(
                        id=server_id,
                        workspace_id=workspace_id,
                        name=name.strip(),
                        transport=transport.value,
                        url=url.strip(),
                        credential_ref=credential_ref,
                        key_hint=key_hint,
                        custom_headers_meta=list(custom_headers_meta or []),
                        enabled=enabled,
                        discovered_tools=[],
                        status=McpServerStatus.PENDING.value,
                        created_at=now,
                        updated_at=now,
                    )
                    .returning(tables.workspace_mcp_servers)
                )
            ).one()
            return _row_to_mcp(row)

    async def update_mcp_server(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        server_id: UUID,
        enabled: bool | None = None,
        url: str | None = None,
        discovered_tools: list[McpDiscoveredTool] | None = None,
        status: McpServerStatus | None = None,
        last_error: str | None = None,
        last_synced_at: datetime | None = None,
    ) -> McpServerSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            values: dict[str, Any] = {"updated_at": datetime.now(UTC)}
            if enabled is not None:
                values["enabled"] = enabled
            if url is not None:
                values["url"] = url.strip()
            if discovered_tools is not None:
                values["discovered_tools"] = [tool.model_dump(mode="json") for tool in discovered_tools]
            if status is not None:
                values["status"] = status.value
            if last_error is not None or status is McpServerStatus.ACTIVE:
                values["last_error"] = last_error
            if last_synced_at is not None:
                values["last_synced_at"] = last_synced_at
            row = (
                await session.execute(
                    sa.update(tables.workspace_mcp_servers)
                    .where(
                        tables.workspace_mcp_servers.c.workspace_id == workspace_id,
                        tables.workspace_mcp_servers.c.id == server_id,
                    )
                    .values(**values)
                    .returning(tables.workspace_mcp_servers)
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy MCP server")
            return _row_to_mcp(row)

    async def delete_mcp_server(self, *, workspace_id: UUID, principal_id: UUID, server_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            result = await session.execute(
                sa.delete(tables.workspace_mcp_servers).where(
                    tables.workspace_mcp_servers.c.workspace_id == workspace_id,
                    tables.workspace_mcp_servers.c.id == server_id,
                )
            )
            if result.rowcount == 0:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy MCP server để xoá")

    async def list_commands(self, *, workspace_id: UUID, principal_id: UUID) -> list[SlashCommandSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.workspace_commands)
                    .where(tables.workspace_commands.c.workspace_id == workspace_id)
                    .order_by(tables.workspace_commands.c.slug.asc())
                )
            ).all()
            return [_row_to_command(row) for row in rows]

    async def create_command(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        slug: str,
        description: str,
        template_markdown: str,
        arg_schema: list[CommandArgSpec],
        default_profile_slug: str | None = None,
        enabled: bool = True,
    ) -> SlashCommandSpec:
        validated = SlashCommandSpec(
            command_id=uuid4(),
            workspace_id=workspace_id,
            slug=slug,
            description=description,
            template_markdown=template_markdown,
            arg_schema=arg_schema,
            default_profile_slug=default_profile_slug,
            enabled=enabled,
            is_system=False,
        )
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            existing = (
                await session.execute(
                    sa.select(tables.workspace_commands.c.id).where(
                        tables.workspace_commands.c.workspace_id == workspace_id,
                        tables.workspace_commands.c.slug == validated.slug,
                    )
                )
            ).first()
            if existing is not None:
                raise IdentityError(ErrorCode.INPUT_INVALID, f"Slash command '/{validated.slug}' đã tồn tại")
            row = (
                await session.execute(
                    sa.insert(tables.workspace_commands)
                    .values(
                        id=validated.command_id,
                        workspace_id=workspace_id,
                        slug=validated.slug,
                        description=validated.description,
                        template_markdown=validated.template_markdown,
                        arg_schema=[arg.model_dump(mode="json") for arg in validated.arg_schema],
                        default_profile_slug=validated.default_profile_slug,
                        enabled=validated.enabled,
                        created_at=now,
                        updated_at=now,
                    )
                    .returning(tables.workspace_commands)
                )
            ).one()
            return _row_to_command(row)

    async def delete_command(self, *, workspace_id: UUID, principal_id: UUID, command_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            result = await session.execute(
                sa.delete(tables.workspace_commands).where(
                    tables.workspace_commands.c.workspace_id == workspace_id,
                    tables.workspace_commands.c.id == command_id,
                )
            )
            if result.rowcount == 0:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy command để xoá")

    async def list_sessions(self, *, workspace_id: UUID, principal_id: UUID) -> list[ChatSessionSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.chat_sessions)
                    .where(tables.chat_sessions.c.workspace_id == workspace_id)
                    .order_by(tables.chat_sessions.c.updated_at.desc())
                )
            ).all()
            return [_row_to_session(row) for row in rows]

    async def get_session(self, *, workspace_id: UUID, principal_id: UUID, session_id: UUID) -> ChatSessionSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.select(tables.chat_sessions).where(
                        tables.chat_sessions.c.workspace_id == workspace_id,
                        tables.chat_sessions.c.id == session_id,
                    )
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy phiên chat")
            return _row_to_session(row)

    async def create_session(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        title: str,
        profile_id: UUID | None = None,
        profile_slug: str = "build",
        mode: AgentBaseMode = AgentBaseMode.BUILD,
        llm_connection_id: UUID | None = None,
        llm_model_id: str | None = None,
        decision_connection_id: UUID | None = None,
        decision_model_id: str | None = None,
        pinned_context: list[ContextPin] | None = None,
        active_skills: list[str] | None = None,
        context_tokens_limit: int = 128000,
    ) -> ChatSessionSpec:
        now = datetime.now(UTC)
        session_id = uuid4()
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.insert(tables.chat_sessions)
                    .values(
                        id=session_id,
                        workspace_id=workspace_id,
                        created_by=principal_id,
                        title=title.strip() or "Phiên chat mới",
                        profile_id=profile_id,
                        profile_slug=profile_slug,
                        mode=mode.value,
                        permission_overrides={},
                        llm_connection_id=llm_connection_id,
                        llm_model_id=llm_model_id,
                        decision_connection_id=decision_connection_id,
                        decision_model_id=decision_model_id,
                        pinned_context=[pin.model_dump(mode="json") for pin in (pinned_context or [])],
                        active_skills=list(active_skills or []),
                        compacted_summary=None,
                        compacted_up_to_seq=0,
                        context_tokens_used=0,
                        context_tokens_limit=context_tokens_limit,
                        status=ChatSessionStatus.IDLE.value,
                        created_at=now,
                        updated_at=now,
                    )
                    .returning(tables.chat_sessions)
                )
            ).one()
            return _row_to_session(row)

    async def update_session(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        title: str | None = None,
        profile_id: UUID | None = None,
        profile_slug: str | None = None,
        mode: AgentBaseMode | None = None,
        permission_overrides: dict[str, PermissionEffect] | None = None,
        llm_connection_id: UUID | None = None,
        llm_model_id: str | None = None,
        decision_connection_id: UUID | None = None,
        decision_model_id: str | None = None,
        pinned_context: list[ContextPin] | None = None,
        active_skills: list[str] | None = None,
        compacted_summary: str | None = None,
        compacted_up_to_seq: int | None = None,
        context_tokens_used: int | None = None,
        context_tokens_limit: int | None = None,
        status: ChatSessionStatus | None = None,
    ) -> ChatSessionSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            values: dict[str, Any] = {"updated_at": datetime.now(UTC)}
            if title is not None:
                values["title"] = title.strip()
            if profile_id is not None:
                values["profile_id"] = profile_id
            if profile_slug is not None:
                values["profile_slug"] = profile_slug
            if mode is not None:
                values["mode"] = mode.value
            if permission_overrides is not None:
                values["permission_overrides"] = {k: v.value for k, v in permission_overrides.items()}
            if llm_connection_id is not None:
                values["llm_connection_id"] = llm_connection_id
            if llm_model_id is not None:
                values["llm_model_id"] = llm_model_id
            if decision_connection_id is not None:
                values["decision_connection_id"] = decision_connection_id
            if decision_model_id is not None:
                values["decision_model_id"] = decision_model_id
            if pinned_context is not None:
                values["pinned_context"] = [pin.model_dump(mode="json") for pin in pinned_context]
            if active_skills is not None:
                values["active_skills"] = list(active_skills)
            if compacted_summary is not None:
                values["compacted_summary"] = compacted_summary
            if compacted_up_to_seq is not None:
                values["compacted_up_to_seq"] = compacted_up_to_seq
            if context_tokens_used is not None:
                values["context_tokens_used"] = context_tokens_used
            if context_tokens_limit is not None:
                values["context_tokens_limit"] = context_tokens_limit
            if status is not None:
                values["status"] = status.value
            if status is ChatSessionStatus.CANCELLED:
                approvals = tables.chat_tool_approvals
                await session.execute(
                    sa.update(approvals)
                    .where(
                        approvals.c.workspace_id == workspace_id,
                        approvals.c.session_id == session_id,
                        approvals.c.status == ApprovalStatus.PENDING.value,
                    )
                    .values(status=ApprovalStatus.REJECTED.value, decided_at=datetime.now(UTC))
                )
            row = (
                await session.execute(
                    sa.update(tables.chat_sessions)
                    .where(
                        tables.chat_sessions.c.workspace_id == workspace_id,
                        tables.chat_sessions.c.id == session_id,
                    )
                    .values(**values)
                    .returning(tables.chat_sessions)
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy phiên chat")
            return _row_to_session(row)

    async def delete_session(self, *, workspace_id: UUID, principal_id: UUID, session_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            result = await session.execute(
                sa.delete(tables.chat_sessions).where(
                    tables.chat_sessions.c.workspace_id == workspace_id,
                    tables.chat_sessions.c.id == session_id,
                )
            )
            if result.rowcount == 0:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy phiên chat để xoá")

    async def list_messages(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        after_seq: int = 0,
    ) -> list[ChatMessageSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.chat_messages)
                    .where(
                        tables.chat_messages.c.workspace_id == workspace_id,
                        tables.chat_messages.c.session_id == session_id,
                        tables.chat_messages.c.seq > after_seq,
                    )
                    .order_by(tables.chat_messages.c.seq.asc())
                )
            ).all()
            return [_row_to_message(row) for row in rows]

    async def append_message(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        role: ChatMessageRole,
        parts: list[ChatMessagePart],
        model_call_id: UUID | None = None,
        usage_snapshot: dict[str, Any] | None = None,
        message_id: UUID | None = None,
    ) -> ChatMessageSpec:
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            await session.execute(
                sa.select(tables.chat_sessions.c.id)
                .where(tables.chat_sessions.c.id == session_id, tables.chat_sessions.c.workspace_id == workspace_id)
                .with_for_update()
            )
            max_seq = (
                await session.execute(
                    sa.select(sa.func.coalesce(sa.func.max(tables.chat_messages.c.seq), 0)).where(
                        tables.chat_messages.c.workspace_id == workspace_id,
                        tables.chat_messages.c.session_id == session_id,
                    )
                )
            ).scalar_one()
            next_seq = int(max_seq) + 1
            row = (
                await session.execute(
                    pg_insert(tables.chat_messages)
                    .on_conflict_do_nothing(index_elements=["id"])
                    .values(
                        id=message_id or uuid4(),
                        workspace_id=workspace_id,
                        session_id=session_id,
                        seq=next_seq,
                        role=role.value,
                        parts=[part.model_dump(mode="json") for part in parts],
                        model_call_id=model_call_id,
                        usage_snapshot=usage_snapshot,
                        created_at=now,
                    )
                    .returning(tables.chat_messages)
                )
            ).one_or_none()
            if row is None:
                raise IdentityError(ErrorCode.INPUT_INVALID, "Mã tin đã được sử dụng. Tải lại hội thoại để đối chiếu.")
            await session.execute(
                sa.update(tables.chat_sessions)
                .where(
                    tables.chat_sessions.c.workspace_id == workspace_id,
                    tables.chat_sessions.c.id == session_id,
                )
                .values(updated_at=now)
            )
            return _row_to_message(row)

    async def clear_session_messages(self, *, workspace_id: UUID, principal_id: UUID, session_id: UUID) -> None:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            await session.execute(
                sa.delete(tables.chat_messages).where(
                    tables.chat_messages.c.workspace_id == workspace_id,
                    tables.chat_messages.c.session_id == session_id,
                )
            )
            await session.execute(
                sa.update(tables.chat_sessions)
                .where(
                    tables.chat_sessions.c.workspace_id == workspace_id,
                    tables.chat_sessions.c.id == session_id,
                )
                .values(
                    compacted_summary=None,
                    compacted_up_to_seq=0,
                    context_tokens_used=0,
                    updated_at=datetime.now(UTC),
                )
            )

    async def create_approval(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        tool_call_id: str,
        tool_name: str,
        tool_source: ToolSource,
        arguments_preview: dict[str, Any],
        risk_level: ToolRiskLevel,
        message_id: UUID | None = None,
    ) -> ToolApprovalSpec:
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.insert(tables.chat_tool_approvals)
                    .values(
                        id=uuid4(),
                        workspace_id=workspace_id,
                        session_id=session_id,
                        message_id=message_id,
                        tool_call_id=tool_call_id,
                        tool_name=tool_name,
                        tool_source=tool_source.value,
                        arguments_preview=arguments_preview,
                        risk_level=risk_level.value,
                        status=ApprovalStatus.PENDING.value,
                        created_at=now,
                    )
                    .returning(tables.chat_tool_approvals)
                )
            ).one()
            return _row_to_approval(row)

    async def list_approvals(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
    ) -> list[ToolApprovalSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            rows = (
                await session.execute(
                    sa.select(tables.chat_tool_approvals)
                    .where(
                        tables.chat_tool_approvals.c.workspace_id == workspace_id,
                        tables.chat_tool_approvals.c.session_id == session_id,
                    )
                    .order_by(tables.chat_tool_approvals.c.created_at.asc())
                )
            ).all()
            return [_row_to_approval(row) for row in rows]

    async def get_approval(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        approval_id: UUID,
    ) -> ToolApprovalSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.select(tables.chat_tool_approvals).where(
                        tables.chat_tool_approvals.c.workspace_id == workspace_id,
                        tables.chat_tool_approvals.c.session_id == session_id,
                        tables.chat_tool_approvals.c.id == approval_id,
                    )
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy yêu cầu phê duyệt công cụ")
            return _row_to_approval(row)

    async def decide_approval(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        session_id: UUID,
        approval_id: UUID,
        status: ApprovalStatus,
    ) -> ToolApprovalSpec:
        now = datetime.now(UTC)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            row = (
                await session.execute(
                    sa.update(tables.chat_tool_approvals)
                    .where(
                        tables.chat_tool_approvals.c.workspace_id == workspace_id,
                        tables.chat_tool_approvals.c.session_id == session_id,
                        tables.chat_tool_approvals.c.id == approval_id,
                        tables.chat_tool_approvals.c.status == ApprovalStatus.PENDING.value,
                    )
                    .values(
                        status=status.value,
                        decided_by=principal_id,
                        decided_at=now,
                    )
                    .returning(tables.chat_tool_approvals)
                )
            ).first()
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy yêu cầu phê duyệt công cụ")
            return _row_to_approval(row)
