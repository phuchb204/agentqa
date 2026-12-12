from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    GenerationImagePart,
    GenerationMessage,
    GenerationRequest,
    GenerationResult,
    GenerationTextPart,
    OutputFormat,
    ProviderRoute,
    Usage,
)
from agentqa.contracts.ports import CallLedgerPort
from agentqa.contracts.providers import AuthScheme, WireProtocol
from agentqa.contracts.values import JsonValue, SensitiveValue
from agentqa.models.drivers.base import build_auth_headers, load_verified_image, parse_response_json_object
from agentqa.models.retry import RetryController, TransportReply
from agentqa.models.usage import AttemptLedger, parse_provider_usage
from agentqa.models.wire import (
    GO_CHAT_PATH,
    ImageLoader,
    ModelTransportError,
    classify_http_status,
    parse_json_object,
)


@dataclass(frozen=True)
class OpenAIChatReply:
    raw_text: str
    structured: dict[str, JsonValue] | None
    usage: Usage | None
    model_resolved: str | None


class OpenAIChatDriver:
    driver = WireProtocol.OPENAI_CHAT

    def __init__(
        self,
        *,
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
        structured_output: bool = False,
        timeout: float = 30.0,
        extra_body: dict[str, JsonValue] | None = None,
        send_session_header: bool = False,
    ) -> None:
        normalized = base_url.rstrip("/")
        self._url = normalized if normalized.endswith(GO_CHAT_PATH) else f"{normalized}{GO_CHAT_PATH}"
        self._model = model
        self._api_key = api_key
        self._provider_id = provider_id
        self._connection_id = connection_id
        self.route = route
        self._session_id = session_id
        self._auth_scheme = auth_scheme
        self._auth_header_name = auth_header_name
        self._extra_headers = dict(extra_headers or {})
        self._client = client or httpx.AsyncClient(timeout=timeout, follow_redirects=False)
        self._retry = retry or RetryController()
        self._ledger = ledger
        self._image_loader = image_loader
        self._structured_output = structured_output
        self._extra_body = dict(extra_body or {})
        self._send_session_header = send_session_header

    async def aclose(self) -> None:
        await self._client.aclose()

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        attempt_ledger = AttemptLedger(
            purpose=request.purpose,
            route=self.route,
            requested_model=self._model,
            session_id=self._session_id,
            provider_id=self._provider_id,
            connection_id=self._connection_id,
            driver=self.driver,
        )

        def record(attempt) -> None:
            attempt_ledger.record_attempt(self._ledger, attempt)

        result = await self._retry.run(lambda attempt_no: self._attempt(request, attempt_no), record_attempt=record)
        reply = result.value
        return GenerationResult(
            route=self.route,
            provider_id=self._provider_id,
            connection_id=self._connection_id,
            driver=self.driver,
            model=self._model,
            model_resolved=reply.model_resolved,
            raw_text=reply.raw_text,
            structured=reply.structured,
            usage=reply.usage,
        )

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[OpenAIChatReply]:
        body = self._build_body(request)
        headers = self._headers()
        try:
            response = await self._client.post(self._url, json=body, headers=headers)
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "OpenAI Chat request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "OpenAI Chat transport lỗi", retryable=True
            ) from error
        if response.status_code >= 300:
            raise classify_http_status(response.status_code, headers=response.headers)
        payload = parse_response_json_object(response, driver_label="OpenAI Chat")
        usage = parse_provider_usage(payload.get("usage"))
        model_resolved = payload.get("model") if isinstance(payload.get("model"), str) else None
        content = _message_content(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = OpenAIChatReply(raw_text=content, structured=structured, usage=usage, model_resolved=model_resolved)
        return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

    def _headers(self) -> dict[str, str]:
        extra = dict(self._extra_headers)
        if self._send_session_header and self._session_id:
            extra["x-opencode-session"] = self._session_id
        return build_auth_headers(
            self._api_key,
            auth_scheme=self._auth_scheme,
            auth_header_name=self._auth_header_name,
            extra_headers=extra,
        )

    def _build_body(self, request: GenerationRequest) -> dict[str, JsonValue]:
        body: dict[str, JsonValue] = dict(self._extra_body)
        body["model"] = self._model
        body["messages"] = [self._wire_message(message) for message in request.messages]
        if request.max_output_tokens is not None:
            body["max_tokens"] = request.max_output_tokens
        if request.output_format == OutputFormat.JSON_OBJECT and self._structured_output:
            body["response_format"] = {"type": "json_object"}
        return body

    def _wire_message(self, message: GenerationMessage) -> dict[str, JsonValue]:
        text_parts = [part.text for part in message.parts if isinstance(part, GenerationTextPart)]
        image_parts = [part for part in message.parts if isinstance(part, GenerationImagePart)]
        if not image_parts:
            return {"role": message.role.value, "content": "\n".join(text_parts)}
        content: list[JsonValue] = [{"type": "text", "text": "\n".join(text_parts)}]
        for part in image_parts:
            payload, encoded = load_verified_image(part, self._image_loader)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{payload.media_type};base64,{encoded}"},
                }
            )
        return {"role": message.role.value, "content": content}


def _message_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat response thiếu choices")
    first = choices[0]
    if not isinstance(first, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat choice không hợp lệ")
    message = first.get("message")
    if not isinstance(message, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat choice thiếu message")
    content = message.get("content")
    if not isinstance(content, str):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat message content phải là chuỗi")
    return content
