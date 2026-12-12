from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    DecisionAnswer,
    DecisionRequest,
    DecisionResult,
    GenerationRequest,
    GenerationResult,
    MessagePurpose,
    OutputFormat,
    ProviderRoute,
    Usage,
)
from agentqa.contracts.ports import CallLedgerPort
from agentqa.contracts.providers import DecisionMode, WireProtocol
from agentqa.contracts.values import JsonValue
from agentqa.models.usage import AttemptLedger
from agentqa.models.wire import (
    GO_WIRE_VERSION,
    ZEN_WIRE_VERSION,
    CallAttempt,
    ModelTransportError,
    parse_json_object,
)

FAKE_GO_MODEL = "deepseek-v4.1-flash"
FAKE_JEV_MODEL = "jev-1.13-free"


@dataclass
class ScriptedGoReply:
    text: str = "ok"
    structured: dict[str, JsonValue] | None = None
    usage: Usage | None = None
    model_resolved: str | None = None
    error: ErrorCode | None = None
    retryable: bool = False


class FakeGo:
    route = ProviderRoute.OPENCODE_GO
    schema_version = GO_WIRE_VERSION

    def __init__(
        self,
        replies: ScriptedGoReply | list[ScriptedGoReply] | None = None,
        *,
        model: str = FAKE_GO_MODEL,
        ledger: CallLedgerPort | None = None,
        route: ProviderRoute | None = None,
        provider_id: str | None = None,
    ) -> None:
        if replies is None:
            replies = [ScriptedGoReply()]
        self._replies = list(replies) if isinstance(replies, list) else [replies]
        self._model = model
        self._ledger = ledger
        if route is not None:
            self.route = route
        self._provider_id = provider_id or (self.route.value if self.route else "fake")
        self.requests: list[GenerationRequest] = []
        self.attempts: list[CallAttempt] = []

    @property
    def remaining(self) -> int:
        return len(self._replies)

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        self.requests.append(request)
        reply = self._replies.pop(0) if self._replies else ScriptedGoReply()
        attempt_ledger = AttemptLedger(
            purpose=request.purpose,
            route=self.route,
            requested_model=self._model,
            provider_id=self._provider_id,
        )
        attempt = CallAttempt(
            attempt=1,
            started_at=_utc_now(),
            ended_at=_utc_now(),
            outcome=_outcome_for(reply.error),
            usage=reply.usage,
            error_code=reply.error,
            resolved_model=reply.model_resolved,
        )
        self.attempts.append(attempt)
        attempt_ledger.record_attempt(self._ledger, attempt)
        if reply.error is not None:
            raise ModelTransportError(reply.error, f"FakeGo error {reply.error.value}", retryable=reply.retryable)
        structured = reply.structured
        if structured is None and request.output_format == OutputFormat.JSON_OBJECT and reply.text:
            try:
                structured = parse_json_object(reply.text)
            except ModelTransportError:
                structured = None
        return GenerationResult(
            route=self.route,
            provider_id=self._provider_id,
            model=self._model,
            model_resolved=reply.model_resolved or self._model,
            raw_text=reply.text,
            structured=structured,
            usage=reply.usage,
        )


@dataclass
class ScriptedJevReply:
    answers: dict[str, DecisionAnswer] | None = None
    usage: Usage | None = None
    model: str | None = None
    error: ErrorCode | None = None
    retryable: bool = False


class FakeJev:
    route = ProviderRoute.OPENCODE_ZEN
    schema_version = ZEN_WIRE_VERSION
    decision_mode = DecisionMode.NATIVE_SYSTEMONE

    def __init__(
        self,
        replies: ScriptedJevReply | list[ScriptedJevReply] | None = None,
        *,
        model: str = FAKE_JEV_MODEL,
        ledger: CallLedgerPort | None = None,
        route: ProviderRoute | None = None,
        provider_id: str | None = None,
    ) -> None:
        if replies is None:
            replies = [ScriptedJevReply()]
        self._replies = list(replies) if isinstance(replies, list) else [replies]
        self._model = model
        self._ledger = ledger
        if route is not None:
            self.route = route
        self._provider_id = provider_id or (self.route.value if self.route else "fake")
        self.requests: list[DecisionRequest] = []
        self.attempts: list[CallAttempt] = []

    @property
    def remaining(self) -> int:
        return len(self._replies)

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        self.requests.append(request)
        reply = self._replies.pop(0) if self._replies else ScriptedJevReply()
        attempt_ledger = AttemptLedger(
            purpose=MessagePurpose.DECIDE,
            route=self.route,
            requested_model=self._model,
            provider_id=self._provider_id,
            decision_mode=self.decision_mode,
        )
        attempt = CallAttempt(
            attempt=1,
            started_at=_utc_now(),
            ended_at=_utc_now(),
            outcome=_outcome_for(reply.error),
            usage=reply.usage,
            error_code=reply.error,
            resolved_model=reply.model,
        )
        self.attempts.append(attempt)
        attempt_ledger.record_attempt(self._ledger, attempt)
        if reply.error is not None:
            raise ModelTransportError(reply.error, f"FakeJev error {reply.error.value}", retryable=reply.retryable)
        return DecisionResult(
            model=reply.model or self._model,
            decision_mode=self.decision_mode,
            provider_id=self._provider_id,
            answers=dict(reply.answers or {}),
            usage=reply.usage,
        )


@dataclass
class ScriptedHttp:
    status: int = 200
    json_payload: Any = None
    text: str | None = None
    headers: dict[str, str] = field(default_factory=dict)
    raise_timeout: bool = False
    raise_connect: bool = False


