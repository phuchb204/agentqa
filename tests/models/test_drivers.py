from __future__ import annotations

from uuid import uuid4

import httpx
import pytest

from agentqa.contracts.canonical import digest_artifact_bytes
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import (
    ChoiceAnswer,
    ChoiceQuestion,
    DecisionRequest,
    GenerationImagePart,
    GenerationMessage,
    GenerationMessageRole,
    GenerationRequest,
    GenerationTextPart,
    MessagePurpose,
    NoulAnswer,
    NoulQuestion,
    OutputFormat,
    ScoreAnswer,
    ScoreQuestion,
)
from agentqa.contracts.providers import AuthScheme, DecisionMode, WireProtocol
from agentqa.contracts.values import SensitiveValue
from agentqa.models.drivers import (
    AnthropicMessagesDriver,
    GoogleGeminiDriver,
    OpenAIChatDriver,
    SystemOneDriver,
)
from agentqa.models.fakes import FakeProviderTransport, ScriptedHttp
from agentqa.models.retry import RetryController, RetryPolicy
from agentqa.models.usage import CallLedger
from agentqa.models.wire import ImagePayload, ModelTransportError


def _text_request(
    *, output_format: OutputFormat = OutputFormat.TEXT, max_tokens: int | None = 128
) -> GenerationRequest:
    return GenerationRequest(
        purpose=MessagePurpose.PROPOSE,
        schema_name="chat",
        schema_version="1",
        prompt_ref="prompt://test",
        max_output_tokens=max_tokens,
        output_format=output_format,
        messages=[
            GenerationMessage(role=GenerationMessageRole.SYSTEM, parts=[GenerationTextPart(text="Hệ thống QA")]),
            GenerationMessage(role=GenerationMessageRole.USER, parts=[GenerationTextPart(text="Xin chào")]),
        ],
    )


def _image_request(data: bytes) -> GenerationRequest:
    return GenerationRequest(
        purpose=MessagePurpose.OBSERVE,
        schema_name="vision",
        schema_version="1",
        prompt_ref="prompt://vision",
        messages=[
            GenerationMessage(
                role=GenerationMessageRole.USER,
                parts=[
                    GenerationTextPart(text="Mô tả ảnh"),
                    GenerationImagePart(
                        ref="img://1",
                        media_type="image/png",
                        sha256=digest_artifact_bytes(data),
                    ),
                ],
            )
        ],
    )


@pytest.mark.asyncio
async def test_openai_chat_driver_request_auth_usage_and_json_mode() -> None:
    transport = FakeProviderTransport(default_text='{"ok":true}')
    ledger = CallLedger()
    conn_id = uuid4()
    driver = OpenAIChatDriver(
        base_url="https://api.openai.com/v1",
        model="gpt-4.1-mini",
        api_key=SensitiveValue("sk-test-openai"),
        provider_id="openai",
        connection_id=conn_id,
        extra_headers={"HTTP-Referer": "https://agentqa.local"},
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
        ledger=ledger,
        structured_output=True,
    )
    result = await driver.generate(_text_request(output_format=OutputFormat.JSON_OBJECT))
    assert result.provider_id == "openai"
    assert result.connection_id == conn_id
    assert result.driver is WireProtocol.OPENAI_CHAT
    assert result.structured == {"ok": True}
    assert result.usage is not None
    assert result.usage.input_tokens == 10
    assert result.usage.output_tokens == 5
    assert result.usage.cached_tokens == 1
    req = transport.requests[0]
    assert str(req.url) == "https://api.openai.com/v1/chat/completions"
    assert req.headers["authorization"] == "Bearer sk-test-openai"
    assert req.headers["http-referer"] == "https://agentqa.local"
    assert req.headers["user-agent"].startswith("AgentQA/")
    assert transport.bodies[0]["response_format"] == {"type": "json_object"}
    assert len(ledger.records) == 1
    assert ledger.records[0].driver is WireProtocol.OPENAI_CHAT
    assert ledger.records[0].provider_id == "openai"
    assert ledger.records[0].connection_id == conn_id
    await driver.aclose()


