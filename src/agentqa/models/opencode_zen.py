from __future__ import annotations

import httpx

from agentqa.contracts.models import (
    DecisionRequest,
    DecisionResult,
    ProviderRoute,
)
from agentqa.contracts.ports import CallLedgerPort
from agentqa.contracts.providers import DecisionMode
from agentqa.contracts.values import JsonValue, SensitiveValue
from agentqa.models.drivers.systemone import PROBABILITY_EPSILON, SystemOneDriver
from agentqa.models.retry import RetryController
from agentqa.models.wire import (
    ZEN_WIRE_VERSION,
    ensured_url,
)

__all__ = ["PROBABILITY_EPSILON", "ZenSystemOneAdapter"]


class ZenSystemOneAdapter:
    route = ProviderRoute.OPENCODE_ZEN
    schema_version = ZEN_WIRE_VERSION
    provider_id = "opencode_zen"
    decision_mode = DecisionMode.NATIVE_SYSTEMONE

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: SensitiveValue,
        client: httpx.AsyncClient | None = None,
        retry: RetryController | None = None,
        ledger: CallLedgerPort | None = None,
        timeout: float = 60.0,
    ) -> None:
        self._url = ensured_url(self.route, base_url)
        self._model = model
        self._driver = SystemOneDriver(
            base_url=base_url,
            model=model,
            api_key=api_key,
            provider_id=self.provider_id,
            route=self.route,
            client=client,
            retry=retry,
            ledger=ledger,
            timeout=timeout,
        )

    async def aclose(self) -> None:
        await self._driver.aclose()

    async def decide(self, request: DecisionRequest) -> DecisionResult:
        return await self._driver.decide(request)

    def _headers(self) -> dict[str, str]:
        return self._driver._headers()

    def _build_body(self, request: DecisionRequest) -> dict[str, JsonValue]:
        return self._driver._build_body(request)