class HttpRecorder:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.bodies: list[Any] = []

    @property
    def count(self) -> int:
        return len(self.requests)

    def transport(self, script: list[ScriptedHttp]) -> httpx.MockTransport:
        pending = list(script)

        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            self.bodies.append(json.loads(request.content.decode("utf-8")) if request.content else None)
            if not pending:
                raise AssertionError("HTTP script đã hết nhưng vẫn có request mới")
            item = pending.pop(0)
            if item.raise_timeout:
                raise httpx.TimeoutException("scripted timeout", request=request)
            if item.raise_connect:
                raise httpx.ConnectError("scripted connect error", request=request)
            if item.text is not None:
                return httpx.Response(item.status, text=item.text, headers=item.headers)
            return httpx.Response(item.status, json=item.json_payload, headers=item.headers)

        return httpx.MockTransport(handler)


class FakeProviderTransport(httpx.AsyncBaseTransport):
    def __init__(
        self,
        *,
        script: list[ScriptedHttp] | None = None,
        default_text: str = "ok",
        discovered_models: list[str] | None = None,
    ) -> None:
        self._script = list(script or [])
        self._default_text = default_text
        self._discovered_models = list(discovered_models or ["model-a", "model-b"])
        self.requests: list[httpx.Request] = []
        self.bodies: list[Any] = []
        self.drivers_seen: list[WireProtocol] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        body = json.loads(request.content.decode("utf-8")) if request.content else None
        self.bodies.append(body)
        if self._script:
            item = self._script.pop(0)
            if item.raise_timeout:
                raise httpx.TimeoutException("scripted timeout", request=request)
            if item.raise_connect:
                raise httpx.ConnectError("scripted connect error", request=request)
            if item.text is not None:
                return httpx.Response(item.status, text=item.text, headers=item.headers)
            return httpx.Response(item.status, json=item.json_payload, headers=item.headers)
        path = request.url.path
        if request.method == "GET" and path.endswith("/models"):
            if "generativelanguage.googleapis.com" in (request.url.host or "") or "x-goog-api-key" in request.headers:
                return httpx.Response(
                    200,
                    json={"models": [{"name": f"models/{model_id}"} for model_id in self._discovered_models]},
                )
            return httpx.Response(
                200,
                json={"data": [{"id": model_id} for model_id in self._discovered_models]},
            )
        if path.endswith(":generateContent"):
            self.drivers_seen.append(WireProtocol.GOOGLE_GEMINI)
            model_name = path.rsplit("/models/", 1)[-1].split(":generateContent", 1)[0]
            return httpx.Response(
                200,
                json={
                    "modelVersion": model_name,
                    "candidates": [{"content": {"role": "model", "parts": [{"text": self._default_text}]}}],
                    "usageMetadata": {
                        "promptTokenCount": 12,
                        "candidatesTokenCount": 6,
                        "cachedContentTokenCount": 2,
                    },
                },
            )
        if path.endswith("/messages"):
            self.drivers_seen.append(WireProtocol.ANTHROPIC_MESSAGES)
            model_name = body.get("model", "claude-synthetic") if isinstance(body, dict) else "claude-synthetic"
            return httpx.Response(
                200,
                json={
                    "id": "msg_fake",
                    "type": "message",
                    "role": "assistant",
                    "model": model_name,
                    "content": [{"type": "text", "text": self._default_text}],
                    "usage": {"input_tokens": 14, "output_tokens": 7, "cache_read_input_tokens": 3},
                },
            )
        if path.endswith("/systemone"):
            self.drivers_seen.append(WireProtocol.SYSTEMONE)
            return httpx.Response(200, json=_fake_systemone_response(body))
        self.drivers_seen.append(WireProtocol.OPENAI_CHAT)
        model_name = body.get("model", "gpt-synthetic") if isinstance(body, dict) else "gpt-synthetic"
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl_fake",
                "model": model_name,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": self._default_text}}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "prompt_tokens_details": {"cached_tokens": 1},
                },
            },
        )


def _fake_systemone_response(body: Any) -> dict[str, Any]:
    model_name = body.get("model", FAKE_JEV_MODEL) if isinstance(body, dict) else FAKE_JEV_MODEL
    questions = body.get("questions", {}) if isinstance(body, dict) else {}
    answers: dict[str, Any] = {}
    for question_id, spec in questions.items():
        if not isinstance(spec, dict):
            continue
        qtype = spec.get("type")
        if qtype == "choice":
            criteria = spec.get("criteria") or {}
            keys = list(criteria.keys())
            first = keys[0] if keys else "none"
            prob = 1.0 / len(keys) if keys else 1.0
            answers[question_id] = {
                "type": "choice",
                "choice": first,
                "confidence": 0.9,
                "probabilities": {key: prob for key in keys},
            }
        elif qtype == "noul":
            answers[question_id] = {"type": "noul", "noul": 0.85}
        elif qtype == "score":
            criteria = spec.get("criteria") or ["low", "high"]
            legend = {str(index): item for index, item in enumerate(criteria)}
            answers[question_id] = {
                "type": "score",
                "score": float(len(criteria) - 1),
                "confidence": 0.88,
                "legend": legend,
                "probabilities": {"0": 0.1, str(len(criteria) - 1): 0.9} if len(criteria) > 1 else {"0": 1.0},
            }
    return {
        "model": model_name,
        "answers": answers,
        "usage": {"input_tokens": 20, "output_tokens": 8},
    }


def _utc_now():
    from datetime import UTC, datetime

    return datetime.now(UTC)


def _outcome_for(error: ErrorCode | None):
    from agentqa.contracts.models import ModelCallOutcome

    if error is None:
        return ModelCallOutcome.SUCCEEDED
    return ModelCallOutcome.FAILED