@pytest.mark.asyncio
async def test_google_gemini_driver_request_auth_usage_and_image() -> None:
    image_bytes = b"\x89PNG\r\n\x1a\nfake-png"
    transport = FakeProviderTransport(default_text='{"step":"click"}')
    ledger = CallLedger()
    conn_id = uuid4()
    driver = GoogleGeminiDriver(
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.5-flash",
        api_key=SensitiveValue("gm-secret-key"),
        provider_id="google_gemini",
        connection_id=conn_id,
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
        ledger=ledger,
        image_loader=lambda ref: ImagePayload(media_type="image/png", data=image_bytes),
    )
    result = await driver.generate(_image_request(image_bytes))
    assert result.provider_id == "google_gemini"
    assert result.driver is WireProtocol.GOOGLE_GEMINI
    assert result.raw_text == '{"step":"click"}'
    assert result.usage is not None
    assert result.usage.input_tokens == 12
    assert result.usage.output_tokens == 6
    assert result.usage.cached_tokens == 2
    req = transport.requests[0]
    assert str(req.url) == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    assert req.headers["x-goog-api-key"] == "gm-secret-key"
    assert "authorization" not in req.headers
    parts = transport.bodies[0]["contents"][0]["parts"]
    assert parts[1]["inlineData"]["mimeType"] == "image/png"
    assert ledger.records[0].driver is WireProtocol.GOOGLE_GEMINI
    await driver.aclose()


