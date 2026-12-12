from __future__ import annotations

import inspect
import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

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
    ToolCallSpec,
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

StreamDeltaCallback = Callable[[str, str], Awaitable[None] | None]


@dataclass(frozen=True)
class GeminiReply:
    raw_text: str
    reasoning_text: str | None
    structured: dict[str, JsonValue] | None
    usage: Usage | None
    model_resolved: str | None
    tool_calls: tuple[ToolCallSpec, ...] = field(default_factory=tuple)


async def _emit_delta(callback: StreamDeltaCallback | None, kind: str, delta: str) -> None:
    if callback is None or not delta:
        return
    result = callback(kind, delta)
    if inspect.isawaitable(result):
        await result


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
        timeout: float = 120.0,
        extra_body: dict[str, JsonValue] | None = None,
    ) -> None:
        normalized = base_url.rstrip("/")
        model_path = model if model.startswith("models/") else f"models/{model}"
        self._url = f"{normalized}/{model_path}:generateContent"
        self._stream_url = f"{normalized}/{model_path}:streamGenerateContent?alt=sse"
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
        return await self._run_with_ledger(request, stream=False, on_delta=None)

    async def generate_stream(
        self,
        request: GenerationRequest,
        *,
        on_delta: StreamDeltaCallback | None = None,
    ) -> GenerationResult:
        return await self._run_with_ledger(request, stream=True, on_delta=on_delta)

    async def _run_with_ledger(
        self,
        request: GenerationRequest,
        *,
        stream: bool,
        on_delta: StreamDeltaCallback | None,
    ) -> GenerationResult:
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

        if stream:
            result = await self._retry.run(
                lambda attempt_no: self._attempt_stream(request, attempt_no, on_delta),
                record_attempt=record,
            )
        else:
            result = await self._retry.run(
                lambda attempt_no: self._attempt(request, attempt_no),
                record_attempt=record,
            )
        reply = result.value
        return GenerationResult(
            route=self.route,
            provider_id=self._provider_id,
            connection_id=self._connection_id,
            driver=self.driver,
            model=self._model,
            model_resolved=reply.model_resolved,
            raw_text=reply.raw_text,
            reasoning_text=reply.reasoning_text,
            structured=reply.structured,
            tool_calls=list(reply.tool_calls),
            usage=reply.usage,
        )

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[GeminiReply]:
        _ = attempt_no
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
            raise classify_http_status(response.status_code, headers=response.headers, body_text=response.text)
        payload = parse_response_json_object(response, driver_label="Google Gemini")
        usage = parse_provider_usage(payload.get("usageMetadata"))
        model_resolved = payload.get("modelVersion") if isinstance(payload.get("modelVersion"), str) else None
        content, reasoning_text, tool_calls = _extract_parts(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = GeminiReply(
            raw_text=content,
            reasoning_text=reasoning_text,
            structured=structured,
            usage=usage,
            model_resolved=model_resolved,
            tool_calls=tuple(tool_calls),
        )
        return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

    async def _attempt_stream(
        self,
        request: GenerationRequest,
        attempt_no: int,
        on_delta: StreamDeltaCallback | None,
    ) -> TransportReply[GeminiReply]:
        _ = attempt_no
        body = self._build_body(request)
        headers = self._headers()
        headers["accept"] = "text/event-stream"
        text_chunks: list[str] = []
        thought_chunks: list[str] = []
        tool_calls: list[ToolCallSpec] = []
        usage: Usage | None = None
        model_resolved: str | None = None

        try:
            async with self._client.stream("POST", self._stream_url, json=body, headers=headers) as response:
                if response.status_code >= 300:
                    raw_err = (await response.aread()).decode("utf-8", errors="replace")
                    raise classify_http_status(response.status_code, headers=response.headers, body_text=raw_err)
                content_type = (response.headers.get("content-type") or "").lower()
                if "text/event-stream" not in content_type:
                    raw_body = (await response.aread()).decode("utf-8", errors="replace")
                    payload = parse_json_object(raw_body)
                    usage = parse_provider_usage(payload.get("usageMetadata"))
                    model_resolved = (
                        payload.get("modelVersion") if isinstance(payload.get("modelVersion"), str) else None
                    )
                    content, reasoning_text, parsed_tcs = _extract_parts(payload)
                    if reasoning_text:
                        await _emit_delta(on_delta, "reasoning", reasoning_text)
                    if content and not parsed_tcs:
                        await _emit_delta(on_delta, "text", content)
                    structured = (
                        parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
                    )
                    reply = GeminiReply(
                        raw_text=content,
                        reasoning_text=reasoning_text,
                        structured=structured,
                        usage=usage,
                        model_resolved=model_resolved,
                        tool_calls=tuple(parsed_tcs),
                    )
                    return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(data_str)
                    except ValueError:
                        continue
                    if not isinstance(chunk, dict):
                        continue
                    if isinstance(chunk.get("modelVersion"), str):
                        model_resolved = chunk["modelVersion"]
                    if chunk.get("usageMetadata") is not None:
                        parsed_usage = parse_provider_usage(chunk.get("usageMetadata"))
                        if parsed_usage is not None:
                            usage = parsed_usage
                    candidates = chunk.get("candidates")
                    if not isinstance(candidates, list) or not candidates:
                        continue
                    first = candidates[0]
                    if not isinstance(first, dict):
                        continue
                    content_obj = first.get("content")
                    if not isinstance(content_obj, dict):
                        continue
                    parts = content_obj.get("parts")
                    if not isinstance(parts, list):
                        continue
                    for part in parts:
                        if not isinstance(part, dict):
                            continue
                        if isinstance(part.get("text"), str) and part["text"]:
                            if part.get("thought") is True:
                                thought_chunks.append(part["text"])
                                await _emit_delta(on_delta, "reasoning", part["text"])
                            else:
                                text_chunks.append(part["text"])
                                await _emit_delta(on_delta, "text", part["text"])
                        elif isinstance(part.get("functionCall"), dict):
                            fc = part["functionCall"]
                            name = str(fc.get("name") or "").strip()
                            if name:
                                raw_args = fc.get("args")
                                tool_calls.append(
                                    ToolCallSpec(
                                        call_id=f"tc-{uuid4().hex[:8]}",
                                        name=name,
                                        arguments=raw_args if isinstance(raw_args, dict) else {},
                                    )
                                )
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Gemini request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Gemini transport lỗi", retryable=True
            ) from error

        reasoning_text = "".join(thought_chunks).strip() or None
        content = "".join(text_chunks).strip()
        if not content and not tool_calls and reasoning_text:
            content = reasoning_text
        structured = parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
        reply = GeminiReply(
            raw_text=content,
            reasoning_text=reasoning_text,
            structured=structured,
            usage=usage,
            model_resolved=model_resolved,
            tool_calls=tuple(tool_calls),
        )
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
        if request.tools:
            body["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": tool.parameters or {"type": "object", "properties": {}},
                        }
                        for tool in request.tools
                    ]
                }
            ]
        gen_config: dict[str, JsonValue] = {}
        if request.max_output_tokens is not None:
            gen_config["maxOutputTokens"] = request.max_output_tokens
        if request.output_format == OutputFormat.JSON_OBJECT and self._structured_output:
            gen_config["responseMimeType"] = "application/json"
        variant = (request.reasoning_variant or "").strip().lower()
        if variant and variant != "default":
            budget_map = {
                "none": 0,
                "minimal": 1024,
                "low": 2048,
                "medium": 8192,
                "high": 16384,
                "xhigh": 20480,
                "max": 24576,
            }
            budget = budget_map.get(variant, 8192)
            thinking_cfg: dict[str, JsonValue] = {"thinkingBudget": budget}
            if budget > 0:
                thinking_cfg["includeThoughts"] = True
            gen_config["thinkingConfig"] = thinking_cfg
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


def _extract_parts(payload: dict[str, Any]) -> tuple[str, str | None, list[ToolCallSpec]]:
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
    texts: list[str] = []
    thoughts: list[str] = []
    tool_calls: list[ToolCallSpec] = []
    for part in parts:
        if not isinstance(part, dict):
            continue
        if isinstance(part.get("text"), str):
            if part.get("thought") is True:
                if part["text"].strip():
                    thoughts.append(part["text"].strip())
            else:
                texts.append(part["text"])
        elif isinstance(part.get("functionCall"), dict):
            fc = part["functionCall"]
            name = str(fc.get("name") or "").strip()
            if name:
                raw_args = fc.get("args")
                tool_calls.append(
                    ToolCallSpec(
                        call_id=f"tc-{uuid4().hex[:8]}",
                        name=name,
                        arguments=raw_args if isinstance(raw_args, dict) else {},
                    )
                )
    if not texts and not thoughts and not tool_calls:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Gemini parts không chứa text")
    reasoning_text = "\n\n".join(thoughts) if thoughts else None
    final_text = "".join(texts) if texts else ("" if tool_calls else (reasoning_text or ""))
    return final_text, reasoning_text, tool_calls
