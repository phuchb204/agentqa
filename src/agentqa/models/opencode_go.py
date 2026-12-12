from __future__ import annotations

import httpx

from agentqa.contracts.models import (
    GenerationRequest,
    GenerationResult,
    ProviderRoute,
)
from agentqa.contracts.ports import CallLedgerPort
from agentqa.contracts.values import JsonValue, SensitiveValue
from agentqa.models.drivers.openai_chat import OpenAIChatDriver, OpenAIChatReply
from agentqa.models.retry import RetryController
from agentqa.models.wire import (
    GO_WIRE_VERSION,
    ImageLoader,
    ensured_url,
)

GoReply = OpenAIChatReply


class GoChatAdapter:
    route = ProviderRoute.OPENCODE_GO
    schema_version = GO_WIRE_VERSION
    provider_id = "opencode_go"

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SensitiveValue,
        session_id: str,
        client: httpx.AsyncClient | None = None,
        retry: RetryController | None = None,
        ledger: CallLedgerPort | None = None,
        image_loader: ImageLoader | None = None,
        structured_output: bool = False,
        timeout: float = 30.0,
        extra_body: dict[str, JsonValue] | None = None,
        send_session_header: bool = True,
    ) -> None:
        self._url = ensured_url(self.route, base_url)
        self._model = model
        self._driver = OpenAIChatDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=self.provider_id,
            route=self.route,
            session_id=session_id,
            client=client,
            retry=retry,
            ledger=ledger,
            image_loader=image_loader,
            structured_output=structured_output,
            timeout=timeout,
            extra_body=extra_body,
            send_session_header=send_session_header,
        )

    async def aclose(self) -> None:
        await self._driver.aclose()

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        return await self._driver.generate(request)

    def _headers(self) -> dict[str, str]:
        return self._driver._headers()

    def _build_body(self, request: GenerationRequest) -> dict[str, JsonValue]:
        return self._driver._build_body(request)