@pytest.mark.asyncio
async def test_google_gemini_driver_json_mode_and_system_instruction() -> None:
    transport = FakeProviderTransport(default_text='{"status":"ready"}')
    driver = GoogleGeminiDriver(
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.5-pro",
        api_key=SensitiveValue("gm-key"),
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    result = await driver.generate(_text_request(output_format=OutputFormat.JSON_OBJECT, max_tokens=256))
    assert result.structured == {"status": "ready"}
    body = transport.bodies[0]
    assert body["systemInstruction"] == {"parts": [{"text": "Hệ thống QA"}]}
    assert body["generationConfig"] == {"maxOutputTokens": 256, "responseMimeType": "application/json"}
    await driver.aclose()


@pytest.mark.asyncio
async def test_anthropic_messages_driver_request_auth_usage_and_image() -> None:
    image_bytes = b"\x89PNG\r\n\x1a\nanthropic"
    transport = FakeProviderTransport(default_text="đã nhận")
    ledger = CallLedger()
    driver = AnthropicMessagesDriver(
        base_url="https://api.anthropic.com",
        model="claude-sonnet-4-20250514",
        api_key=SensitiveValue("sk-ant-secret"),
        provider_id="custom",
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
        ledger=ledger,
        image_loader=lambda ref: ImagePayload(media_type="image/png", data=image_bytes),
    )
    result = await driver.generate(_text_request(max_tokens=512))
    assert result.raw_text == "đã nhận"
    assert result.driver is WireProtocol.ANTHROPIC_MESSAGES
    assert result.usage is not None
    assert result.usage.input_tokens == 14
    assert result.usage.output_tokens == 7
    assert result.usage.cached_tokens == 3
    req = transport.requests[0]
    assert str(req.url) == "https://api.anthropic.com/v1/messages"
    assert req.headers["x-api-key"] == "sk-ant-secret"
    assert req.headers["anthropic-version"] == "2023-06-01"
    assert transport.bodies[0]["system"] == "Hệ thống QA"
    assert transport.bodies[0]["max_tokens"] == 512

    img_result = await driver.generate(_image_request(image_bytes))
    assert img_result.raw_text == "đã nhận"
    blocks = transport.bodies[1]["messages"][0]["content"]
    assert blocks[1]["type"] == "image"
    assert blocks[1]["source"]["media_type"] == "image/png"
    await driver.aclose()


@pytest.mark.asyncio
async def test_systemone_driver_choice_noul_score_and_provenance() -> None:
    transport = FakeProviderTransport()
    ledger = CallLedger()
    conn_id = uuid4()
    driver = SystemOneDriver(
        base_url="https://jev.internal.example/v1",
        model="jev-1.13-free",
        api_key=SensitiveValue("sk-jev"),
        provider_id="jev_direct",
        connection_id=conn_id,
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
        ledger=ledger,
    )
    result = await driver.decide(
        DecisionRequest(
            state={"page": "login"},
            questions=[
                ChoiceQuestion(question_id="q_choice", instructions="Chọn", criteria={"a": "A", "b": "B"}),
                NoulQuestion(question_id="q_noul", instructions="Xác suất đúng"),
                ScoreQuestion(question_id="q_score", instructions="Chấm điểm", criteria=["low", "high"]),
            ],
        )
    )
    assert result.decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert result.provider_id == "jev_direct"
    assert result.connection_id == conn_id
    assert isinstance(result.answers["q_choice"], ChoiceAnswer)
    assert isinstance(result.answers["q_noul"], NoulAnswer)
    assert isinstance(result.answers["q_score"], ScoreAnswer)
    assert ledger.records[0].decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert ledger.records[0].driver is WireProtocol.SYSTEMONE
    await driver.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "expected_code"),
    [
        (401, ErrorCode.PROVIDER_AUTH),
        (402, ErrorCode.PROVIDER_QUOTA),
        (429, ErrorCode.PROVIDER_RATE_LIMIT),
        (503, ErrorCode.PROVIDER_TIMEOUT),
        (307, ErrorCode.PERMISSION_DENIED),
        (400, ErrorCode.PROVIDER_SCHEMA),
    ],
)
async def test_drivers_classify_http_errors_consistently(status: int, expected_code: ErrorCode) -> None:
    transport = FakeProviderTransport(script=[ScriptedHttp(status=status)])
    driver = GoogleGeminiDriver(
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.5-flash",
        api_key=SensitiveValue("gm-key"),
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    with pytest.raises(ModelTransportError) as excinfo:
        await driver.generate(_text_request())
    assert excinfo.value.code is expected_code
    await driver.aclose()


@pytest.mark.asyncio
async def test_driver_retries_on_429_and_succeeds() -> None:
    delays: list[float] = []

    async def sleeper(delay: float) -> None:
        delays.append(delay)

    transport = FakeProviderTransport(
        script=[
            ScriptedHttp(status=429, headers={"retry-after": "0.25"}),
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": "claude-test",
                    "content": [{"type": "text", "text": "recovered"}],
                    "usage": {"input_tokens": 5, "output_tokens": 3},
                },
            ),
        ]
    )
    ledger = CallLedger()
    driver = AnthropicMessagesDriver(
        base_url="https://api.anthropic.com/v1",
        model="claude-test",
        api_key=SensitiveValue("sk-ant"),
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=3, base_delay=0.1), sleeper=sleeper),
        ledger=ledger,
    )
    result = await driver.generate(_text_request())
    assert result.raw_text == "recovered"
    assert delays == [0.25]
    assert len(ledger.records) == 2
    assert [record.attempt for record in ledger.records] == [1, 2]
    await driver.aclose()


