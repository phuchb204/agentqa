from __future__ import annotations

import json
import math
from uuid import UUID

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionAnswer,
    DecisionRequest,
    DecisionResult,
    GenerationMessage,
    GenerationMessageRole,
    GenerationRequest,
    GenerationTextPart,
    MessagePurpose,
    NoulAnswer,
    NoulQuestion,
    OutputFormat,
    ProviderRoute,
    ScoreAnswer,
    ScoreQuestion,
)
from agentqa.contracts.ports import GenerativeModelPort
from agentqa.contracts.providers import DecisionMode
from agentqa.contracts.values import JsonValue
from agentqa.models.wire import ModelTransportError, parse_json_object

NORMALIZATION_TOLERANCE = 1e-6
STRUCTURED_DECISION_SCHEMA_NAME = "structured-decision"
STRUCTURED_DECISION_SCHEMA_VERSION = "1"
STRUCTURED_DECISION_PROMPT_REF = "decision/structured@1"


def compile_decision_schema(request: DecisionRequest) -> dict[str, JsonValue]:
    answer_properties: dict[str, JsonValue] = {}
    required_ids: list[str] = []
    for question in request.questions:
        required_ids.append(question.question_id)
        if isinstance(question, ChoiceQuestion):
            if not question.criteria:
                raise ModelTransportError(
                    ErrorCode.INPUT_INVALID, f"Choice question '{question.question_id}' thiếu criteria"
                )
            keys = list(question.criteria.keys())
            answer_properties[question.question_id] = {
                "type": "object",
                "required": ["type", "selected", "probabilities"],
                "additionalProperties": False,
                "properties": {
                    "type": {"const": "choice"},
                    "selected": {"type": "string", "enum": keys},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "probabilities": {
                        "type": "object",
                        "required": keys,
                        "additionalProperties": False,
                        "properties": {key: {"type": "number", "minimum": 0.0, "maximum": 1.0} for key in keys},
                    },
                },
            }
        elif isinstance(question, NoulQuestion):
            answer_properties[question.question_id] = {
                "type": "object",
                "required": ["type", "noul"],
                "additionalProperties": False,
                "properties": {
                    "type": {"const": "noul"},
                    "noul": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                },
            }
        elif isinstance(question, ScoreQuestion):
            if not question.criteria:
                raise ModelTransportError(
                    ErrorCode.INPUT_INVALID, f"Score question '{question.question_id}' thiếu criteria"
                )
            max_level = max(1.0, float(len(question.criteria) - 1))
            level_keys = [str(idx) for idx in range(len(question.criteria))]
            answer_properties[question.question_id] = {
                "type": "object",
                "required": ["type", "score", "confidence"],
                "additionalProperties": False,
                "properties": {
                    "type": {"const": "score"},
                    "score": {"type": "number", "minimum": 0.0, "maximum": max_level},
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "probabilities": {
                        "type": "object",
                        "properties": {key: {"type": "number", "minimum": 0.0, "maximum": 1.0} for key in level_keys},
                        "additionalProperties": False,
                    },
                },
            }
        else:
            raise ModelTransportError(ErrorCode.INPUT_INVALID, "Question type không hỗ trợ")
    return {
        "type": "object",
        "required": ["answers"],
        "additionalProperties": False,
        "properties": {
            "answers": {
                "type": "object",
                "required": required_ids,
                "additionalProperties": False,
                "properties": answer_properties,
            }
        },
    }


