from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID, uuid4

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import ProviderRoute
from agentqa.contracts.ports import CallLedgerPort, DecisionModelPort, GenerativeModelPort
from agentqa.contracts.providers import (
    AuthScheme,
    DecisionMode,
    ProviderConnectionSpec,
    WireProtocol,
)
from agentqa.contracts.values import JsonValue, SensitiveValue
from agentqa.models.catalog import default_decision_mode
from agentqa.models.drivers import (
    AnthropicMessagesDriver,
    GoogleDecisionsDriver,
    GoogleGeminiDriver,
    OpenAIChatDriver,
    SystemOneDriver,
    is_google_native_decision_model,
)
from agentqa.models.retry import RetryController
from agentqa.models.structured_decision import StructuredDecisionAdapter
from agentqa.models.wire import ImageLoader, ModelTransportError


def create_generative_model(
    *,
    driver: WireProtocol,
    base_url: str,
    model: str,
    api_key: SensitiveValue,
    provider_id: str = "custom",
    connection_id: UUID | None = None,
    route: ProviderRoute | None = None,
    session_id: str | None = None,
    auth_scheme: AuthScheme = AuthScheme.BEARER,
    auth_header_name: str | None = None,
    extra_headers: Mapping[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
    retry: RetryController | None = None,
    ledger: CallLedgerPort | None = None,
    image_loader: ImageLoader | None = None,
    structured_output: bool = True,
    timeout: float = 120.0,
    extra_body: dict[str, JsonValue] | None = None,
    send_session_header: bool = False,
) -> GenerativeModelPort:
    if driver is WireProtocol.OPENAI_CHAT:
        effective_session_id = session_id
        if provider_id == "opencode_go" and not effective_session_id:
            effective_session_id = f"agentqa-{uuid4().hex}"
        return OpenAIChatDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=provider_id,
            connection_id=connection_id,
            route=route,
            session_id=effective_session_id,
            auth_scheme=auth_scheme,
            auth_header_name=auth_header_name,
            extra_headers=extra_headers,
            client=client,
            retry=retry,
            ledger=ledger,
            image_loader=image_loader,
            structured_output=structured_output,
            timeout=timeout,
            extra_body=extra_body,
            send_session_header=send_session_header or provider_id == "opencode_go",
        )
    if driver is WireProtocol.GOOGLE_GEMINI:
        return GoogleGeminiDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=provider_id,
            connection_id=connection_id,
            route=route,
            auth_scheme=auth_scheme,
            auth_header_name=auth_header_name,
            extra_headers=extra_headers,
            client=client,
            retry=retry,
            ledger=ledger,
            image_loader=image_loader,
            structured_output=structured_output,
            timeout=timeout,
            extra_body=extra_body,
        )
    if driver is WireProtocol.ANTHROPIC_MESSAGES:
        return AnthropicMessagesDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=provider_id,
            connection_id=connection_id,
            route=route,
            auth_scheme=auth_scheme,
            auth_header_name=auth_header_name,
            extra_headers=extra_headers,
            client=client,
            retry=retry,
            ledger=ledger,
            image_loader=image_loader,
            timeout=timeout,
            extra_body=extra_body,
        )
    raise ModelTransportError(
        ErrorCode.CAPABILITY_MISMATCH,
        f"Wire driver '{driver.value}' không hỗ trợ vai trò LLM",
    )


