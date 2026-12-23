from __future__ import annotations

import inspect
import json
import re
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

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
    GO_CHAT_PATH,
    ImageLoader,
    ModelTransportError,
    classify_http_status,
    parse_json_object,
)

THINK_TAG_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL)
StreamDeltaCallback = Callable[[str, str], Awaitable[None] | None]


@dataclass(frozen=True)
class OpenAIChatReply:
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


def _parse_tool_arguments(raw_args: Any) -> dict[str, JsonValue]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str) and raw_args.strip():
        try:
            parsed = json.loads(raw_args)
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            pass
    raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Tham số công cụ phải là một đối tượng JSON")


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
        timeout: float = 120.0,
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
        self._send_session_header = send_session_header
        self._session_id = session_id or (f"ses_{uuid4().hex}" if send_session_header else None)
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
            session_id=self._session_id,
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

    async def _attempt(self, request: GenerationRequest, attempt_no: int) -> TransportReply[OpenAIChatReply]:
        _ = attempt_no
        body = self._build_body(request, stream=False)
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
            raise classify_http_status(response.status_code, headers=response.headers, body_text=response.text)
        payload = parse_response_json_object(response, driver_label="OpenAI Chat")
        usage = parse_provider_usage(payload.get("usage"))
        model_resolved = payload.get("model") if isinstance(payload.get("model"), str) else None
        content, reasoning_text, tool_calls = _extract_message_parts(payload)
        structured = None
        if request.output_format == OutputFormat.JSON_OBJECT:
            structured = parse_json_object(content)
        reply = OpenAIChatReply(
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
    ) -> TransportReply[OpenAIChatReply]:
        _ = attempt_no
        body = self._build_body(request, stream=True)
        headers = self._headers()
        headers["accept"] = "text/event-stream"
        content_chunks: list[str] = []
        reasoning_chunks: list[str] = []
        tool_acc: dict[int, dict[str, str]] = {}
        usage: Usage | None = None
        model_resolved: str | None = None
        finished = False
        in_think_tag = False
        pending_tag_buf = ""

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
                    content, reasoning_text, tool_calls = _extract_message_parts(payload)
                    if reasoning_text:
                        await _emit_delta(on_delta, "reasoning", reasoning_text)
                    if content and not tool_calls:
                        await _emit_delta(on_delta, "text", content)
                    structured = (
                        parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
                    )
                    reply = OpenAIChatReply(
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
                    if data_str == "[DONE]":
                        finished = True
                        break
                    if not data_str:
                        continue
                    try:
                        chunk = json.loads(data_str)
                    except ValueError:
                        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Sự kiện Chat không hợp lệ") from None
                    if not isinstance(chunk, dict) or chunk.get("error"):
                        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Nhà cung cấp báo lỗi trong luồng Chat")
                    if isinstance(chunk.get("model"), str):
                        model_resolved = chunk["model"]
                    if chunk.get("usage") is not None:
                        parsed_usage = parse_provider_usage(chunk.get("usage"))
                        if parsed_usage is not None:
                            usage = parsed_usage
                    choices = chunk.get("choices")
                    if not isinstance(choices, list) or not choices:
                        continue
                    first = choices[0]
                    if not isinstance(first, dict):
                        continue
                    if first.get("finish_reason") in ("stop", "tool_calls"):
                        finished = True
                    elif first.get("finish_reason"):
                        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Mô hình dừng trước khi hoàn tất")
                    delta = first.get("delta")
                    if not isinstance(delta, dict):
                        continue

                    r_piece = delta.get("reasoning_content")
                    if not isinstance(r_piece, str) or not r_piece:
                        r_piece = delta.get("reasoning")
                    if isinstance(r_piece, str) and r_piece:
                        reasoning_chunks.append(r_piece)
                        await _emit_delta(on_delta, "reasoning", r_piece)

                    c_piece = delta.get("content")
                    if isinstance(c_piece, str) and c_piece:
                        text_to_process = pending_tag_buf + c_piece
                        pending_tag_buf = ""
                        while text_to_process:
                            if not in_think_tag:
                                idx = text_to_process.find("<think>")
                                if idx != -1:
                                    before = text_to_process[:idx]
                                    if before:
                                        content_chunks.append(before)
                                        await _emit_delta(on_delta, "text", before)
                                    in_think_tag = True
                                    text_to_process = text_to_process[idx + len("<think>") :]
                                elif text_to_process.endswith(("<", "<t", "<th", "<thi", "<thin", "<think")):
                                    cut = text_to_process.rfind("<")
                                    before = text_to_process[:cut]
                                    if before:
                                        content_chunks.append(before)
                                        await _emit_delta(on_delta, "text", before)
                                    pending_tag_buf = text_to_process[cut:]
                                    break
                                else:
                                    content_chunks.append(text_to_process)
                                    await _emit_delta(on_delta, "text", text_to_process)
                                    break
                            else:
                                idx = text_to_process.find("</think>")
                                if idx != -1:
                                    thought = text_to_process[:idx]
                                    if thought:
                                        reasoning_chunks.append(thought)
                                        await _emit_delta(on_delta, "reasoning", thought)
                                    in_think_tag = False
                                    text_to_process = text_to_process[idx + len("</think>") :]
                                elif text_to_process.endswith(("<", "</", "</t", "</th", "</thi", "</thin", "</think")):
                                    cut = text_to_process.rfind("<")
                                    thought = text_to_process[:cut]
                                    if thought:
                                        reasoning_chunks.append(thought)
                                        await _emit_delta(on_delta, "reasoning", thought)
                                    pending_tag_buf = text_to_process[cut:]
                                    break
                                else:
                                    reasoning_chunks.append(text_to_process)
                                    await _emit_delta(on_delta, "reasoning", text_to_process)
                                    break

                    raw_tcs = delta.get("tool_calls")
                    if isinstance(raw_tcs, list):
                        for tc in raw_tcs:
                            if not isinstance(tc, dict):
                                continue
                            tc_idx = int(tc.get("index", 0))
                            entry = tool_acc.setdefault(tc_idx, {"id": "", "name": "", "arguments": ""})
                            if isinstance(tc.get("id"), str) and tc["id"]:
                                entry["id"] = tc["id"]
                            fn = tc.get("function")
                            if isinstance(fn, dict):
                                if isinstance(fn.get("name"), str) and fn["name"]:
                                    entry["name"] += fn["name"]
                                if isinstance(fn.get("arguments"), str) and fn["arguments"]:
                                    entry["arguments"] += fn["arguments"]
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "OpenAI Chat request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "OpenAI Chat transport lỗi", retryable=True
            ) from error

        if not finished:
            raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Luồng Chat bị ngắt trước tín hiệu kết thúc")
        if pending_tag_buf:
            if in_think_tag:
                reasoning_chunks.append(pending_tag_buf)
                await _emit_delta(on_delta, "reasoning", pending_tag_buf)
            else:
                content_chunks.append(pending_tag_buf)
                await _emit_delta(on_delta, "text", pending_tag_buf)

        tool_calls = [
            ToolCallSpec(
                call_id=item["id"] or f"tc-{uuid4().hex[:8]}",
                name=item["name"],
                arguments=_parse_tool_arguments(item["arguments"]),
            )
            for _, item in sorted(tool_acc.items())
            if item["name"].strip()
        ]
        reasoning_text = "".join(reasoning_chunks).strip() or None
        content = "".join(content_chunks).strip()
        if not content and not tool_calls and reasoning_text:
            content = reasoning_text
        structured = parse_json_object(content) if request.output_format == OutputFormat.JSON_OBJECT else None
        reply = OpenAIChatReply(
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
        if self._send_session_header and self._session_id:
            extra["x-opencode-session"] = self._session_id
        return build_auth_headers(
            self._api_key,
            auth_scheme=self._auth_scheme,
            auth_header_name=self._auth_header_name,
            extra_headers=extra,
        )

    def _build_body(self, request: GenerationRequest, *, stream: bool = False) -> dict[str, JsonValue]:
        body: dict[str, JsonValue] = dict(self._extra_body)
        body["model"] = self._model
        body["messages"] = [self._wire_message(message) for message in request.messages]
        if stream:
            body["stream"] = True
            body["stream_options"] = {"include_usage": True}
        if request.max_output_tokens is not None:
            body["max_tokens"] = request.max_output_tokens
        if request.output_format == OutputFormat.JSON_OBJECT and self._structured_output:
            body["response_format"] = {"type": "json_object"}
        if request.tools:
            body["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.parameters or {"type": "object", "properties": {}},
                    },
                }
                for tool in request.tools
            ]
        variant = (request.reasoning_variant or "").strip().lower()
        if variant and variant != "default":
            if self._provider_id == "openrouter":
                body["reasoning"] = {"effort": variant}
            else:
                body["reasoning_effort"] = variant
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
                    "image_url": {"url": f"data:{payload.media_type};base64,{encoded}", "detail": "auto"},
                }
            )
        return {"role": message.role.value, "content": content}


