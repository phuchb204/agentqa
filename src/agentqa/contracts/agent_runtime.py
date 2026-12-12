from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import field_validator

from agentqa.contracts.errors import AgentQAValidationError, ErrorCode, field_error
from agentqa.contracts.values import StrictModel


class PermissionEffect(StrEnum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


class ToolRiskLevel(StrEnum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    EXTERNAL = "external"


class ToolSource(StrEnum):
    BUILTIN = "builtin"
    MCP = "mcp"


class AgentBaseMode(StrEnum):
    PLAN = "plan"
    BUILD = "build"


class SkillSource(StrEnum):
    BUILTIN = "builtin"
    CUSTOM = "custom"


class McpTransport(StrEnum):
    STREAMABLE_HTTP = "streamable_http"
    SSE = "sse"


class McpServerStatus(StrEnum):
    ACTIVE = "active"
    ERROR = "error"
    DISABLED = "disabled"
    PENDING = "pending"


class WorkspaceAgentSettings(StrictModel):
    workspace_id: UUID
    instructions_markdown: str = ""
    default_profile_id: UUID | None = None
    default_profile_slug: str = "build"
    permission_rules: dict[str, PermissionEffect] = {}
    compaction_threshold_pct: int = 80
    updated_at: datetime | None = None

    @field_validator("compaction_threshold_pct")
    @classmethod
    def validate_threshold(cls, value: int) -> int:
        if value < 40 or value > 95:
            raise AgentQAValidationError(
                [
                    field_error(
                        ("compaction_threshold_pct",), ErrorCode.INPUT_INVALID, "Ngưỡng compaction phải từ 40 đến 95"
                    )
                ]
            )
        return value


class SkillSpec(StrictModel):
    skill_id: UUID
    workspace_id: UUID | None = None
    slug: str
    name: str
    description: str
    allowed_tools: list[str] = []
    body_markdown: str
    enabled: bool = True
    source: SkillSource = SkillSource.CUSTOM
    version: int = 1
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for ch in cleaned):
            raise AgentQAValidationError(
                [field_error(("slug",), ErrorCode.INPUT_INVALID, "Slug skill chỉ gồm chữ thường, số, '-' và '_'")]
            )
        return cleaned

    @field_validator("name", "description")
    @classmethod
    def require_non_empty(cls, value: str) -> str:
        if not value.strip():
            raise AgentQAValidationError([field_error(("value",), ErrorCode.INPUT_INVALID, "Trường không được rỗng")])
        return value.strip()


class SkillIndexEntry(StrictModel):
    slug: str
    name: str
    description: str
    source: SkillSource
    allowed_tools: list[str] = []


class AgentProfileSpec(StrictModel):
    profile_id: UUID
    workspace_id: UUID | None = None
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
    is_builtin: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for ch in cleaned):
            raise AgentQAValidationError([field_error(("slug",), ErrorCode.INPUT_INVALID, "Slug profile không hợp lệ")])
        return cleaned

    @field_validator("name")
    @classmethod
    def require_name(cls, value: str) -> str:
        if not value.strip():
            raise AgentQAValidationError(
                [field_error(("name",), ErrorCode.INPUT_INVALID, "Tên profile không được rỗng")]
            )
        return value.strip()


class McpDiscoveredTool(StrictModel):
    name: str
    namespaced_name: str
    description: str = ""
    input_schema: dict[str, Any] = {}
    risk_level: ToolRiskLevel = ToolRiskLevel.EXTERNAL


class McpServerSpec(StrictModel):
    server_id: UUID
    workspace_id: UUID
    name: str
    transport: McpTransport = McpTransport.STREAMABLE_HTTP
    url: str
    credential_ref: str | None = None
    key_hint: str | None = None
    custom_headers_meta: list[str] = []
    enabled: bool = True
    discovered_tools: list[McpDiscoveredTool] = []
    status: McpServerStatus = McpServerStatus.PENDING
    last_error: str | None = None
    last_synced_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("name")
    @classmethod
    def require_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise AgentQAValidationError(
                [field_error(("name",), ErrorCode.INPUT_INVALID, "Tên MCP server không được rỗng")]
            )
        return cleaned


class CommandArgSpec(StrictModel):
    name: str
    description: str = ""
    required: bool = False
    default: str | None = None


class SlashCommandSpec(StrictModel):
    command_id: UUID | None = None
    workspace_id: UUID | None = None
    slug: str
    description: str
    template_markdown: str = ""
    arg_schema: list[CommandArgSpec] = []
    default_profile_slug: str | None = None
    enabled: bool = True
    is_system: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        cleaned = value.strip().lstrip("/").lower()
        if not cleaned or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for ch in cleaned):
            raise AgentQAValidationError(
                [field_error(("slug",), ErrorCode.INPUT_INVALID, "Slug slash command không hợp lệ")]
            )
        return cleaned
