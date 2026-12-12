from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import field_validator

from agentqa.contracts.agent_runtime import AgentBaseMode, PermissionEffect, ToolRiskLevel, ToolSource
from agentqa.contracts.errors import AgentQAValidationError, ErrorCode, field_error
from agentqa.contracts.values import JsonValue, StrictModel


class ChatSessionStatus(StrEnum):
    IDLE = "idle"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    CANCELLED = "cancelled"
    ERROR = "error"


class ChatMessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED_ONCE = "approved_once"
    APPROVED_SESSION = "approved_session"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ApprovalDecision(StrEnum):
    APPROVED_ONCE = "approved_once"
    APPROVED_SESSION = "approved_session"
    REJECTED = "rejected"


class MentionKind(StrEnum):
    CASE = "case"
    REQUIREMENT = "req"
    SUITE = "suite"
    RUN = "run"
    SOURCE = "source"
    SKILL = "skill"


class ContextPin(StrictModel):
    kind: MentionKind
    ref_id: str
    label: str


class ChatAttachment(StrictModel):
    attachment_id: str
    name: str
    media_type: str
    size_bytes: int = 0
    artifact_id: UUID | None = None
    excerpt: str | None = None
    is_image: bool = False


class ContextBreakdownLayer(StrictModel):
    layer: str
    label: str
    tokens: int


class ContextWindowMeter(StrictModel):
    tokens_used: int
    tokens_limit: int
    usage_pct: float
    threshold_pct: int = 80
    should_compact: bool = False
    layers: list[ContextBreakdownLayer] = []


ChatPartType = Literal[
    "text",
    "reasoning",
    "context_chip",
    "attachment",
    "skill_loaded",
    "tool_call",
    "tool_result",
    "diff_proposal",
    "run_card",
    "verdict_card",
    "compaction_marker",
    "error",
]


class ChatMessagePart(StrictModel):
    type: ChatPartType
    text: str | None = None
    data: dict[str, JsonValue] = {}


class ChatMessageSpec(StrictModel):
    message_id: UUID
    session_id: UUID
    workspace_id: UUID
    seq: int
    role: ChatMessageRole
    parts: list[ChatMessagePart] = []
    model_call_id: UUID | None = None
    usage_snapshot: dict[str, JsonValue] | None = None
    created_at: datetime


class ToolApprovalSpec(StrictModel):
    approval_id: UUID
    session_id: UUID
    workspace_id: UUID
    message_id: UUID | None = None
    tool_call_id: str
    tool_name: str
    tool_source: ToolSource = ToolSource.BUILTIN
    arguments_preview: dict[str, JsonValue] = {}
    risk_level: ToolRiskLevel = ToolRiskLevel.WRITE
    status: ApprovalStatus = ApprovalStatus.PENDING
    decided_by: UUID | None = None
    decided_at: datetime | None = None
    created_at: datetime


class ChatSessionSpec(StrictModel):
    session_id: UUID
    workspace_id: UUID
    created_by: UUID
    title: str
    profile_id: UUID | None = None
    profile_slug: str = "build"
    mode: AgentBaseMode = AgentBaseMode.BUILD
    permission_overrides: dict[str, PermissionEffect] = {}
    llm_connection_id: UUID | None = None
    llm_model_id: str | None = None
    decision_connection_id: UUID | None = None
    decision_model_id: str | None = None
    pinned_context: list[ContextPin] = []
    active_skills: list[str] = []
    compacted_summary: str | None = None
    compacted_up_to_seq: int = 0
    context_tokens_used: int = 0
    context_tokens_limit: int = 128000
    status: ChatSessionStatus = ChatSessionStatus.IDLE
    created_at: datetime
    updated_at: datetime

    @field_validator("title")
    @classmethod
    def require_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise AgentQAValidationError(
                [field_error(("title",), ErrorCode.INPUT_INVALID, "Tiêu đề phiên chat không được rỗng")]
            )
        return cleaned


class ChatStreamEvent(StrictModel):
    seq: int
    event_type: str
    session_id: UUID
    payload: dict[str, JsonValue] = {}
    created_at: datetime