@pytest.mark.asyncio
async def test_custom_header_auth_scheme() -> None:
    transport = FakeProviderTransport(default_text="ok")
    driver = OpenAIChatDriver(
        base_url="https://byok.example/v1",
        model="local-llm",
        api_key=SensitiveValue("my-custom-token"),
        auth_scheme=AuthScheme.CUSTOM_HEADER,
        auth_header_name="X-API-Token",
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    await driver.generate(_text_request())
    assert transport.requests[0].headers["x-api-token"] == "my-custom-token"
    assert "authorization" not in transport.requests[0].headers
    await driver.aclose()


@pytest.mark.asyncio
async def test_opencode_go_always_sends_session_header() -> None:
    transport = FakeProviderTransport(default_text="xin chào")
    driver = OpenAIChatDriver(
        base_url="https://opencode.ai/zen/go/v1",
        model="deepseek-v4.1-flash",
        api_key=SensitiveValue("sk-go"),
        provider_id="opencode_go",
        send_session_header=True,
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    await driver.generate(_text_request())
    await driver.generate(_text_request())
    first_sid = transport.requests[0].headers.get("x-opencode-session")
    second_sid = transport.requests[1].headers.get("x-opencode-session")
    assert first_sid is not None and first_sid.startswith("ses_")
    assert first_sid == second_sid
    await driver.aclose()


@pytest.mark.asyncio
async def test_systemone_score_without_legend_and_refusal() -> None:
    transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": "jev-latest",
                    "answers": {
                        "q_score": {
                            "type": "score",
                            "score": 1.6,
                            "confidence": 0.9,
                            "probabilities": {"0": 0.1, "1": 0.2, "2": 0.7},
                        }
                    },
                    "usage": {"input_tokens": 50, "output_tokens": 0},
                },
            ),
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": "jev-latest",
                    "answers": {"q_choice": {"type": "refusal", "message": "policy"}},
                },
            ),
        ]
    )
    driver = SystemOneDriver(
        base_url="https://api.typesafe.ai/v1",
        model="jev-latest",
        api_key=SensitiveValue("sk-ts"),
        provider_id="jev_direct",
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    res = await driver.decide(
        DecisionRequest(
            state="page",
            questions=[ScoreQuestion(question_id="q_score", instructions="Risk", criteria=["low", "med", "high"])],
        )
    )
    assert transport.requests[0].headers["typesafe-danger-zone-images"] == "true"
    ans = res.answers["q_score"]
    assert isinstance(ans, ScoreAnswer)
    assert ans.legend == {"0": "low", "1": "med", "2": "high"}

    with pytest.raises(ModelTransportError) as excinfo:
        await driver.decide(
            DecisionRequest(
                state="page",
                questions=[ChoiceQuestion(question_id="q_choice", instructions="Pick", criteria={"a": "A"})],
            )
        )
    assert excinfo.value.code is ErrorCode.PERMISSION_DENIED
    await driver.aclose()


@pytest.mark.asyncio
async def test_google_decisions_driver_for_gemini_decision_1() -> None:
    from agentqa.models.factory import create_decision_model

    transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "answers": {
                        "is_ready": {"type": "noul", "noul": 0.96},
                        "next_step": {
                            "type": "choice",
                            "choice": "submit",
                            "confidence": 0.93,
                            "probabilities": {"submit": 0.93, "cancel": 0.07},
                        },
                    },
                    "usage": {"total_input_tokens": 88, "total_output_tokens": 0, "total_tokens": 88},
                },
            )
        ]
    )
    model = create_decision_model(
        driver=WireProtocol.GOOGLE_GEMINI,
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-decision-1",
        api_key=SensitiveValue("gm-key"),
        provider_id="google_gemini_decision",
        auth_scheme=AuthScheme.GOOGLE_API_KEY,
        decision_mode=DecisionMode.STRUCTURED_LLM,
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    res = await model.decide(
        DecisionRequest(
            state="Trang thanh toán",
            questions=[
                NoulQuestion(question_id="is_ready", instructions="Form hợp lệ?"),
                ChoiceQuestion(
                    question_id="next_step",
                    instructions="Bước tiếp theo",
                    criteria={"submit": "Gửi", "cancel": "Huỷ"},
                ),
            ],
        )
    )
    assert str(transport.requests[0].url) == "https://generativelanguage.googleapis.com/v1beta/decisions"
    assert transport.requests[0].headers["x-goog-api-key"] == "gm-key"
    assert res.decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert isinstance(res.answers["is_ready"], NoulAnswer)
    assert res.answers["is_ready"].noul == pytest.approx(0.96)
    assert isinstance(res.answers["next_step"], ChoiceAnswer)
    assert res.answers["next_step"].choice == "submit"
    assert res.usage is not None and res.usage.input_tokens == 88 and res.usage.output_tokens == 0
    await model.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("model_id", ["jev-1.14", "gemini-decision-1", "gpt-6-luna-decision"])
async def test_opencode_go_decision_systemone_models_and_cached_usage(model_id: str) -> None:
    from agentqa.models.factory import create_decision_model

    transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": model_id,
                    "answers": {
                        "is_ready": {"type": "noul", "noul": 0.91},
                        "next_step": {
                            "type": "choice",
                            "choice": "submit",
                            "confidence": 0.94,
                            "probabilities": {"submit": 0.94, "cancel": 0.06},
                        },
                    },
                    "usage": {"input_tokens": 140, "output_tokens": 0, "cached_tokens": 60},
                },
            )
        ]
    )
    model = create_decision_model(
        driver=WireProtocol.SYSTEMONE,
        base_url="https://opencode.ai/inference/go/systemone/v1",
        model=model_id,
        api_key=SensitiveValue("sk-opencode-go-test"),
        provider_id="opencode_go_decision",
        auth_scheme=AuthScheme.BEARER,
        decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        client=httpx.AsyncClient(transport=transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    res = await model.decide(
        DecisionRequest(
            state="Trang thanh toán",
            questions=[
                NoulQuestion(question_id="is_ready", instructions="Form hợp lệ?"),
                ChoiceQuestion(
                    question_id="next_step",
                    instructions="Bước tiếp theo",
                    criteria={"submit": "Gửi", "cancel": "Huỷ"},
                ),
            ],
        )
    )
    req = transport.requests[0]
    assert str(req.url) == "https://opencode.ai/inference/go/systemone/v1/systemone"
    assert req.headers["authorization"] == "Bearer sk-opencode-go-test"
    assert "x-opencode-session" not in req.headers
    assert transport.bodies[0]["model"] == model_id
    assert res.provider_id == "opencode_go_decision"
    assert res.model == model_id
    assert res.decision_mode is DecisionMode.NATIVE_SYSTEMONE
    assert isinstance(res.answers["is_ready"], NoulAnswer)
    assert res.answers["is_ready"].noul == pytest.approx(0.91)
    assert isinstance(res.answers["next_step"], ChoiceAnswer)
    assert res.answers["next_step"].choice == "submit"
    assert res.usage is not None
    assert (res.usage.input_tokens, res.usage.output_tokens, res.usage.cached_tokens) == (140, 0, 60)
    await model.aclose()


@pytest.mark.asyncio
async def test_llm_drivers_extract_reasoning_text() -> None:
    openai_transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": "deepseek-v4.1-flash",
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "reasoning_content": "Phân tích DOM bước 1",
                                "content": "Đã hoàn tất phân tích.",
                            }
                        }
                    ],
                },
            )
        ]
    )
    openai_driver = OpenAIChatDriver(
        base_url="https://opencode.ai/zen/go/v1",
        model="deepseek-v4.1-flash",
        api_key=SensitiveValue("sk-go"),
        provider_id="opencode_go",
        send_session_header=True,
        client=httpx.AsyncClient(transport=openai_transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    openai_res = await openai_driver.generate(_text_request())
    assert openai_res.reasoning_text == "Phân tích DOM bước 1"
    assert openai_res.raw_text == "Đã hoàn tất phân tích."
    await openai_driver.aclose()

    anthropic_transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "model": "claude-sonnet-4-6",
                    "content": [
                        {"type": "thinking", "thinking": "Kiểm tra selector đăng nhập"},
                        {"type": "text", "text": "Nên dùng data-testid."},
                    ],
                },
            )
        ]
    )
    anthropic_driver = AnthropicMessagesDriver(
        base_url="https://api.anthropic.com/v1",
        model="claude-sonnet-4-6",
        api_key=SensitiveValue("sk-ant"),
        client=httpx.AsyncClient(transport=anthropic_transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    anthropic_res = await anthropic_driver.generate(_text_request())
    assert anthropic_res.reasoning_text == "Kiểm tra selector đăng nhập"
    assert anthropic_res.raw_text == "Nên dùng data-testid."
    await anthropic_driver.aclose()

    gemini_transport = FakeProviderTransport(
        script=[
            ScriptedHttp(
                status=200,
                json_payload={
                    "modelVersion": "gemini-2.5-flash",
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"thought": True, "text": "Đánh giá luồng checkout"},
                                    {"text": "Đề xuất 3 bước kiểm thử."},
                                ]
                            }
                        }
                    ],
                },
            )
        ]
    )
    gemini_driver = GoogleGeminiDriver(
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.5-flash",
        api_key=SensitiveValue("gm-key"),
        client=httpx.AsyncClient(transport=gemini_transport, follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    gemini_res = await gemini_driver.generate(_text_request())
    assert gemini_res.reasoning_text == "Đánh giá luồng checkout"
    assert gemini_res.raw_text == "Đề xuất 3 bước kiểm thử."
    await gemini_driver.aclose()


@pytest.mark.asyncio
async def test_openai_stream_emits_reasoning_text_and_native_tool_calls() -> None:
    import json

    from agentqa.contracts.models import ToolSchema

    events = [
        {"model": "deepseek-v4.1-flash", "choices": [{"delta": {"reasoning_content": "Bước 1: "}}]},
        {"model": "deepseek-v4.1-flash", "choices": [{"delta": {"reasoning_content": "mở trang"}}]},
        {
            "model": "deepseek-v4.1-flash",
            "choices": [
                {
                    "delta": {
                        "tool_calls": [
                            {
                                "index": 0,
                                "id": "call_1",
                                "type": "function",
                                "function": {"name": "browser_navigate", "arguments": '{"url":"https://'},
                            }
                        ]
                    }
                }
            ],
        },
        {
            "model": "deepseek-v4.1-flash",
            "choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": 'example.com"}'}}]}}],
        },
        {"model": "deepseek-v4.1-flash", "choices": [], "usage": {"prompt_tokens": 20, "completion_tokens": 15}},
    ]
    sse_body = "".join(f"data: {json.dumps(ev)}\n\n" for ev in events) + "data: [DONE]\n\n"

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        assert body["stream"] is True
        assert body["tools"][0]["function"]["name"] == "browser_navigate"
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=sse_body.encode("utf-8"))

    driver = OpenAIChatDriver(
        base_url="https://opencode.ai/zen/go/v1",
        model="deepseek-v4.1-flash",
        api_key=SensitiveValue("sk-go"),
        provider_id="opencode_go",
        send_session_header=True,
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False),
        retry=RetryController(RetryPolicy(max_attempts=1)),
    )
    deltas: list[tuple[str, str]] = []
    req = GenerationRequest(
        purpose=MessagePurpose.CHAT,
        schema_name="chat_turn",
        schema_version="1",
        prompt_ref="chat:1",
        tools=[ToolSchema(name="browser_navigate", description="Navigate", parameters={"type": "object"})],
        messages=_text_request().messages,
    )
    res = await driver.generate_stream(req, on_delta=lambda kind, chunk: deltas.append((kind, chunk)))
    assert deltas == [("reasoning", "Bước 1: "), ("reasoning", "mở trang")]
    assert res.reasoning_text == "Bước 1: mở trang"
    assert len(res.tool_calls) == 1
    assert res.tool_calls[0].name == "browser_navigate"
    assert res.tool_calls[0].arguments == {"url": "https://example.com"}
    assert res.usage is not None and res.usage.input_tokens == 20
    await driver.aclose()


@pytest.mark.asyncio
async def test_incomplete_chat_stream_must_not_commit_partial_answer():
    def handler(request):
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            text='data: {"choices":[{"delta":{"content":"partial"}}]}\n\n',
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        driver = OpenAIChatDriver(
            base_url="https://example.test/v1",
            model="stub",
            api_key=SensitiveValue("fake"),
            client=client,
            retry=RetryController(RetryPolicy(max_attempts=1)),
        )
        with pytest.raises(ModelTransportError, match="kết thúc"):
            await driver.generate_stream(_text_request(), on_delta=lambda *_: None)