class StructuredDecisionAdapter:
    decision_mode = DecisionMode.STRUCTURED_LLM

    def __init__(
        self,
        generative: GenerativeModelPort,
        *,
        model: str | None = None,
        provider_id: str | None = None,
        connection_id: UUID | None = None,
        route: ProviderRoute | None = None,
        max_schema_retries: int = 1,
    ) -> None:
        self._generative = generative
        self._model = model or str(getattr(generative, "_model", "") or "unknown")
        self.provider_id = provider_id or getattr(generative, "_provider_id", None) or "custom"
        self.connection_id = connection_id or getattr(generative, "_connection_id", None)
        self.route = route if route is not None else getattr(generative, "route", None)
        self._max_schema_retries = max(0, max_schema_retries)

    async def aclose(self) -> None:
        closer = getattr(self._generative, "aclose", None)
        if callable(closer):
            await closer()

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        schema = compile_decision_schema(request)
        gen_request = self._build_generation_request(request, schema)
        last_error: ModelTransportError | None = None
        for _ in range(self._max_schema_retries + 1):
            result = await self._generative.generate(gen_request)
            try:
                payload = self._extract_payload(result.structured, result.raw_text)
                answers = self._parse_answers(payload, request)
                return DecisionResult(
                    model=result.model_resolved or result.model or self._model,
                    decision_mode=self.decision_mode,
                    provider_id=self.provider_id,
                    connection_id=self.connection_id,
                    answers=answers,
                    usage=result.usage,
                )
            except ModelTransportError as error:
                if error.code is not ErrorCode.PROVIDER_INVALID_OUTPUT:
                    raise
                last_error = error
        assert last_error is not None
        raise last_error

    def _build_generation_request(
        self,
        request: DecisionRequest,
        schema: dict[str, JsonValue],
    ) -> GenerationRequest:
        system_prompt = (
            "Bạn là bộ phân loại quyết định có cấu trúc cho AgentQA. "
            "Chỉ trả về duy nhất một JSON object hợp lệ tuân thủ tuyệt đối JSON Schema được cung cấp. "
            "Không thêm markdown fence, không giải thích ngoài JSON, không chọn giá trị ngoài criteria."
        )
        questions_payload: list[JsonValue] = []
        for question in request.questions:
            if isinstance(question, ChoiceQuestion):
                questions_payload.append(
                    {
                        "question_id": question.question_id,
                        "type": "choice",
                        "instructions": question.instructions,
                        "criteria": dict(question.criteria),
                    }
                )
            elif isinstance(question, NoulQuestion):
                questions_payload.append(
                    {
                        "question_id": question.question_id,
                        "type": "noul",
                        "instructions": question.instructions,
                    }
                )
            elif isinstance(question, ScoreQuestion):
                questions_payload.append(
                    {
                        "question_id": question.question_id,
                        "type": "score",
                        "instructions": question.instructions,
                        "criteria": list(question.criteria),
                    }
                )
        user_payload = {
            "state": request.state,
            "questions": questions_payload,
            "json_schema": schema,
        }
        return GenerationRequest(
            purpose=MessagePurpose.DECIDE,
            schema_name=STRUCTURED_DECISION_SCHEMA_NAME,
            schema_version=STRUCTURED_DECISION_SCHEMA_VERSION,
            prompt_ref=STRUCTURED_DECISION_PROMPT_REF,
            output_format=OutputFormat.JSON_OBJECT,
            messages=[
                GenerationMessage(role=GenerationMessageRole.SYSTEM, parts=[GenerationTextPart(text=system_prompt)]),
                GenerationMessage(
                    role=GenerationMessageRole.USER,
                    parts=[GenerationTextPart(text=json.dumps(user_payload, ensure_ascii=False))],
                ),
            ],
        )

    def _extract_payload(
        self,
        structured: dict[str, JsonValue] | None,
        raw_text: str | None,
    ) -> dict[str, JsonValue]:
        if structured is not None:
            return structured
        if not raw_text or not raw_text.strip():
            raise ModelTransportError(
                ErrorCode.PROVIDER_INVALID_OUTPUT,
                "Structured decision output rỗng",
            )
        try:
            return parse_json_object(raw_text)
        except ModelTransportError as error:
            raise ModelTransportError(
                ErrorCode.PROVIDER_INVALID_OUTPUT,
                f"Structured decision không phải JSON object hợp lệ: {error}",
            ) from error

    def _parse_answers(
        self,
        payload: dict[str, JsonValue],
        request: DecisionRequest,
    ) -> dict[str, DecisionAnswer]:
        raw_answers = payload.get("answers")
        if not isinstance(raw_answers, dict):
            raise ModelTransportError(
                ErrorCode.PROVIDER_INVALID_OUTPUT,
                "Structured decision thiếu khóa 'answers' dạng object",
            )
        requested = {question.question_id: question for question in request.questions}
        if set(raw_answers) != set(requested):
            missing = sorted(set(requested) - set(raw_answers))
            unknown = sorted(set(raw_answers) - set(requested))
            raise ModelTransportError(
                ErrorCode.PROVIDER_INVALID_OUTPUT,
                f"Structured decision answers không khớp question IDs (missing={missing}, unknown={unknown})",
            )
        answers: dict[str, DecisionAnswer] = {}
        for question_id, question in requested.items():
            answers[question_id] = _validate_structured_answer(question, raw_answers[question_id])
        return answers


