from __future__ import annotations

import json
from collections.abc import Mapping
from uuid import UUID

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    ChoiceQuestion,
    DecisionAnswer,
    DecisionRequest,
    DecisionResult,
    NoulQuestion,
    ProviderRoute,
    ScoreQuestion,
    Usage,
)
from agentqa.contracts.ports import CallLedgerPort
from agentqa.contracts.providers import AuthScheme, DecisionMode, WireProtocol
from agentqa.contracts.values import JsonValue, SensitiveValue
from agentqa.models.drivers.base import build_auth_headers
from agentqa.models.drivers.systemone import validate_systemone_answer
from agentqa.models.retry import RetryController, TransportReply
from agentqa.models.usage import AttemptLedger
from agentqa.models.wire import ModelTransportError, classify_http_status, parse_json_object

GOOGLE_DECISIONS_PATH = "/decisions"


def is_google_native_decision_model(model_id: str) -> bool:
    normalized = model_id.strip().removeprefix("models/").lower()
    return normalized.startswith("gemini-decision")


def _encode_google_decision_input(state: JsonValue) -> list[dict[str, JsonValue]]:
    if isinstance(state, str):
        return [{"type": "text", "text": state}]
    return [{"type": "text", "text": json.dumps(state, ensure_ascii=False)}]


def _parse_google_decision_usage(payload: object) -> Usage | None:
    if not isinstance(payload, dict):
        return None
    raw_in = payload.get("total_input_tokens")
    raw_out = payload.get("total_output_tokens")
    input_tokens = raw_in if isinstance(raw_in, int) and not isinstance(raw_in, bool) and raw_in >= 0 else None
    output_tokens = raw_out if isinstance(raw_out, int) and not isinstance(raw_out, bool) and raw_out >= 0 else None
    if input_tokens is None and output_tokens is None:
        return None
    return Usage(input_tokens=input_tokens, output_tokens=output_tokens, cached_tokens=None)


class GoogleDecisionsDriver:
    driver = WireProtocol.GOOGLE_GEMINI
    decision_mode = DecisionMode.NATIVE_SYSTEMONE

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SensitiveValue,
        provider_id: str = "google_gemini_decision",
        connection_id: UUID | None = None,
        route: ProviderRoute | None = None,
        auth_scheme: AuthScheme = AuthScheme.GOOGLE_API_KEY,
        auth_header_name: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
        retry: RetryController | None = None,
        ledger: CallLedgerPort | None = None,
        timeout: float = 60.0,
    ) -> None:
        normalized = base_url.rstrip("/")
        self._url = normalized if normalized.endswith(GOOGLE_DECISIONS_PATH) else f"{normalized}{GOOGLE_DECISIONS_PATH}"
        self._model = model.removeprefix("models/")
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

    async def aclose(self) -> None:
        await self._client.aclose()

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        attempt_ledger = AttemptLedger(
            route=self.route,
            requested_model=self._model,
            provider_id=self._provider_id,
            connection_id=self._connection_id,
            driver=self.driver,
            decision_mode=self.decision_mode,
        )

        def record(attempt) -> None:
            attempt_ledger.record_attempt(self._ledger, attempt)

        result = await self._retry.run(lambda attempt_no: self._attempt(request, attempt_no), record_attempt=record)
        return result.value

    async def _attempt(self, request: DecisionRequest, attempt_no: int) -> TransportReply[DecisionResult]:
        _ = attempt_no
        body = self._build_body(request)
        headers = self._headers()
        try:
            response = await self._client.post(self._url, json=body, headers=headers)
        except httpx.TimeoutException as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Decisions request quá thời gian", retryable=True
            ) from error
        except httpx.HTTPError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_TIMEOUT, "Google Decisions transport lỗi", retryable=True
            ) from error
        if response.status_code >= 300:
            raise classify_http_status(response.status_code, headers=response.headers, body_text=response.text)
        payload = parse_json_object(response.text)
        result = self._parse_result(payload, request)
        return TransportReply(value=result, usage=result.usage, resolved_model=result.model)

    def _headers(self) -> dict[str, str]:
        return build_auth_headers(
            self._api_key,
            auth_scheme=self._auth_scheme,
            auth_header_name=self._auth_header_name,
            extra_headers=self._extra_headers,
        )

    def _build_body(self, request: DecisionRequest) -> dict[str, JsonValue]:
        questions: dict[str, JsonValue] = {}
        for question in request.questions:
            if isinstance(question, ChoiceQuestion):
                if not question.criteria:
                    raise ModelTransportError(
                        ErrorCode.INPUT_INVALID, f"Choice question '{question.question_id}' thiếu criteria"
                    )
                questions[question.question_id] = {
                    "type": "choice",
                    "instructions": question.instructions,
                    "criteria": dict(question.criteria),
                }
            elif isinstance(question, NoulQuestion):
                questions[question.question_id] = {
                    "type": "noul",
                    "instructions": question.instructions,
                }
            elif isinstance(question, ScoreQuestion):
                if not question.criteria:
                    raise ModelTransportError(
                        ErrorCode.INPUT_INVALID, f"Score question '{question.question_id}' thiếu criteria"
                    )
                questions[question.question_id] = {
                    "type": "score",
                    "instructions": question.instructions,
                    "criteria": list(question.criteria),
                }
            else:
                raise ModelTransportError(ErrorCode.INPUT_INVALID, "Question type không hỗ trợ")
        return {
            "model": self._model,
            "input": _encode_google_decision_input(request.state),
            "questions": questions,
        }

    def _parse_result(self, payload: dict[str, JsonValue], request: DecisionRequest) -> DecisionResult:
        raw_answers = payload.get("answers")
        if not isinstance(raw_answers, dict):
            raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, "Google Decisions response thiếu answers dạng object")
        requested = {question.question_id: question for question in request.questions}
        if set(raw_answers) != set(requested):
            missing = sorted(set(requested) - set(raw_answers))
            unknown = sorted(set(raw_answers) - set(requested))
            raise ModelTransportError(
                ErrorCode.PROVIDER_SCHEMA,
                f"Google Decisions answers không khớp question IDs (missing={missing}, unknown={unknown})",
            )
        answers: dict[str, DecisionAnswer] = {}
        for question_id, question in requested.items():
            answers[question_id] = validate_systemone_answer(question, raw_answers[question_id])
        model = payload.get("model") if isinstance(payload.get("model"), str) else self._model
        return DecisionResult(
            model=model,
            decision_mode=self.decision_mode,
            provider_id=self._provider_id,
            connection_id=self._connection_id,
            answers=answers,
            usage=_parse_google_decision_usage(payload.get("usage")),
        )
