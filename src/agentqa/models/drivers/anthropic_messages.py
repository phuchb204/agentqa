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
    GenerationMessageRole,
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
    ImageLoader,
    ModelTransportError,
    classify_http_status,
    parse_json_object,
)

ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_ANTHROPIC_MAX_TOKENS = 4096


@dataclass(frozen=True)
class AnthropicReply:
    raw_text: str
    structured: dict[str, JsonValue] | None
    usage: Usage | None
    model_resolved: str | None


class AnthropicMessagesDriver:
    driver = WireProtocol.ANTHROPIC_MESSAGES

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SensitiveValue,
        provider_id: str = "custom",
        connection_id: UUID | None = None,
        route: ProviderRoute | None = None,
        auth_scheme: AuthScheme = AuthScheme.ANTHROPIC_API_KEY,
        auth_header_name: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        anthropic_version: str = ANTHROPIC_VERSION,
        client: httpx.AsyncClient | None = None,
        retry: RetryController | None = None,
        ledger: CallLedgerPort | None = None,
        image_loader: ImageLoader | None = None,
        timeout: float = 30.0,
        extra_body: dict[str, JsonValue] | None = None,
    ) -> None:
        normalized = base_url.rstrip("/")
        if normalized.endswith("/messages"):
            self._url = normalized
        elif normalized.endswith("/v1"):
            self._url = f"{normalized}/messages"
        else:
            self._url = f"{normalized}/v1/messages"
        self._model = model
        self._api_key = api_key
        self._provider_id = provider_id
        self._connection_id = connection_id
        self.route = route
        self._auth_scheme = auth_scheme
        self._auth_header_name = auth_header_name
        self._extra_headers = dict(extra_headers or {})
        self._anthropic_version = anthropic_version
        self._client = client or httpx.AsyncClient(timeout=timeout, follow_redirects=False)
        self._retry = retry or RetryController()
        self._ledger = ledger
        self._image_loader = image_loader
        self._extra_body = dict(extra_body or {})

    async def aclose(self) -> None:
        await self._client.aclose()

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        attempt_ledger = AttemptLedger(
            purpose=request.purpose,
            route=self.route,
            requested_model=self._model,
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

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[AnthropicReply]:
        body = self._build_body(request)
        headers = self._headers()
        try:
            response = await self._client.post(self._url, json=body, headers=headers)
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Anthropic Messages request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Anthropic Messages transport lỗi", retryable=True
            ) from error
        if response.status_code >= 300:
            raise classify_http_status(response.status_code, headers=response.headers)
        payload = parse_response_json_object(response, driver_label="Anthropic Messages")
        usage = parse_provider_usage(payload.get("usage"))
        model_resolved = payload.get("model") if isinstance(payload.get("model"), str) else None
        content = _extract_text(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = AnthropicReply(raw_text=content, structured=structured, usage=usage, model_resolved=model_resolved)
        return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

    def _headers(self) -> dict[str, str]:
        extra = dict(self._extra_headers)
        extra.setdefault("anthropic-version", self._anthropic_version)
        return build_auth_headers(
            self._api_key,
            auth_scheme=self._auth_scheme,
            auth_header_name=self._auth_header_name,
            extra_headers=extra,
        )

    def _build_body(self, request: GenerationRequest) -> dict[str, JsonValue]:
        body: dict[str, JsonValue] = dict(self._extra_body)
        system_texts: list[str] = []
        messages: list[JsonValue] = []
        for message in request.messages:
            if message.role is GenerationMessageRole.SYSTEM:
                for part in message.parts:
                    if isinstance(part, GenerationTextPart):
                        system_texts.append(part.text)
                continue
            messages.append(self._wire_message(message))
        body["model"] = self._model
        body["max_tokens"] = request.max_output_tokens or DEFAULT_ANTHROPIC_MAX_TOKENS
        if system_texts:
            body["system"] = "\n".join(system_texts)
        body["messages"] = messages
        return body

    def _wire_message(self, message: GenerationMessage) -> dict[str, JsonValue]:
        text_parts = [part.text for part in message.parts if isinstance(part, GenerationTextPart)]
        image_parts = [part for part in message.parts if isinstance(part, GenerationImagePart)]
        if not image_parts:
            return {"role": message.role.value, "content": "\n".join(text_parts)}
        blocks: list[JsonValue] = []
        if text_parts:
            blocks.append({"type": "text", "text": "\n".join(text_parts)})
        for part in image_parts:
            payload, encoded = load_verified_image(part, self._image_loader)
            blocks.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": payload.media_type,
                        "data": encoded,
                    },
                }
            )
        return {"role": message.role.value, "content": blocks}


def _extract_text(payload: dict[str, Any]) -> str:
    content = payload.get("content")
    if not isinstance(content, list) or not content:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Anthropic response thiếu content")
    texts = [
        block["text"]
        for block in content
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
    ]
    if not texts:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Anthropic content không chứa text")
    return "".join(texts)
