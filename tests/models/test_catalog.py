from __future__ import annotations

import pytest

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import ProviderRoute
from agentqa.contracts.providers import DecisionMode, ProviderRole, WireProtocol
from agentqa.models.catalog import (
    PROVIDER_CATALOG,
    default_decision_mode,
    get_provider,
    list_decision_providers,
    list_llm_providers,
    list_providers,
    provider_for_route,
)
from agentqa.models.wire import ModelTransportError


def test_catalog_contains_eight_builtin_llm_and_five_builtin_decision_plus_custom() -> None:
    llm_ids = {item.provider_id for item in list_llm_providers(include_custom=False)}
    assert llm_ids == {
        "opencode_go",
        "google_gemini",
        "openai",
        "anthropic",
        "deepseek",
        "openrouter",
        "ollama",
        "commandcode",
    }
    decision_ids = {item.provider_id for item in list_decision_providers(include_custom=False)}
    assert decision_ids == {
        "opencode_zen",
        "commandcode_decision",
        "jev_direct",
        "google_gemini_decision",
        "openrouter_decision",
    }
    custom = get_provider("custom")
    assert custom.is_custom is True
    assert set(custom.roles) == {ProviderRole.LLM, ProviderRole.DECISION}
    assert set(custom.supported_drivers) == {
        WireProtocol.OPENAI_CHAT,
        WireProtocol.ANTHROPIC_MESSAGES,
        WireProtocol.GOOGLE_GEMINI,
        WireProtocol.SYSTEMONE,
    }
    assert len(list_providers(include_custom=True)) == len(PROVIDER_CATALOG) == 14


def test_decision_providers_declare_expected_decision_modes() -> None:
    assert get_provider("opencode_zen").decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert get_provider("commandcode_decision").decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert get_provider("jev_direct").decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert get_provider("google_gemini_decision").decision_mode is DecisionMode.STRUCTURED_LLM
    assert get_provider("openrouter_decision").decision_mode is DecisionMode.STRUCTURED_LLM
    assert default_decision_mode(WireProtocol.SYSTEMONE) is DecisionMode.NATIVE_SYSTEMONE
    assert default_decision_mode(WireProtocol.GOOGLE_GEMINI) is DecisionMode.STRUCTURED_LLM
    assert default_decision_mode(WireProtocol.OPENAI_CHAT) is DecisionMode.STRUCTURED_LLM


def test_legacy_routes_map_to_catalog_providers() -> None:
    assert provider_for_route(ProviderRoute.OPENCODE_GO).provider_id == "opencode_go"
    assert provider_for_route(ProviderRoute.OPENCODE_ZEN).provider_id == "opencode_zen"
    assert provider_for_route(ProviderRoute.COMMANDCODE_CHAT).provider_id == "commandcode"
    assert provider_for_route(ProviderRoute.COMMANDCODE_SYSTEMONE).provider_id == "commandcode_decision"


def test_unknown_provider_raises_not_found() -> None:
    with pytest.raises(ModelTransportError) as excinfo:
        get_provider("nonexistent_provider")
    assert excinfo.value.code is ErrorCode.NOT_FOUND