def _extract_message_parts(payload: dict[str, Any]) -> tuple[str, str | None, list[ToolCallSpec]]:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat response thiếu choices")
    first = choices[0]
    if not isinstance(first, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat choice không hợp lệ")
    message = first.get("message")
    if not isinstance(message, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat choice thiếu message")

    tool_calls: list[ToolCallSpec] = []
    raw_tcs = message.get("tool_calls")
    if isinstance(raw_tcs, list):
        for tc in raw_tcs:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function")
            if isinstance(fn, dict) and isinstance(fn.get("name"), str) and fn["name"].strip():
                tool_calls.append(
                    ToolCallSpec(
                        call_id=str(tc.get("id") or f"tc-{uuid4().hex[:8]}"),
                        name=fn["name"].strip(),
                        arguments=_parse_tool_arguments(fn.get("arguments")),
                    )
                )

    content = message.get("content")
    raw_reasoning = message.get("reasoning_content")
    if not isinstance(raw_reasoning, str) or not raw_reasoning.strip():
        raw_reasoning = message.get("reasoning")
    reasoning_parts: list[str] = []
    if isinstance(raw_reasoning, str) and raw_reasoning.strip():
        reasoning_parts.append(raw_reasoning.strip())
    if isinstance(content, str):
        inline_thoughts = [chunk.strip() for chunk in THINK_TAG_RE.findall(content) if chunk.strip()]
        if inline_thoughts:
            reasoning_parts.extend(inline_thoughts)
            cleaned = THINK_TAG_RE.sub("", content).strip()
        else:
            cleaned = content
        reasoning_text = "\n\n".join(reasoning_parts) if reasoning_parts else None
        if cleaned:
            return cleaned, reasoning_text, tool_calls
        if tool_calls:
            return "", reasoning_text, tool_calls
        if reasoning_text:
            return reasoning_text, reasoning_text, tool_calls
        return "", None, tool_calls
    if tool_calls:
        reasoning_text = "\n\n".join(reasoning_parts) if reasoning_parts else None
        return "", reasoning_text, tool_calls
    if reasoning_parts:
        joined = "\n\n".join(reasoning_parts)
        return joined, joined, tool_calls
    raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "OpenAI Chat message content phải là chuỗi")
