from __future__ import annotations

import json
from uuid import uuid4

import httpx
import pytest

from agentqa.contracts.models import ChoiceQuestion, DecisionRequest
from agentqa.contracts.providers import (
    AuthScheme,
    DecisionMode,
    ProviderConnectionSpec,
    ProviderRole,
    WireProtocol,
)
from agentqa.contracts.values import SensitiveValue
from agentqa.models.fakes import FakeProviderTransport
from agentqa.platform.providers.probe import probe_provider_connection
from agentqa.platform.providers.resolver import ProviderResolver

PUBLIC_IP = "93.184.216.34"


def _go_decision_spec(*, base_url: str, default_model: str) -> ProviderConnectionSpec:
    return ProviderConnectionSpec(
        connection_id=uuid4(),
        workspace_id=uuid4(),
        provider_id="opencode_go_decision",
        label="OpenCode Go (Decision)",
        driver=WireProtocol.SYSTEMONE,
        roles=[ProviderRole.DECISION],
        base_url=base_url,
        auth_scheme=AuthScheme.BEARER,
        default_model=default_model,
        enabled_models=["jev-1.14", "gemini-decision-1", "gpt-6-luna-decision"],
        decision_mode=DecisionMode.NATIVE_SYSTEMONE,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model_id", "expected_vision"),
    [
        ("jev-1.14", False),
        ("gemini-decision-1", True),
        ("gpt-6-luna-decision", True),
    ],
)
async def test_probe_opencode_go_decision_skips_models_and_posts_systemone(
    model_id: str, expected_vision: bool
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/models"):
            return httpx.Response(500, json={"error": "models_endpoint_must_not_be_called"})
        body = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "answers": {
                    "ok": {
                        "type": "choice",
                        "choice": "yes",
                        "confidence": 0.99,
                        "probabilities": {"yes": 0.99, "no": 0.01},
                    }
                },
            },
        )

    spec = _go_decision_spec(
        base_url="https://opencode.ai/inference/go/systemone/v1",
        default_model=model_id,
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        receipt = await probe_provider_connection(
            spec,
            api_key=SensitiveValue("sk-go-probe-1234"),
            client=client,
            resolver=lambda _host: [PUBLIC_IP],
        )

    assert receipt.ok is True
    assert receipt.structured_output is True
    assert receipt.vision is expected_vision
    assert len(seen) == 1
    assert seen[0].method == "POST"
    assert str(seen[0].url) == "https://opencode.ai/inference/go/systemone/v1/systemone"
    assert json.loads(seen[0].content.decode("utf-8"))["model"] == model_id


@pytest.mark.asyncio
async def test_probe_opencode_go_decision_handles_full_systemone_url_and_http_403() -> None:
    seen_urls: list[str] = []

    def ok_handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        return httpx.Response(200, json={"model": "jev-1.14", "answers": {}})

    full_spec = _go_decision_spec(
        base_url="https://opencode.ai/inference/go/systemone/v1/systemone",
        default_model="jev-1.14",
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(ok_handler)) as client:
        ok_receipt = await probe_provider_connection(
            full_spec,
            api_key=SensitiveValue("sk-go-probe-5678"),
            client=client,
            resolver=lambda _host: [PUBLIC_IP],
        )
    assert ok_receipt.ok is True
    assert seen_urls == ["https://opencode.ai/inference/go/systemone/v1/systemone"]

    def denied_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"message": "OpenCode Go subscription required."}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(denied_handler)) as client:
        denied_receipt = await probe_provider_connection(
            full_spec,
            api_key=SensitiveValue("sk-go-probe-5678"),
            client=client,
            resolver=lambda _host: [PUBLIC_IP],
        )
    assert denied_receipt.ok is False
    assert denied_receipt.error == "HTTP 403"


@pytest.mark.asyncio
async def test_resolver_env_fallback_supports_opencode_go_decision_without_breaking_zen() -> None:
    transport = FakeProviderTransport()
    async with httpx.AsyncClient(transport=transport) as client:
        go_only = ProviderResolver(
            None,
            env={
                "AGENTQA_LLM_API_KEY": "sk-go-key-1111",
                "AGENTQA_OPENCODE_GO_DECISION_MODEL": "gpt-6-luna-decision",
            },
            http_client=client,
        )
        resolved_go = await go_only.resolve_decision(client=client)
        assert resolved_go.source == "env_fallback"
        assert resolved_go.provider_id == "opencode_go_decision"
        assert resolved_go.model_id == "gpt-6-luna-decision"
        assert resolved_go.decision_mode is DecisionMode.NATIVE_SYSTEMONE

        decision_res = await resolved_go.model.decide(
            DecisionRequest(
                state="Checkout",
                questions=[
                    ChoiceQuestion(
                        question_id="pick",
                        instructions="Select button",
                        criteria={"pay": "Pay", "back": "Back"},
                    )
                ],
            )
        )
        assert decision_res.provider_id == "opencode_go_decision"
        assert str(transport.requests[0].url) == "https://opencode.ai/inference/go/systemone/v1/systemone"
        assert transport.bodies[0]["model"] == "gpt-6-luna-decision"

        both_env = ProviderResolver(
            None,
            env={
                "AGENTQA_LLM_API_KEY": "sk-go-key-1111",
                "AGENTQA_JEV_API_KEY": "sk-zen-key-2222",
            },
            http_client=client,
        )
        resolved_zen = await both_env.resolve_decision(client=client)
        assert resolved_zen.provider_id == "opencode_zen"
        assert resolved_zen.model_id == "jev-1.13-free"
