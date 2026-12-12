from __future__ import annotations

import json
from uuid import uuid4

import httpx
import pytest

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionRequest,
    NoulAnswer,
    NoulQuestion,
    ScoreAnswer,
    ScoreQuestion,
    Usage,
)
from agentqa.contracts.providers import DecisionMode, WireProtocol
from agentqa.contracts.values import SensitiveValue
from agentqa.models.factory import create_decision_model, create_generative_model
from agentqa.models.fakes import FakeGo, FakeProviderTransport, ScriptedGoReply
from agentqa.models.retry import RetryController, RetryPolicy
from agentqa.models.structured_decision import StructuredDecisionAdapter
from agentqa.models.wire import ModelTransportError


def _multi_question_request() -> DecisionRequest:
    return DecisionRequest(
        state={"url": "https://app.example/login", "candidates": ["btn_login", "btn_cancel"]},
        questions=[
            ChoiceQuestion(
                question_id="next_action",
                instructions="Chọn nút đăng nhập",
                criteria={"btn_login": "Nút Đăng nhập", "btn_cancel": "Nút Huỷ"},
            ),
            NoulQuestion(question_id="is_ready", instructions="Trang đã sẵn sàng chưa"),
            ScoreQuestion(
                question_id="match_quality",
                instructions="Đánh giá mức độ khớp",
                criteria=["kém", "trung bình", "tốt"],
            ),
        ],
    )


@pytest.mark.asyncio
async def test_structured_decision_handles_choice_noul_score_and_normalizes_probabilities() -> None:
    payload = {
        "answers": {
            "next_action": {
                "type": "choice",
                "selected": "btn_login",
                "probabilities": {"btn_login": 8.0, "btn_cancel": 2.0},
            },
            "is_ready": {"type": "noul", "noul": 0.92},
            "match_quality": {
                "type": "score",
                "score": 1.8,
                "confidence": 0.85,
                "probabilities": {"0": 1.0, "1": 2.0, "2": 7.0},
            },
        }
    }
    fake = FakeGo(
        [ScriptedGoReply(text=json.dumps(payload), usage=Usage(input_tokens=40, output_tokens=20))],
        model="gemini-2.5-flash",
        provider_id="google_gemini_decision",
    )
    conn_id = uuid4()
    adapter = StructuredDecisionAdapter(
        fake,
        model="gemini-2.5-flash",
        provider_id="google_gemini_decision",
        connection_id=conn_id,
    )
    result = await adapter.decide(_multi_question_request())
    assert result.decision_mode is DecisionMode.STRUCTURED_LLM
    assert result.provider_id == "google_gemini_decision"
    assert result.connection_id == conn_id
    assert result.usage == Usage(input_tokens=40, output_tokens=20)

    choice = result.answers["next_action"]
    assert isinstance(choice, ChoiceAnswer)
    assert choice.choice == "btn_login"
    assert abs(sum(choice.probabilities.values()) - 1.0) <= 1e-6
    assert abs(choice.probabilities["btn_login"] - 0.8) <= 1e-6
    assert abs(choice.confidence - 0.8) <= 1e-6

    noul = result.answers["is_ready"]
    assert isinstance(noul, NoulAnswer)
    assert abs(noul.noul - 0.92) <= 1e-6

    score = result.answers["match_quality"]
    assert isinstance(score, ScoreAnswer)
    assert abs(score.score - 1.8) <= 1e-6
    assert abs(sum(score.probabilities.values()) - 1.0) <= 1e-6
    assert score.legend == {"0": "kém", "1": "trung bình", "2": "tốt"}


