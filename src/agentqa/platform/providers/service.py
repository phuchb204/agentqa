from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import httpx
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.providers import (
    AuthScheme,
    ConnectionStatus,
    DecisionMode,
    ProviderCapabilitiesReceipt,
    ProviderConnectionSpec,
    ProviderDefinition,
    ProviderRole,
    WireProtocol,
    WorkspaceModelBinding,
)
from agentqa.contracts.values import SensitiveValue
from agentqa.models.catalog import default_decision_mode, get_provider, list_providers
from agentqa.models.wire import ModelTransportError
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.probe import (
    format_key_hint,
    probe_provider_connection,
    validate_provider_base_url,
)
from agentqa.platform.security.credentials import CredentialService
from agentqa.platform.security.egress import EgressDenied, Resolver
from agentqa.platform.security.taint import SecurityError, TaintRegistry
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.repositories import ProviderRepository
from agentqa.platform.storage.scope import set_scope


def _row_to_connection(row: Any) -> ProviderConnectionSpec:
    receipt_data = row.capabilities_receipt
    receipt = ProviderCapabilitiesReceipt.model_validate(receipt_data) if isinstance(receipt_data, dict) else None
    return ProviderConnectionSpec(
        connection_id=row.id,
        workspace_id=row.workspace_id,
        provider_id=row.provider_id,
        label=row.label,
        driver=WireProtocol(row.driver),
        roles=[ProviderRole(item) for item in (row.roles or [])],
        base_url=row.base_url,
        credential_ref=row.credential_ref,
        key_hint=row.key_hint,
        auth_scheme=AuthScheme(row.auth_scheme),
        auth_header_name=row.auth_header_name,
        custom_headers_meta=list(row.custom_headers_meta or []),
        enabled_models=list(row.enabled_models or []),
        default_model=row.default_model,
        decision_mode=DecisionMode(row.decision_mode) if row.decision_mode else None,
        status=ConnectionStatus(row.status),
        last_checked_at=row.last_checked_at,
        capabilities_receipt=receipt,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _row_to_binding(workspace_id: UUID, row: Any | None) -> WorkspaceModelBinding:
    if row is None:
        return WorkspaceModelBinding(workspace_id=workspace_id)
    return WorkspaceModelBinding(
        workspace_id=row.workspace_id,
        llm_connection_id=row.llm_connection_id,
        llm_model_id=row.llm_model_id,
        decision_connection_id=row.decision_connection_id,
        decision_model_id=row.decision_model_id,
        updated_at=row.updated_at,
    )


def _validate_roles_and_driver(
    *,
    definition: ProviderDefinition,
    driver: WireProtocol,
    roles: Sequence[ProviderRole],
    decision_mode: DecisionMode | None,
) -> tuple[list[ProviderRole], DecisionMode | None]:
    allowed_drivers = set(definition.supported_drivers or [definition.default_driver])
    if driver not in allowed_drivers:
        raise IdentityError(
            ErrorCode.INPUT_INVALID,
            f"Provider '{definition.provider_id}' không hỗ trợ driver '{driver.value}'",
        )
    resolved_roles = list(dict.fromkeys(roles)) if roles else list(definition.roles)
    if not resolved_roles:
        raise IdentityError(ErrorCode.INPUT_INVALID, "Phải chọn ít nhất một vai trò (llm hoặc decision)")
    allowed_roles = set(definition.roles)
    invalid_roles = [role for role in resolved_roles if role not in allowed_roles]
    if invalid_roles:
        raise IdentityError(
            ErrorCode.INPUT_INVALID,
            f"Provider '{definition.provider_id}' không hỗ trợ vai trò {[r.value for r in invalid_roles]}",
        )
    if driver is WireProtocol.SYSTEMONE and ProviderRole.LLM in resolved_roles:
        raise IdentityError(ErrorCode.INPUT_INVALID, "Driver 'systemone' chỉ hỗ trợ vai trò decision")
    resolved_mode: DecisionMode | None = decision_mode
    if ProviderRole.DECISION in resolved_roles:
        expected_mode = default_decision_mode(driver)
        if resolved_mode is None:
            resolved_mode = definition.decision_mode or expected_mode
        if resolved_mode is not expected_mode:
            raise IdentityError(
                ErrorCode.INPUT_INVALID,
                f"Driver '{driver.value}' yêu cầu decision_mode='{expected_mode.value}'",
            )
    else:
        resolved_mode = None
    return resolved_roles, resolved_mode


class ProviderService:
    def __init__(
        self,
        engine: AsyncEngine,
        *,
        credentials: CredentialService,
        taint: TaintRegistry | None = None,
        http_client: httpx.AsyncClient | None = None,
        allow_private_hosts: bool = False,
        dns_resolver: Resolver | None = None,
    ) -> None:
        self._factory = create_session_factory(engine)
        self._credentials = credentials
        self._taint = taint
        self._http_client = http_client
        self._allow_private_hosts = allow_private_hosts
        self._dns_resolver = dns_resolver

    def list_catalog(self, *, role: ProviderRole | None = None) -> list[ProviderDefinition]:
        return list_providers(role=role)

    async def list_connections(self, *, workspace_id: UUID, principal_id: UUID) -> list[ProviderConnectionSpec]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            rows = await repo.list_connections(workspace_id=workspace_id)
            return [_row_to_connection(row) for row in rows]

    async def get_connection(
        self, *, workspace_id: UUID, principal_id: UUID, connection_id: UUID
    ) -> ProviderConnectionSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            row = await repo.get_connection(workspace_id=workspace_id, connection_id=connection_id)
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
            return _row_to_connection(row)

    async def create_connection(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        actor: str,
        provider_id: str,
        label: str,
        api_key: str,
        driver: WireProtocol | None = None,
        roles: Sequence[ProviderRole] | None = None,
        base_url: str | None = None,
        auth_scheme: AuthScheme | None = None,
        auth_header_name: str | None = None,
        custom_headers_meta: Sequence[str] = (),
        enabled_models: Sequence[str] = (),
        default_model: str | None = None,
        decision_mode: DecisionMode | None = None,
    ) -> ProviderConnectionSpec:
        try:
            definition = get_provider(provider_id)
        except ModelTransportError as exc:
            raise IdentityError(
                ErrorCode.INPUT_INVALID, f"Provider '{provider_id}' không tồn tại trong catalog"
            ) from exc
        if not label.strip():
            raise IdentityError(ErrorCode.INPUT_INVALID, "Tên kết nối không được rỗng")

        resolved_auth = auth_scheme or definition.auth_scheme
        if resolved_auth is not AuthScheme.NONE and not api_key.strip():
            raise IdentityError(ErrorCode.INPUT_INVALID, "API key không được rỗng")

        resolved_driver = driver or definition.default_driver
        resolved_roles, resolved_mode = _validate_roles_and_driver(
            definition=definition,
            driver=resolved_driver,
            roles=roles or definition.roles,
            decision_mode=decision_mode,
        )
        raw_base_url = (base_url or definition.default_base_url or "").strip()
        if not raw_base_url:
            raise IdentityError(ErrorCode.INPUT_INVALID, "Base URL bắt buộc với provider này")
        try:
            validated_url = validate_provider_base_url(
                raw_base_url,
                allow_private_hosts=self._allow_private_hosts or definition.provider_id == "ollama",
                resolver=self._dns_resolver,
            )
        except EgressDenied as exc:
            raise IdentityError(ErrorCode.PERMISSION_DENIED, exc.reason) from exc

        resolved_header = auth_header_name or (
            definition.auth_header if resolved_auth is AuthScheme.CUSTOM_HEADER else None
        )
        models = list(dict.fromkeys(m.strip() for m in enabled_models if m.strip()))
        if not models and definition.curated_models:
            models = [m.model_id for m in definition.curated_models]
        resolved_default_model = (default_model or "").strip() or (models[0] if models else None)

        connection_id = uuid4()
        credential_ref = f"provider:{connection_id}"
        secret_plaintext = api_key if resolved_auth is not AuthScheme.NONE else (api_key.strip() or "ollama-local")
        key_hint = format_key_hint(api_key) if resolved_auth is not AuthScheme.NONE else "local"
        if self._taint is not None and resolved_auth is not AuthScheme.NONE:
            self._taint.register(api_key)

        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            try:
                await self._credentials.create_envelope(
                    session,
                    workspace_id=workspace_id,
                    credential_ref=credential_ref,
                    plaintext=secret_plaintext,
                    actor=actor,
                )
            except SecurityError as exc:
                raise IdentityError(exc.code, exc.message) from exc
            repo = ProviderRepository(session)
            row = await repo.insert_connection(
                {
                    "id": connection_id,
                    "workspace_id": workspace_id,
                    "provider_id": definition.provider_id,
                    "label": label.strip(),
                    "driver": resolved_driver.value,
                    "roles": [r.value for r in resolved_roles],
                    "base_url": validated_url,
                    "credential_ref": credential_ref,
                    "key_hint": key_hint,
                    "auth_scheme": resolved_auth.value,
                    "auth_header_name": resolved_header,
                    "custom_headers_meta": list(dict.fromkeys(h.strip() for h in custom_headers_meta if h.strip())),
                    "enabled_models": models,
                    "default_model": resolved_default_model,
                    "decision_mode": resolved_mode.value if resolved_mode else None,
                    "status": ConnectionStatus.ACTIVE.value,
                }
            )
            return _row_to_connection(row)

    async def update_connection(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        connection_id: UUID,
        label: str | None = None,
        base_url: str | None = None,
        enabled_models: Sequence[str] | None = None,
        default_model: str | None = None,
        status: ConnectionStatus | None = None,
        custom_headers_meta: Sequence[str] | None = None,
    ) -> ProviderConnectionSpec:
        updates: dict[str, Any] = {}
        if label is not None:
            if not label.strip():
                raise IdentityError(ErrorCode.INPUT_INVALID, "Tên kết nối không được rỗng")
            updates["label"] = label.strip()
        if base_url is not None:
            try:
                updates["base_url"] = validate_provider_base_url(
                    base_url,
                    allow_private_hosts=self._allow_private_hosts,
                    resolver=self._dns_resolver,
                )
            except EgressDenied as exc:
                raise IdentityError(ErrorCode.PERMISSION_DENIED, exc.reason) from exc
        if enabled_models is not None:
            updates["enabled_models"] = list(dict.fromkeys(m.strip() for m in enabled_models if m.strip()))
        if default_model is not None:
            updates["default_model"] = default_model.strip() or None
        if status is not None:
            updates["status"] = status.value
        if custom_headers_meta is not None:
            updates["custom_headers_meta"] = list(dict.fromkeys(h.strip() for h in custom_headers_meta if h.strip()))

        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            if not updates:
                existing = await repo.get_connection(workspace_id=workspace_id, connection_id=connection_id)
                if existing is None:
                    raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
                return _row_to_connection(existing)
            row = await repo.update_connection(
                workspace_id=workspace_id,
                connection_id=connection_id,
                values=updates,
            )
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
            return _row_to_connection(row)

    async def rotate_connection_key(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        connection_id: UUID,
        api_key: str,
        actor: str,
    ) -> ProviderConnectionSpec:
        if not api_key.strip():
            raise IdentityError(ErrorCode.INPUT_INVALID, "API key mới không được rỗng")
        if self._taint is not None:
            self._taint.register(api_key)
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            row = await repo.get_connection(workspace_id=workspace_id, connection_id=connection_id)
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
            credential_ref = row.credential_ref or f"provider:{connection_id}"
            try:
                await self._credentials.rotate(
                    session,
                    workspace_id=workspace_id,
                    credential_ref=credential_ref,
                    plaintext=api_key,
                    actor=actor,
                )
            except SecurityError as exc:
                raise IdentityError(exc.code, exc.message) from exc
            updated = await repo.update_connection(
                workspace_id=workspace_id,
                connection_id=connection_id,
                values={
                    "credential_ref": credential_ref,
                    "key_hint": format_key_hint(api_key),
                    "status": ConnectionStatus.ACTIVE.value,
                },
            )
            return _row_to_connection(updated)

    async def revoke_connection(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        connection_id: UUID,
        reason: str,
        actor: str,
    ) -> ProviderConnectionSpec:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            row = await repo.get_connection(workspace_id=workspace_id, connection_id=connection_id)
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
            if row.credential_ref:
                await self._credentials.revoke_reference(
                    session,
                    workspace_id=workspace_id,
                    credential_ref=row.credential_ref,
                    reason=reason or "provider_connection_revoked",
                    actor=actor,
                )
            updated = await repo.update_connection(
                workspace_id=workspace_id,
                connection_id=connection_id,
                values={
                    "status": ConnectionStatus.DISABLED.value,
                    "key_hint": None,
                },
            )
            return _row_to_connection(updated)

    async def resolve_connection_secret(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        connection_id: UUID,
    ) -> tuple[ProviderConnectionSpec, SensitiveValue]:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            row = await repo.get_connection(workspace_id=workspace_id, connection_id=connection_id)
            if row is None:
                raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối provider")
            spec = _row_to_connection(row)
            if spec.status is ConnectionStatus.DISABLED:
                raise IdentityError(ErrorCode.PERMISSION_DENIED, "Kết nối provider đã bị thu hồi hoặc vô hiệu hoá")
            if not spec.credential_ref:
                raise IdentityError(ErrorCode.CAPABILITY_UNAVAILABLE, "Kết nối provider chưa có credential")
            cred_row = (
                await session.execute(
                    sa.select(tables.credential_records.c.id, tables.credential_records.c.version)
                    .where(
                        tables.credential_records.c.workspace_id == workspace_id,
                        tables.credential_records.c.credential_ref == spec.credential_ref,
                        tables.credential_records.c.status == "active",
                    )
                    .order_by(tables.credential_records.c.version.desc())
                    .limit(1)
                )
            ).one_or_none()
            if cred_row is None:
                raise IdentityError(ErrorCode.CAPABILITY_UNAVAILABLE, "Credential của kết nối không còn hiệu lực")
            try:
                secret = await self._credentials.resolve(
                    session,
                    workspace_id=workspace_id,
                    credential_id=cred_row.id,
                    version=cred_row.version,
                )
            except SecurityError as exc:
                raise IdentityError(exc.code, exc.message) from exc
            return spec, secret

    async def probe_connection(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        connection_id: UUID,
        client: httpx.AsyncClient | None = None,
    ) -> tuple[ProviderConnectionSpec, ProviderCapabilitiesReceipt]:
        spec, secret = await self.resolve_connection_secret(
            workspace_id=workspace_id,
            principal_id=principal_id,
            connection_id=connection_id,
        )
        try:
            receipt = await probe_provider_connection(
                spec,
                api_key=secret,
                client=client or self._http_client,
                allow_private_hosts=self._allow_private_hosts or spec.provider_id == "ollama",
                resolver=self._dns_resolver,
            )
        except EgressDenied as exc:
            raise IdentityError(ErrorCode.PERMISSION_DENIED, exc.reason) from exc

        now = receipt.checked_at or datetime.now(UTC)
        new_status = ConnectionStatus.ACTIVE if receipt.ok else ConnectionStatus.ERROR
        updates: dict[str, Any] = {
            "last_checked_at": now,
            "capabilities_receipt": receipt.model_dump(mode="json"),
            "status": new_status.value,
        }
        if receipt.discovered_models:
            merged_models = list(dict.fromkeys([*spec.enabled_models, *receipt.discovered_models]))
            if merged_models != list(spec.enabled_models):
                updates["enabled_models"] = merged_models
            if not spec.default_model:
                updates["default_model"] = receipt.discovered_models[0]

        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            updated = await repo.update_connection(
                workspace_id=workspace_id,
                connection_id=connection_id,
                values=updates,
            )
            return _row_to_connection(updated), receipt

    async def get_bindings(self, *, workspace_id: UUID, principal_id: UUID) -> WorkspaceModelBinding:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            row = await repo.get_bindings(workspace_id=workspace_id)
            return _row_to_binding(workspace_id, row)

    async def set_bindings(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        llm_connection_id: UUID | None = None,
        llm_model_id: str | None = None,
        decision_connection_id: UUID | None = None,
        decision_model_id: str | None = None,
    ) -> WorkspaceModelBinding:
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            repo = ProviderRepository(session)
            resolved_llm_model = (
                llm_model_id.strip() if isinstance(llm_model_id, str) and llm_model_id.strip() else None
            )
            resolved_dec_model = (
                decision_model_id.strip() if isinstance(decision_model_id, str) and decision_model_id.strip() else None
            )
            if llm_connection_id is not None:
                llm_row = await repo.get_connection(workspace_id=workspace_id, connection_id=llm_connection_id)
                if llm_row is None:
                    raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối LLM trong workspace")
                llm_spec = _row_to_connection(llm_row)
                if llm_spec.status is ConnectionStatus.DISABLED:
                    raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối LLM đang bị vô hiệu hoá")
                if ProviderRole.LLM not in llm_spec.roles:
                    raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối đã chọn không hỗ trợ vai trò LLM")
                if resolved_llm_model is None:
                    resolved_llm_model = llm_spec.default_model
            if decision_connection_id is not None:
                dec_row = await repo.get_connection(workspace_id=workspace_id, connection_id=decision_connection_id)
                if dec_row is None:
                    raise IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy kết nối Decision trong workspace")
                dec_spec = _row_to_connection(dec_row)
                if dec_spec.status is ConnectionStatus.DISABLED:
                    raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối Decision đang bị vô hiệu hoá")
                if ProviderRole.DECISION not in dec_spec.roles:
                    raise IdentityError(ErrorCode.INPUT_INVALID, "Kết nối đã chọn không hỗ trợ vai trò Decision")
                if resolved_dec_model is None:
                    resolved_dec_model = dec_spec.default_model
            row = await repo.upsert_bindings(
                workspace_id=workspace_id,
                llm_connection_id=llm_connection_id,
                llm_model_id=resolved_llm_model,
                decision_connection_id=decision_connection_id,
                decision_model_id=resolved_dec_model,
            )
            return _row_to_binding(workspace_id, row)
