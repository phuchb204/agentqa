from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import field_validator

from agentqa.contracts.errors import AgentQAValidationError, ErrorCode, field_error
from agentqa.contracts.values import StrictModel


class WireProtocol(StrEnum):
    OPENAI_CHAT = "openai_chat"
    GOOGLE_GEMINI = "google_gemini"
    ANTHROPIC_MESSAGES = "anthropic_messages"
    SYSTEMONE = "systemone"


class ProviderRole(StrEnum):
    LLM = "llm"
    DECISION = "decision"


class DecisionMode(StrEnum):
    NATIVE_SYSTEMONE = "native_systemone"
    STRUCTURED_LLM = "structured_llm"


class AuthScheme(StrEnum):
    BEARER = "bearer"
    GOOGLE_API_KEY = "x_goog_api_key"
    ANTHROPIC_API_KEY = "x_api_key"
    CUSTOM_HEADER = "custom_header"
    NONE = "none"


class ProviderAuthMethodType(StrEnum):
    API_KEY = "api_key"
    OAUTH_BROWSER = "oauth_browser"
    OAUTH_DEVICE = "oauth_device"
    ENV = "env"
    NONE = "none"


class ProviderAuthMethod(StrictModel):
    method_id: str
    type: ProviderAuthMethodType
    label: str
    description: str | None = None


class ConnectionStatus(StrEnum):
    ACTIVE = "active"
    DEGRADED = "degraded"
    ERROR = "error"
    DISABLED = "disabled"


class ProviderModelInfo(StrictModel):
    model_id: str
    display_name: str
    roles: list[ProviderRole] = [ProviderRole.LLM]
    context_window: int | None = None
    supports_vision: bool = False
    supports_structured_output: bool = False
    supports_tool_calling: bool = False
    decision_mode: DecisionMode | None = None
    supported_variants: list[str] = []


class ProviderCapabilitiesReceipt(StrictModel):
    vision: bool = False
    structured_output: bool = False
    tool_calling: bool = False
    context_window: int | None = None
    latency_ms: int | None = None
    discovered_models: list[str] = []
    checked_at: datetime | None = None
    ok: bool = True
    error: str | None = None


class ProviderDefinition(StrictModel):
    provider_id: str
    display_name: str
    roles: list[ProviderRole]
    default_driver: WireProtocol
    supported_drivers: list[WireProtocol] = []
    default_base_url: str | None = None
    auth_scheme: AuthScheme = AuthScheme.BEARER
    auth_header: str = "authorization"
    decision_mode: DecisionMode | None = None
    curated_models: list[ProviderModelInfo] = []
    auth_methods: list[ProviderAuthMethod] = []
    supports_model_discovery: bool = False
    is_custom: bool = False
    key_env: str | None = None
    base_url_env: str | None = None
    model_env: str | None = None
    legacy_route: str | None = None

    @field_validator("provider_id")
    @classmethod
    def require_provider_id(cls, value: str) -> str:
        if not value.strip():
            raise AgentQAValidationError(
                [field_error(("provider_id",), ErrorCode.INPUT_INVALID, "Provider ID không được rỗng")]
            )
        return value


class ProviderConnectionSpec(StrictModel):
    connection_id: UUID
    workspace_id: UUID
    provider_id: str
    label: str
    driver: WireProtocol
    roles: list[ProviderRole]
    base_url: str
    credential_ref: str | None = None
    key_hint: str | None = None
    auth_scheme: AuthScheme = AuthScheme.BEARER
    auth_header_name: str | None = None
    custom_headers_meta: list[str] = []
    enabled_models: list[str] = []
    default_model: str | None = None
    decision_mode: DecisionMode | None = None
    status: ConnectionStatus = ConnectionStatus.ACTIVE
    last_checked_at: datetime | None = None
    capabilities_receipt: ProviderCapabilitiesReceipt | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("label")
    @classmethod
    def require_label(cls, value: str) -> str:
        if not value.strip():
            raise AgentQAValidationError([field_error(("label",), ErrorCode.INPUT_INVALID, "Label không được rỗng")])
        return value


ProviderConnection = ProviderConnectionSpec


class WorkspaceModelBinding(StrictModel):
    workspace_id: UUID
    llm_connection_id: UUID | None = None
    llm_model_id: str | None = None
    decision_connection_id: UUID | None = None
    decision_model_id: str | None = None
    updated_at: datetime | None = None
