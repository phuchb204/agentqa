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


@dataclass(frozen=True)
class GeminiReply:
    raw_text: str
    structured: dict[str, JsonValue] | None
    usage: Usage | None
    model_resolved: str | None


class GoogleGeminiDriver:
    driver = WireProtocol.GOOGLE_GEMINI

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SensitiveValue,
        provider_id: str = "google_gemini",
        connection_id: UUID | None = None,
        route: ProviderRoute | None = None,
        auth_scheme: AuthScheme = AuthScheme.GOOGLE_API_KEY,
        auth_header_name: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
        retry: RetryController | None = None,
        ledger: CallLedgerPort | None = None,
        image_loader: ImageLoader | None = None,
        structured_output: bool = True,
        timeout: float = 30.0,
        extra_body: dict[str, JsonValue] | None = None,
    ) -> None:
        normalized = base_url.rstrip("/")
        model_path = model if model.startswith("models/") else f"models/{model}"
        self._url = f"{normalized}/{model_path}:generateContent"
        self._model = model
        self._api_key = api_key
        self._provider_id = provider_id
        self._connection_id = connection_id
        self.route = route
        self._auth_scheme = auth_scheme
        self._auth_header_name = auth_header_name
        self._extra_headers = dict(extra_headers or {})
        self._client = client or httpx.AsyncClient(timeout=timeout, follow_redirects=False)
        self._retry = retry or RetryController()
        self._ledger = ledger
        self._image_loader = image_loader
        self._structured_output = structured_output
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

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[GeminiReply]:
        body = self._build_body(request)
        headers = self._headers()
        try:
            response = await self._client.post(self._url, json=body, headers=headers)
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Gemini request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Gemini transport lỗi", retryable=True
            ) from error
        if response.status_code >= 300:
            raise classify_http_status(response.status_code, headers=response.headers)
        payload = parse_response_json_object(response, driver_label="Google Gemini")
        usage = parse_provider_usage(payload.get("usageMetadata"))
        model_resolved = payload.get("modelVersion") if isinstance(payload.get("modelVersion"), str) else None
        content = _extract_text(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = GeminiReply(raw_text=content, structured=structured, usage=usage, model_resolved=model_resolved)
        return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

    def _headers(self) -> dict[str, str]:
        return build_auth_headers(
            self._api_key,
            auth_scheme=self._auth_scheme,
            auth_header_name=self._auth_header_name,
            extra_headers=self._extra_headers,
        )

    def _build_body(self, request: GenerationRequest) -> dict[str, JsonValue]:
        body: dict[str, JsonValue] = dict(self._extra_body)
        system_texts: list[str] = []
        contents: list[JsonValue] = []
        for message in request.messages:
            if message.role is GenerationMessageRole.SYSTEM:
                for part in message.parts:
                    if isinstance(part, GenerationTextPart):
                        system_texts.append(part.text)
                continue
            contents.append(self._wire_message(message))
        if system_texts:
            body["systemInstruction"] = {"parts": [{"text": "\n".join(system_texts)}]}
        body["contents"] = contents
        gen_config: dict[str, JsonValue] = {}
        if request.max_output_tokens is not None:
            gen_config["maxOutputTokens"] = request.max_output_tokens
        if request.output_format == OutputFormat.JSON_OBJECT and self._structured_output:
            gen_config["responseMimeType"] = "application/json"
        if gen_config:
            body["generationConfig"] = gen_config
        return body

    def _wire_message(self, message: GenerationMessage) -> dict[str, JsonValue]:
        role = "model" if message.role is GenerationMessageRole.ASSISTANT else "user"
        parts: list[JsonValue] = []
        for part in message.parts:
            if isinstance(part, GenerationTextPart):
                parts.append({"text": part.text})
            elif isinstance(part, GenerationImagePart):
                payload, encoded = load_verified_image(part, self._image_loader)
                parts.append({"inlineData": {"mimeType": payload.media_type, "data": encoded}})
        return {"role": role, "parts": parts}


def _extract_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini response thiếu candidates")
    first = candidates[0]
    if not isinstance(first, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini candidate không hợp lệ")
    content = first.get("content")
    if not isinstance(content, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini candidate thiếu content")
    parts = content.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini content thiếu parts")
    texts = [part["text"] for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)]
    if not texts:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini parts không chứa text")
    return "".join(texts)
