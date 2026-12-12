from __future__ import annotations

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import ProviderRoute
from agentqa.contracts.providers import (
    AuthScheme,
    DecisionMode,
    ProviderDefinition,
    ProviderModelInfo,
    ProviderRole,
    WireProtocol,
)
from agentqa.models.wire import ModelTransportError

BUILTIN_PROVIDERS: tuple[ProviderDefinition, ...] = (
    ProviderDefinition(
        provider_id="opencode_go",
        display_name="OpenCode Go",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://opencode.ai/zen/go/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        curated_models=[
            ProviderModelInfo(
                model_id="deepseek-v4.1-flash",
                display_name="DeepSeek v4.1 Flash",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
        ],
        supports_model_discovery=False,
        is_custom=False,
        key_env="AGENTQA_LLM_API_KEY",
        base_url_env="AGENTQA_LLM_BASE_URL",
        model_env="AGENTQA_LLM_MODEL",
        legacy_route=ProviderRoute.OPENCODE_GO.value,
    ),
    ProviderDefinition(
        provider_id="google_gemini",
        display_name="Google Gemini",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.GOOGLE_GEMINI,
        supported_drivers=[WireProtocol.GOOGLE_GEMINI],
        default_base_url="https://generativelanguage.googleapis.com/v1beta",
        auth_scheme=AuthScheme.GOOGLE_API_KEY,
        auth_header="x-goog-api-key",
        curated_models=[
            ProviderModelInfo(
                model_id="gemini-2.5-flash",
                display_name="Gemini 2.5 Flash",
                roles=[ProviderRole.LLM],
                context_window=1048576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="gemini-2.5-pro",
                display_name="Gemini 2.5 Pro",
                roles=[ProviderRole.LLM],
                context_window=1048576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_GEMINI_API_KEY",
        base_url_env="AGENTQA_GEMINI_BASE_URL",
        model_env="AGENTQA_GEMINI_MODEL",
    ),
    ProviderDefinition(
        provider_id="openai",
        display_name="OpenAI",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://api.openai.com/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        curated_models=[
            ProviderModelInfo(
                model_id="gpt-4.1-mini",
                display_name="GPT-4.1 Mini",
                roles=[ProviderRole.LLM],
                context_window=1047576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="gpt-4.1",
                display_name="GPT-4.1",
                roles=[ProviderRole.LLM],
                context_window=1047576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="gpt-4o-mini",
                display_name="GPT-4o Mini",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_OPENAI_API_KEY",
        base_url_env="AGENTQA_OPENAI_BASE_URL",
        model_env="AGENTQA_OPENAI_MODEL",
    ),
    ProviderDefinition(
        provider_id="deepseek",
        display_name="DeepSeek",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://api.deepseek.com/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        curated_models=[
            ProviderModelInfo(
                model_id="deepseek-chat",
                display_name="DeepSeek Chat",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=False,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="deepseek-reasoner",
                display_name="DeepSeek Reasoner",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=False,
                supports_structured_output=True,
                supports_tool_calling=False,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_DEEPSEEK_API_KEY",
        base_url_env="AGENTQA_DEEPSEEK_BASE_URL",
        model_env="AGENTQA_DEEPSEEK_MODEL",
    ),
    ProviderDefinition(
        provider_id="openrouter",
        display_name="OpenRouter",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://openrouter.ai/api/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        curated_models=[
            ProviderModelInfo(
                model_id="deepseek/deepseek-chat-v3-0324",
                display_name="DeepSeek Chat v3 (OpenRouter)",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=False,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="google/gemini-2.5-flash",
                display_name="Gemini 2.5 Flash (OpenRouter)",
                roles=[ProviderRole.LLM],
                context_window=1048576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
            ProviderModelInfo(
                model_id="openai/gpt-4.1-mini",
                display_name="GPT-4.1 Mini (OpenRouter)",
                roles=[ProviderRole.LLM],
                context_window=1047576,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_OPENROUTER_API_KEY",
        base_url_env="AGENTQA_OPENROUTER_BASE_URL",
        model_env="AGENTQA_OPENROUTER_MODEL",
    ),
    ProviderDefinition(
        provider_id="commandcode",
        display_name="Command Code",
        roles=[ProviderRole.LLM],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://api.commandcode.ai/provider/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        curated_models=[
            ProviderModelInfo(
                model_id="deepseek/deepseek-v4.1-flash",
                display_name="DeepSeek v4.1 Flash (Command Code)",
                roles=[ProviderRole.LLM],
                context_window=128000,
                supports_vision=True,
                supports_structured_output=True,
                supports_tool_calling=True,
            ),
        ],
        supports_model_discovery=False,
        is_custom=False,
        key_env="AGENTQA_CMD_API_KEY",
        base_url_env="AGENTQA_CMD_BASE_URL",
        model_env="AGENTQA_CMD_CHAT_MODEL",
        legacy_route=ProviderRoute.COMMANDCODE_CHAT.value,
    ),
    ProviderDefinition(
        provider_id="opencode_zen",
        display_name="OpenCode Zen (Jev)",
        roles=[ProviderRole.DECISION],
        default_driver=WireProtocol.SYSTEMONE,
        supported_drivers=[WireProtocol.SYSTEMONE],
        default_base_url="https://opencode.ai/zen/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        curated_models=[
            ProviderModelInfo(
                model_id="jev-1.13-free",
                display_name="Jev 1.13 Free",
                roles=[ProviderRole.DECISION],
                supports_structured_output=True,
                decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            ),
        ],
        supports_model_discovery=False,
        is_custom=False,
        key_env="AGENTQA_JEV_API_KEY",
        base_url_env="AGENTQA_JEV_BASE_URL",
        model_env="AGENTQA_JEV_MODEL",
        legacy_route=ProviderRoute.OPENCODE_ZEN.value,
    ),
    ProviderDefinition(
        provider_id="commandcode_decision",
        display_name="Command Code (System One)",
        roles=[ProviderRole.DECISION],
        default_driver=WireProtocol.SYSTEMONE,
        supported_drivers=[WireProtocol.SYSTEMONE],
        default_base_url="https://api.commandcode.ai/provider/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        curated_models=[
            ProviderModelInfo(
                model_id="typesafe/jev",
                display_name="Typesafe Jev (Command Code)",
                roles=[ProviderRole.DECISION],
                supports_structured_output=True,
                decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            ),
        ],
        supports_model_discovery=False,
        is_custom=False,
        key_env="AGENTQA_CMD_API_KEY",
        base_url_env="AGENTQA_CMD_BASE_URL",
        model_env="AGENTQA_CMD_DECISION_MODEL",
        legacy_route=ProviderRoute.COMMANDCODE_SYSTEMONE.value,
    ),
    ProviderDefinition(
        provider_id="jev_direct",
        display_name="Jev (Direct / Self-hosted)",
        roles=[ProviderRole.DECISION],
        default_driver=WireProtocol.SYSTEMONE,
        supported_drivers=[WireProtocol.SYSTEMONE],
        default_base_url=None,
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        curated_models=[
            ProviderModelInfo(
                model_id="jev-1.13-free",
                display_name="Jev SystemOne",
                roles=[ProviderRole.DECISION],
                supports_structured_output=True,
                decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            ),
        ],
        supports_model_discovery=False,
        is_custom=False,
        key_env="AGENTQA_JEV_DIRECT_API_KEY",
        base_url_env="AGENTQA_JEV_DIRECT_BASE_URL",
        model_env="AGENTQA_JEV_DIRECT_MODEL",
    ),
    ProviderDefinition(
        provider_id="google_gemini_decision",
        display_name="Gemini Decision",
        roles=[ProviderRole.DECISION],
        default_driver=WireProtocol.GOOGLE_GEMINI,
        supported_drivers=[WireProtocol.GOOGLE_GEMINI],
        default_base_url="https://generativelanguage.googleapis.com/v1beta",
        auth_scheme=AuthScheme.GOOGLE_API_KEY,
        auth_header="x-goog-api-key",
        decision_mode=DecisionMode.STRUCTURED_LLM,
        curated_models=[
            ProviderModelInfo(
                model_id="gemini-2.5-flash",
                display_name="Gemini 2.5 Flash (Decision)",
                roles=[ProviderRole.DECISION],
                context_window=1048576,
                supports_structured_output=True,
                decision_mode=DecisionMode.STRUCTURED_LLM,
            ),
            ProviderModelInfo(
                model_id="gemini-2.5-pro",
                display_name="Gemini 2.5 Pro (Decision)",
                roles=[ProviderRole.DECISION],
                context_window=1048576,
                supports_structured_output=True,
                decision_mode=DecisionMode.STRUCTURED_LLM,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_GEMINI_API_KEY",
        base_url_env="AGENTQA_GEMINI_BASE_URL",
        model_env="AGENTQA_GEMINI_DECISION_MODEL",
    ),
    ProviderDefinition(
        provider_id="openrouter_decision",
        display_name="OpenRouter Decision",
        roles=[ProviderRole.DECISION],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[WireProtocol.OPENAI_CHAT],
        default_base_url="https://openrouter.ai/api/v1",
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        decision_mode=DecisionMode.STRUCTURED_LLM,
        curated_models=[
            ProviderModelInfo(
                model_id="google/gemini-2.5-flash",
                display_name="Gemini 2.5 Flash via OpenRouter (Decision)",
                roles=[ProviderRole.DECISION],
                context_window=1048576,
                supports_structured_output=True,
                decision_mode=DecisionMode.STRUCTURED_LLM,
            ),
            ProviderModelInfo(
                model_id="openai/gpt-4.1-mini",
                display_name="GPT-4.1 Mini via OpenRouter (Decision)",
                roles=[ProviderRole.DECISION],
                context_window=1047576,
                supports_structured_output=True,
                decision_mode=DecisionMode.STRUCTURED_LLM,
            ),
        ],
        supports_model_discovery=True,
        is_custom=False,
        key_env="AGENTQA_OPENROUTER_API_KEY",
        base_url_env="AGENTQA_OPENROUTER_BASE_URL",
        model_env="AGENTQA_OPENROUTER_DECISION_MODEL",
    ),
    ProviderDefinition(
        provider_id="custom",
        display_name="Custom Provider (BYOK)",
        roles=[ProviderRole.LLM, ProviderRole.DECISION],
        default_driver=WireProtocol.OPENAI_CHAT,
        supported_drivers=[
            WireProtocol.OPENAI_CHAT,
            WireProtocol.ANTHROPIC_MESSAGES,
            WireProtocol.GOOGLE_GEMINI,
            WireProtocol.SYSTEMONE,
        ],
        default_base_url=None,
        auth_scheme=AuthScheme.BEARER,
        auth_header="authorization",
        decision_mode=None,
        curated_models=[],
        supports_model_discovery=True,
        is_custom=True,
    ),
)

PROVIDER_CATALOG: dict[str, ProviderDefinition] = {
    definition.provider_id: definition for definition in BUILTIN_PROVIDERS
}

ROUTE_TO_PROVIDER_ID: dict[ProviderRoute, str] = {
    ProviderRoute.OPENCODE_GO: "opencode_go",
    ProviderRoute.OPENCODE_ZEN: "opencode_zen",
    ProviderRoute.COMMANDCODE_CHAT: "commandcode",
    ProviderRoute.COMMANDCODE_SYSTEMONE: "commandcode_decision",
}


def list_providers(
    *,
    role: ProviderRole | None = None,
    include_custom: bool = True,
) -> list[ProviderDefinition]:
    items = list(BUILTIN_PROVIDERS)
    if not include_custom:
        items = [item for item in items if not item.is_custom]
    if role is not None:
        items = [item for item in items if role in item.roles]
    return items


def list_llm_providers(*, include_custom: bool = False) -> list[ProviderDefinition]:
    return list_providers(role=ProviderRole.LLM, include_custom=include_custom)


def list_decision_providers(*, include_custom: bool = False) -> list[ProviderDefinition]:
    return list_providers(role=ProviderRole.DECISION, include_custom=include_custom)


def get_provider(provider_id: str) -> ProviderDefinition:
    definition = PROVIDER_CATALOG.get(provider_id)
    if definition is None:
        raise ModelTransportError(ErrorCode.NOT_FOUND, f"Provider '{provider_id}' chưa được đăng ký trong catalog")
    return definition


def provider_for_route(route: ProviderRoute) -> ProviderDefinition:
    return get_provider(ROUTE_TO_PROVIDER_ID[route])


def default_decision_mode(driver: WireProtocol) -> DecisionMode:
    if driver is WireProtocol.SYSTEMONE:
        return DecisionMode.NATIVE_SYSTEMONE
    return DecisionMode.STRUCTURED_LLM
