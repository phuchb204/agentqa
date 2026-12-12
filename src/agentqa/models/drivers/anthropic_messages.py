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

ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_ANTHROPIC_MAX_TOKENS = 4096
StreamDeltaCallback = Callable[[str, str], Awaitable[None] | None]


@dataclass(frozen=True)
class AnthropicReply:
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
        timeout: float = 120.0,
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

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[AnthropicReply]:
        _ = attempt_no
        body = self._build_body(request, stream=False)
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
            raise classify_http_status(response.status_code, headers=response.headers, body_text=response.text)
        payload = parse_response_json_object(response, driver_label="Anthropic Messages")
        usage = parse_provider_usage(payload.get("usage"))
        model_resolved = payload.get("model") if isinstance(payload.get("model"), str) else None
        content, reasoning_text, tool_calls = _extract_parts(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = AnthropicReply(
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
    ) -> TransportReply[AnthropicReply]:
        _ = attempt_no
        body = self._build_body(request, stream=True)
        headers = self._headers()
        headers["accept"] = "text/event-stream"
        text_chunks: list[str] = []
        thinking_chunks: list[str] = []
        tool_acc: dict[int, dict[str, str]] = {}
        usage: Usage | None = None
        model_resolved: str | None = None

        try:
            async with self._client.stream("POST", self._url, json=body, headers=headers) as response:
                if response.status_code >= 300:
                    raw_err = (await response.aread()).decode("utf-8", errors="replace")
                    raise classify_http_status(response.status_code, headers=response.headers, body_text=raw_err)
                content_type = (response.headers.get("content-type") or "").lower()
                if "text/event-stream" not in content_type:
                    raw_body = (await response.aread()).decode("utf-8", errors="replace")
                    payload = parse_json_object(raw_body)
                    usage = parse_provider_usage(payload.get("usage"))
                    model_resolved = payload.get("model") if isinstance(payload.get("model"), str) else None
                    content, reasoning_text, tool_calls = _extract_parts(payload)
                    if reasoning_text:
                        await _emit_delta(on_delta, "reasoning", reasoning_text)
                    if content and not tool_calls:
                        await _emit_delta(on_delta, "text", content)
                    structured = (
                        parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
                    )
                    reply = AnthropicReply(
                        raw_text=content,
                        reasoning_text=reasoning_text,
                        structured=structured,
                        usage=usage,
                        model_resolved=model_resolved,
                        tool_calls=tuple(tool_calls),
                    )
                    return TransportReply(value=reply, usage=usage, resolved_model=model_resolved)

                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str:
                        continue
                    try:
                        event = json.loads(data_str)
                    except ValueError:
                        continue
                    if not isinstance(event, dict):
                        continue
                    ev_type = event.get("type")
                    if ev_type == "message_start":
                        msg = event.get("message")
                        if isinstance(msg, dict):
                            if isinstance(msg.get("model"), str):
                                model_resolved = msg["model"]
                            if msg.get("usage") is not None:
                                usage = parse_provider_usage(msg.get("usage")) or usage
                    elif ev_type == "content_block_start":
                        idx = int(event.get("index", 0))
                        block = event.get("content_block")
                        if isinstance(block, dict) and block.get("type") == "tool_use":
                            tool_acc[idx] = {
                                "id": str(block.get("id") or f"tc-{uuid4().hex[:8]}"),
                                "name": str(block.get("name") or ""),
                                "arguments": "",
                            }
                    elif ev_type == "content_block_delta":
                        idx = int(event.get("index", 0))
                        delta = event.get("delta")
                        if not isinstance(delta, dict):
                            continue
                        d_type = delta.get("type")
                        if d_type == "thinking_delta" and isinstance(delta.get("thinking"), str):
                            thinking_chunks.append(delta["thinking"])
                            await _emit_delta(on_delta, "reasoning", delta["thinking"])
                        elif d_type == "text_delta" and isinstance(delta.get("text"), str):
                            text_chunks.append(delta["text"])
                            await _emit_delta(on_delta, "text", delta["text"])
                        elif d_type == "input_json_delta" and isinstance(delta.get("partial_json"), str):
                            entry = tool_acc.get(idx)
                            if entry is not None:
                                entry["arguments"] += delta["partial_json"]
                    elif ev_type == "message_delta" and event.get("usage") is not None:
                        parsed_usage = parse_provider_usage(event.get("usage"))
                        if parsed_usage is not None:
                            usage = Usage(
                                input_tokens=parsed_usage.input_tokens
                                if parsed_usage.input_tokens is not None
                                else (usage.input_tokens if usage else None),
                                output_tokens=parsed_usage.output_tokens
                                if parsed_usage.output_tokens is not None
                                else (usage.output_tokens if usage else None),
                                cached_tokens=parsed_usage.cached_tokens
                                if parsed_usage.cached_tokens is not None
                                else (usage.cached_tokens if usage else None),
                            )
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Anthropic Messages request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Anthropic Messages transport lỗi", retryable=True
            ) from error

        tool_calls: list[ToolCallSpec] = []
        for _, item in sorted(tool_acc.items()):
            if not item["name"].strip():
                continue
            parsed_args: dict[str, JsonValue] = {}
            if item["arguments"].strip():
                try:
                    loaded = json.loads(item["arguments"])
                    if isinstance(loaded, dict):
                        parsed_args = loaded
                except ValueError:
                    parsed_args = {"raw": item["arguments"]}
            tool_calls.append(ToolCallSpec(call_id=item["id"], name=item["name"], arguments=parsed_args))

        reasoning_text = "".join(thinking_chunks).strip() or None
        content = "".join(text_chunks).strip()
        structured = parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
        reply = AnthropicReply(
            raw_text=content,
            reasoning_text=reasoning_text,
            structured=structured,
            usage=usage,
            model_resolved=model_resolved,
            tool_calls=tuple(tool_calls),
        )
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

    def _build_body(self, request: GenerationRequest, *, stream: bool = False) -> dict[str, JsonValue]:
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
        if stream:
            body["stream"] = True
        max_tokens = request.max_output_tokens or DEFAULT_ANTHROPIC_MAX_TOKENS
        variant = (request.reasoning_variant or "").strip().lower()
        if variant and variant != "default":
            budget_map = {
                "minimal": 2048,
                "low": 4096,
                "medium": 10000,
                "high": 16000,
                "xhigh": 24000,
                "max": 32000,
            }
            budget = budget_map.get(variant, 10000)
            body["thinking"] = {"type": "enabled", "budget_tokens": budget}
            if max_tokens <= budget:
                max_tokens = budget + 4096
        body["max_tokens"] = max_tokens
        if system_texts:
            body["system"] = "\n".join(system_texts)
        if request.tools:
            body["tools"] = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.parameters or {"type": "object", "properties": {}},
                }
                for tool in request.tools
            ]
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


def _extract_parts(payload: dict[str, Any]) -> tuple[str, str | None, list[ToolCallSpec]]:
    content = payload.get("content")
    if not isinstance(content, list) or not content:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Anthropic response thiếu content")
    texts: list[str] = []
    thoughts: list[str] = []
    tool_calls: list[ToolCallSpec] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        block_type = block.get("type")
        if block_type == "text" and isinstance(block.get("text"), str):
            texts.append(block["text"])
        elif block_type == "thinking" and isinstance(block.get("thinking"), str) and block["thinking"].strip():
            thoughts.append(block["thinking"].strip())
        elif block_type == "tool_use" and isinstance(block.get("name"), str) and block["name"].strip():
            raw_input = block.get("input")
            tool_calls.append(
                ToolCallSpec(
                    call_id=str(block.get("id") or f"tc-{uuid4().hex[:8]}"),
                    name=block["name"].strip(),
                    arguments=raw_input if isinstance(raw_input, dict) else {},
                )
            )
    if not texts and not tool_calls:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Anthropic content không chứa text")
    reasoning_text = "\n\n".join(thoughts) if thoughts else None
    return "".join(texts), reasoning_text, tool_calls