def create_decision_model(
    *,
    driver: WireProtocol,
    base_url: str,
    model: str,
    api_key: SensitiveValue,
    provider_id: str = "custom",
    connection_id: UUID | None = None,
    route: ProviderRoute | None = None,
    decision_mode: DecisionMode | None = None,
    auth_scheme: AuthScheme = AuthScheme.BEARER,
    auth_header_name: str | None = None,
    extra_headers: Mapping[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
    retry: RetryController | None = None,
    ledger: CallLedgerPort | None = None,
    timeout: float = 60.0,
    max_schema_retries: int = 1,
) -> DecisionModelPort:
    if driver is WireProtocol.GOOGLE_GEMINI and is_google_native_decision_model(model):
        return GoogleDecisionsDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=provider_id,
            connection_id=connection_id,
            route=route,
            auth_scheme=auth_scheme,
            auth_header_name=auth_header_name,
            extra_headers=extra_headers,
            client=client,
            retry=retry,
            ledger=ledger,
            timeout=timeout,
        )
    expected_mode = default_decision_mode(driver)
    if decision_mode is not None and decision_mode is not expected_mode:
        raise ModelTransportError(
            ErrorCode.CAPABILITY_MISMATCH,
            (
                f"Wire driver '{driver.value}' yêu cầu decision_mode='{expected_mode.value}', "
                f"không phải '{decision_mode.value}'"
            ),
        )
    if driver is WireProtocol.SYSTEMONE:
        return SystemOneDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=provider_id,
            connection_id=connection_id,
            route=route,
            auth_scheme=auth_scheme,
            auth_header_name=auth_header_name,
            extra_headers=extra_headers,
            client=client,
            retry=retry,
            ledger=ledger,
            timeout=timeout,
        )
    generative = create_generative_model(
        driver=driver,
        base_url=base_url,
        model=model,
        api_key=api_key,
        provider_id=provider_id,
        connection_id=connection_id,
        route=route,
        auth_scheme=auth_scheme,
        auth_header_name=auth_header_name,
        extra_headers=extra_headers,
        client=client,
        retry=retry,
        ledger=ledger,
        structured_output=True,
        timeout=timeout,
    )
    return StructuredDecisionAdapter(
        generative,
        model=model,
        provider_id=provider_id,
        connection_id=connection_id,
        route=route,
        max_schema_retries=max_schema_retries,
    )


def create_generative_from_connection(
    connection: ProviderConnectionSpec,
    *,
    api_key: SensitiveValue,
    model_id: str | None = None,
    extra_headers: Mapping[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
    retry: RetryController | None = None,
    ledger: CallLedgerPort | None = None,
    image_loader: ImageLoader | None = None,
    session_id: str | None = None,
) -> GenerativeModelPort:
    resolved_model = model_id or connection.default_model
    if not resolved_model:
        raise ModelTransportError(ErrorCode.INPUT_INVALID, "Connection chưa chọn model mặc định cho LLM")
    return create_generative_model(
        driver=connection.driver,
        base_url=connection.base_url,
        model=resolved_model,
        api_key=api_key,
        provider_id=connection.provider_id,
        connection_id=connection.connection_id,
        auth_scheme=connection.auth_scheme,
        auth_header_name=connection.auth_header_name,
        extra_headers=extra_headers,
        client=client,
        retry=retry,
        ledger=ledger,
        image_loader=image_loader,
        session_id=session_id,
    )


def create_decision_from_connection(
    connection: ProviderConnectionSpec,
    *,
    api_key: SensitiveValue,
    model_id: str | None = None,
    extra_headers: Mapping[str, str] | None = None,
    client: httpx.AsyncClient | None = None,
    retry: RetryController | None = None,
    ledger: CallLedgerPort | None = None,
) -> DecisionModelPort:
    resolved_model = model_id or connection.default_model
    if not resolved_model:
        raise ModelTransportError(ErrorCode.INPUT_INVALID, "Connection chưa chọn model mặc định cho Decision")
    return create_decision_model(
        driver=connection.driver,
        base_url=connection.base_url,
        model=resolved_model,
        api_key=api_key,
        provider_id=connection.provider_id,
        connection_id=connection.connection_id,
        decision_mode=connection.decision_mode,
        auth_scheme=connection.auth_scheme,
        auth_header_name=connection.auth_header_name,
        extra_headers=extra_headers,
        client=client,
        retry=retry,
        ledger=ledger,
    )