@pytest.mark.asyncio
async def test_structured_decision_fails_closed_on_invalid_json_and_choice_outside_criteria() -> None:
    req = DecisionRequest(
        state="login",
        questions=[
            ChoiceQuestion(
                question_id="q1",
                instructions="Chọn",
                criteria={"a": "A", "b": "B"},
            )
        ],
    )

    bad_json_adapter = StructuredDecisionAdapter(
        FakeGo([ScriptedGoReply(text="not-json")]),
        max_schema_retries=0,
    )
    with pytest.raises(ModelTransportError) as err_json:
        await bad_json_adapter.decide(req)
    assert err_json.value.code is ErrorCode.PROVIDER_INVALID_OUTPUT

    outside_payload = {
        "answers": {
            "q1": {
                "type": "choice",
                "selected": "c_invalid",
                "probabilities": {"a": 0.5, "b": 0.5},
            }
        }
    }
    outside_adapter = StructuredDecisionAdapter(
        FakeGo([ScriptedGoReply(text=json.dumps(outside_payload))]),
        max_schema_retries=0,
    )
    with pytest.raises(ModelTransportError) as err_outside:
        await outside_adapter.decide(req)
    assert err_outside.value.code is ErrorCode.PROVIDER_INVALID_OUTPUT

    zero_probs_payload = {
        "answers": {
            "q1": {
                "type": "choice",
                "selected": "a",
                "probabilities": {"a": 0.0, "b": 0.0},
            }
        }
    }
    zero_adapter = StructuredDecisionAdapter(
        FakeGo([ScriptedGoReply(text=json.dumps(zero_probs_payload))]),
        max_schema_retries=0,
    )
    with pytest.raises(ModelTransportError) as err_zero:
        await zero_adapter.decide(req)
    assert err_zero.value.code is ErrorCode.PROVIDER_INVALID_OUTPUT


@pytest.mark.asyncio
async def test_structured_decision_bounded_retry_recovers_on_second_attempt() -> None:
    req = DecisionRequest(
        state="x",
        questions=[NoulQuestion(question_id="q_noul", instructions="Xác suất")],
    )
    fake = FakeGo(
        [
            ScriptedGoReply(text='{"answers": {"q_noul": {"type": "noul", "noul": 1.5}}}'),
            ScriptedGoReply(text='{"answers": {"q_noul": {"type": "noul", "noul": 0.75}}}'),
        ]
    )
    adapter = StructuredDecisionAdapter(fake, max_schema_retries=1)
    result = await adapter.decide(req)
    assert isinstance(result.answers["q_noul"], NoulAnswer)
    assert result.answers["q_noul"].noul == 0.75
    assert len(fake.requests) == 2


@pytest.mark.asyncio
async def test_factory_creates_native_and_structured_decision_models() -> None:
    structured_json = json.dumps(
        {
            "answers": {
                "pick": {
                    "type": "choice",
                    "selected": "yes",
                    "probabilities": {"yes": 3.0, "no": 1.0},
                }
            }
        }
    )
    gemini_transport = FakeProviderTransport(default_text=structured_json)
    gemini_decision = create_decision_model(
        driver=WireProtocol.GOOGLE_GEMINI,
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.5-flash",
        api_key=SensitiveValue("gm-key"),
        provider_id="google_gemini_decision",
        client=httpx.AsyncClient(transport=gemini_transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    req = DecisionRequest(
        state="s",
        questions=[ChoiceQuestion(question_id="pick", instructions="Chọn", criteria={"yes": "Có", "no": "Không"})],
    )
    res = await gemini_decision.decide(req)
    assert res.decision_mode is DecisionMode.STRUCTURED_LLM
    assert res.provider_id == "google_gemini_decision"
    assert isinstance(res.answers["pick"], ChoiceAnswer)
    await gemini_decision.aclose()

    sys_transport = FakeProviderTransport()
    sys_decision = create_decision_model(
        driver=WireProtocol.SYSTEMONE,
        base_url="https://opencode.ai/zen/v1",
        model="jev-1.13-free",
        api_key=SensitiveValue("zen-key"),
        provider_id="opencode_zen",
        client=httpx.AsyncClient(transport=sys_transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    sys_res = await sys_decision.decide(req)
    assert sys_res.decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert sys_res.provider_id == "opencode_zen"
    await sys_decision.aclose()


def test_factory_rejects_mismatched_driver_and_role_or_mode() -> None:
    with pytest.raises(ModelTransportError) as llm_err:
        create_generative_model(
            driver=WireProtocol.SYSTEMONE,
            base_url="https://opencode.ai/zen/v1",
            model="jev-1.13-free",
            api_key=SensitiveValue("k"),
        )
    assert llm_err.value.code is ErrorCode.CAPABILITY_MISMATCH

    with pytest.raises(ModelTransportError) as mode_err:
        create_decision_model(
            driver=WireProtocol.GOOGLE_GEMINI,
            base_url="https://generativelanguage.googleapis.com/v1beta",
            model="gemini-2.5-flash",
            api_key=SensitiveValue("k"),
            decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        )
    assert mode_err.value.code is ErrorCode.CAPABILITY_MISMATCH