def _validate_structured_answer(
    question: ChoiceQuestion | NoulQuestion | ScoreQuestion,
    raw: object,
) -> DecisionAnswer:
    if not isinstance(raw, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Structured answer phải là object")
    answer_type = raw.get("type")
    expected_kind = question.kind.value
    if answer_type is not None and answer_type != expected_kind:
        raise ModelTransportError(
            ErrorCode.PROVIDER_INVALID_OUTPUT,
            f"Structured answer type '{answer_type}' không khớp '{expected_kind}'",
        )
    if isinstance(question, ChoiceQuestion):
        return _parse_choice(question, raw)
    if isinstance(question, NoulQuestion):
        return _parse_noul(raw)
    return _parse_score(question, raw)


def _parse_choice(question: ChoiceQuestion, raw: dict[str, object]) -> ChoiceAnswer:
    selected = raw.get("selected") if "selected" in raw else raw.get("choice")
    if not isinstance(selected, str) or selected not in question.criteria:
        raise ModelTransportError(
            ErrorCode.PROVIDER_INVALID_OUTPUT,
            f"Lựa chọn '{selected}' nằm ngoài criteria của '{question.question_id}'",
        )
    raw_probs = raw.get("probabilities")
    if not isinstance(raw_probs, dict) or set(raw_probs) != set(question.criteria):
        raise ModelTransportError(
            ErrorCode.PROVIDER_INVALID_OUTPUT,
            f"Probabilities không khớp criteria của '{question.question_id}'",
        )
    normalized = normalize_probabilities(raw_probs)
    raw_confidence = raw.get("confidence")
    confidence = normalized[selected] if raw_confidence is None else _require_unit_float("confidence", raw_confidence)
    return ChoiceAnswer(choice=selected, confidence=confidence, probabilities=normalized)


def _parse_noul(raw: dict[str, object]) -> NoulAnswer:
    raw_value = raw.get("noul") if "noul" in raw else raw.get("probability")
    return NoulAnswer(noul=_require_unit_float("noul", raw_value))


def _parse_score(question: ScoreQuestion, raw: dict[str, object]) -> ScoreAnswer:
    raw_score = raw.get("score")
    score = _require_finite("score", raw_score)
    levels = len(question.criteria)
    max_level = max(1.0, float(levels - 1))
    if score < 0.0 or score > max_level + NORMALIZATION_TOLERANCE:
        raise ModelTransportError(
            ErrorCode.PROVIDER_INVALID_OUTPUT,
            f"Score {score} nằm ngoài khoảng hợp lệ [0, {max_level}]",
        )
    clamped_score = min(max(score, 0.0), max_level)
    confidence = _require_unit_float("confidence", raw.get("confidence"))
    legend: dict[str, JsonValue] = {str(index): item for index, item in enumerate(question.criteria)}
    raw_probs = raw.get("probabilities")
    probabilities: dict[str, float] = {}
    if raw_probs is not None:
        if not isinstance(raw_probs, dict) or not set(raw_probs) <= set(legend):
            raise ModelTransportError(
                ErrorCode.PROVIDER_INVALID_OUTPUT,
                f"Score probabilities không khớp legend của '{question.question_id}'",
            )
        if raw_probs:
            probabilities = normalize_probabilities(raw_probs)
    return ScoreAnswer(
        score=clamped_score,
        confidence=confidence,
        legend=legend,
        probabilities=probabilities,
    )


def normalize_probabilities(raw_probs: dict[str, object]) -> dict[str, float]:
    if not raw_probs:
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Probabilities rỗng")
    parsed: dict[str, float] = {}
    total = 0.0
    for key, value in raw_probs.items():
        number = _require_finite(f"probabilities.{key}", value)
        if number < 0.0:
            raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, f"Xác suất âm tại '{key}'")
        parsed[str(key)] = number
        total += number
    if total <= 0.0 or not math.isfinite(total):
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Tổng xác suất phải dương")
    normalized = {key: value / total for key, value in parsed.items()}
    if abs(sum(normalized.values()) - 1.0) > NORMALIZATION_TOLERANCE:
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Không thể chuẩn hoá xác suất về tổng 1.0")
    return normalized


def _require_finite(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, f"Trường '{name}' phải là số")
    number = float(value)
    if not math.isfinite(number):
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, f"Trường '{name}' không hữu hạn")
    return number


def _require_unit_float(name: str, value: object) -> float:
    number = _require_finite(name, value)
    if number < 0.0 or number > 1.0:
        raise ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT, f"Trường '{name}' ngoài [0, 1]")
    return number
