from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

import httpx

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import ProviderRoute
from agentqa.contracts.ports import CallLedgerPort, DecisionModelPort, GenerativeModelPort
from agentqa.contracts.providers import (
    DecisionMode,
    ProviderRole,
    WireProtocol,
)
from agentqa.contracts.values import SensitiveValue
from agentqa.models.catalog import default_decision_mode, list_providers
from agentqa.models.drivers import is_google_native_decision_model
from agentqa.models.factory import (
    create_decision_from_connection,
    create_decision_model,
    create_generative_from_connection,
    create_generative_model,
)
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.service import ProviderService

ResolutionSource = Literal["workspace_binding", "connection_override", "env_fallback"]


@dataclass(frozen=True)
class ResolvedGenerative:
    model: GenerativeModelPort
    provider_id: str
    connection_id: UUID | None
    model_id: str
    driver: WireProtocol
    source: ResolutionSource


@dataclass(frozen=True)
class ResolvedDecision:
    model: DecisionModelPort
    provider_id: str
    connection_id: UUID | None
    model_id: str
    driver: WireProtocol
    decision_mode: DecisionMode
    source: ResolutionSource


class ProviderResolver:
    def __init__(
        self,
        provider_service: ProviderService | None = None,
        *,
        env: Mapping[str, str] | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._service = provider_service
        self._env = env
        self._http_client = http_client

    def _environ(self) -> Mapping[str, str]:
        return self._env if self._env is not None else os.environ

    async def resolve_llm(
        self,
        *,
        workspace_id: UUID | None = None,
        principal_id: UUID | None = None,
        connection_id: UUID | None = None,
        model_id: str | None = None,
        session_id: str | None = None,
        ledger: CallLedgerPort | None = None,
        client: httpx.AsyncClient | None = None,
        image_loader=None,
    ) -> ResolvedGenerative:
        active_client = client or self._http_client
        target_conn_id = connection_id
        target_model_id = model_id
        source: ResolutionSource = "connection_override"

        if (
            target_conn_id is None
            and self._service is not None
            and workspace_id is not None
            and principal_id is not None
        ):
            binding = await self._service.get_bindings(workspace_id=workspace_id, principal_id=principal_id)
            if binding.llm_connection_id is not None:
                target_conn_id = binding.llm_connection_id
                target_model_id = target_model_id or binding.llm_model_id
                source = "workspace_binding"

        if target_conn_id is not None:
            if self._service is None or workspace_id is None or principal_id is None:
                raise IdentityError(
                    ErrorCode.CAPABILITY_UNAVAILABLE,
                    "Thiếu ngữ cảnh workspace để phân giải kết nối LLM",
                )
            spec, secret = await self._service.resolve_connection_secret(
                workspace_id=workspace_id,
                principal_id=principal_id,
                connection_id=target_conn_id,
            )
            if ProviderRole.LLM not in spec.roles:
                raise IdentityError(ErrorCode.CAPABILITY_MISMATCH, "Kết nối không hỗ trợ vai trò LLM")
            resolved_model_id = target_model_id or spec.default_model
            if not resolved_model_id:
                raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối LLM chưa có model mặc định")
            model = create_generative_from_connection(
                spec,
                api_key=secret,
                model_id=resolved_model_id,
                client=active_client,
                ledger=ledger,
                session_id=session_id,
                image_loader=image_loader,
            )
            return ResolvedGenerative(
                model=model,
                provider_id=spec.provider_id,
                connection_id=spec.connection_id,
                model_id=resolved_model_id,
                driver=spec.driver,
                source=source,
            )

        return self._resolve_llm_from_env(
            model_id=target_model_id,
            session_id=session_id,
            ledger=ledger,
            client=active_client,
            image_loader=image_loader,
        )

    async def resolve_decision(
        self,
        *,
        workspace_id: UUID | None = None,
        principal_id: UUID | None = None,
        connection_id: UUID | None = None,
        model_id: str | None = None,
        ledger: CallLedgerPort | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> ResolvedDecision:
        active_client = client or self._http_client
        target_conn_id = connection_id
        target_model_id = model_id
        source: ResolutionSource = "connection_override"

        if (
            target_conn_id is None
            and self._service is not None
            and workspace_id is not None
            and principal_id is not None
        ):
            binding = await self._service.get_bindings(workspace_id=workspace_id, principal_id=principal_id)
            if binding.decision_connection_id is not None:
                target_conn_id = binding.decision_connection_id
                target_model_id = target_model_id or binding.decision_model_id
                source = "workspace_binding"

        if target_conn_id is not None:
            if self._service is None or workspace_id is None or principal_id is None:
                raise IdentityError(
                    ErrorCode.CAPABILITY_UNAVAILABLE,
                    "Thiếu ngữ cảnh workspace để phân giải kết nối Decision",
                )
            spec, secret = await self._service.resolve_connection_secret(
                workspace_id=workspace_id,
                principal_id=principal_id,
                connection_id=target_conn_id,
            )
            if ProviderRole.DECISION not in spec.roles:
                raise IdentityError(ErrorCode.CAPABILITY_MISMATCH, "Kết nối không hỗ trợ vai trò Decision")
            resolved_model_id = target_model_id or spec.default_model
            if not resolved_model_id:
                raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối Decision chưa có model mặc định")
            mode = (
                DecisionMode.NATIVE_SYSTEMONE
                if spec.driver is WireProtocol.GOOGLE_GEMINI and is_google_native_decision_model(resolved_model_id)
                else (spec.decision_mode or default_decision_mode(spec.driver))
            )
            model = create_decision_from_connection(
                spec,
                api_key=secret,
                model_id=resolved_model_id,
                client=active_client,
                ledger=ledger,
            )
            return ResolvedDecision(
                model=model,
                provider_id=spec.provider_id,
                connection_id=spec.connection_id,
                model_id=resolved_model_id,
                driver=spec.driver,
                decision_mode=mode,
                source=source,
            )

        return self._resolve_decision_from_env(model_id=target_model_id, ledger=ledger, client=active_client)

    async def resolve_pair(
        self,
        *,
        workspace_id: UUID | None = None,
        principal_id: UUID | None = None,
        llm_connection_id: UUID | None = None,
        llm_model_id: str | None = None,
        decision_connection_id: UUID | None = None,
        decision_model_id: str | None = None,
        ledger: CallLedgerPort | None = None,
        client: httpx.AsyncClient | None = None,
        image_loader=None,
        require_llm: bool = False,
        require_decision: bool = False,
    ) -> tuple[ResolvedGenerative | None, ResolvedDecision | None]:
        llm: ResolvedGenerative | None = None
        decision: ResolvedDecision | None = None
        try:
            llm = await self.resolve_llm(
                workspace_id=workspace_id,
                principal_id=principal_id,
                connection_id=llm_connection_id,
                model_id=llm_model_id,
                ledger=ledger,
                client=client,
                image_loader=image_loader,
            )
        except IdentityError:
            if require_llm:
                raise
        try:
            decision = await self.resolve_decision(
                workspace_id=workspace_id,
                principal_id=principal_id,
                connection_id=decision_connection_id,
                model_id=decision_model_id,
                ledger=ledger,
                client=client,
            )
        except IdentityError:
            if require_decision:
                raise
        return llm, decision

    def _resolve_llm_from_env(
        self,
        *,
        model_id: str | None,
        session_id: str | None = None,
        ledger: CallLedgerPort | None,
        client: httpx.AsyncClient | None,
        image_loader=None,
    ) -> ResolvedGenerative:
        environ = self._environ()
        for definition in list_providers(role=ProviderRole.LLM):
            if definition.is_custom or not definition.key_env:
                continue
            raw_key = (environ.get(definition.key_env) or "").strip()
            if not raw_key:
                continue
            base_url = (
                (environ.get(definition.base_url_env) if definition.base_url_env else None)
                or definition.default_base_url
                or ""
            ).strip()
            if not base_url:
                continue
            resolved_model = (
                (model_id or "").strip()
                or ((environ.get(definition.model_env) or "").strip() if definition.model_env else "")
                or (definition.curated_models[0].model_id if definition.curated_models else "")
            )
            if not resolved_model:
                continue
            route = ProviderRoute(definition.legacy_route) if definition.legacy_route else None
            model = create_generative_model(
                driver=definition.default_driver,
                base_url=base_url,
                model=resolved_model,
                api_key=SensitiveValue(raw_key),
                provider_id=definition.provider_id,
                route=route,
                session_id=session_id,
                auth_scheme=definition.auth_scheme,
                client=client,
                ledger=ledger,
                image_loader=image_loader,
            )
            return ResolvedGenerative(
                model=model,
                provider_id=definition.provider_id,
                connection_id=None,
                model_id=resolved_model,
                driver=definition.default_driver,
                source="env_fallback",
            )
        raise IdentityError(
            ErrorCode.CAPABILITY_UNAVAILABLE,
            "Chưa cấu hình kết nối LLM trong workspace hoặc biến môi trường",
        )

    def _resolve_decision_from_env(
        self,
        *,
        model_id: str | None,
        ledger: CallLedgerPort | None,
        client: httpx.AsyncClient | None,
    ) -> ResolvedDecision:
        environ = self._environ()
        for definition in list_providers(role=ProviderRole.DECISION):
            if definition.is_custom or not definition.key_env:
                continue
            raw_key = (environ.get(definition.key_env) or "").strip()
            if not raw_key:
                continue
            base_url = (
                (environ.get(definition.base_url_env) if definition.base_url_env else None)
                or definition.default_base_url
                or ""
            ).strip()
            if not base_url:
                continue
            resolved_model = (
                (model_id or "").strip()
                or ((environ.get(definition.model_env) or "").strip() if definition.model_env else "")
                or (definition.curated_models[0].model_id if definition.curated_models else "")
            )
            if not resolved_model:
                continue
            route = ProviderRoute(definition.legacy_route) if definition.legacy_route else None
            mode = (
                DecisionMode.NATIVE_SYSTEMONE
                if definition.default_driver is WireProtocol.GOOGLE_GEMINI
                and is_google_native_decision_model(resolved_model)
                else (definition.decision_mode or default_decision_mode(definition.default_driver))
            )
            model = create_decision_model(
                driver=definition.default_driver,
                base_url=base_url,
                model=resolved_model,
                api_key=SensitiveValue(raw_key),
                provider_id=definition.provider_id,
                route=route,
                decision_mode=mode,
                auth_scheme=definition.auth_scheme,
                client=client,
                ledger=ledger,
            )
            return ResolvedDecision(
                model=model,
                provider_id=definition.provider_id,
                connection_id=None,
                model_id=resolved_model,
                driver=definition.default_driver,
                decision_mode=mode,
                source="env_fallback",
            )
        raise IdentityError(
            ErrorCode.CAPABILITY_UNAVAILABLE,
            "Chưa cấu hình kết nối Decision trong workspace hoặc biến môi trường",
        )
