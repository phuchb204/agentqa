from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import httpx
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from agentqa.contracts.agent_runtime import (
    McpDiscoveredTool,
    McpServerSpec,
    McpServerStatus,
    McpTransport,
    ToolRiskLevel,
)
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.values import SensitiveValue
from agentqa.models.wire import user_agent
from agentqa.platform.chat.repository import AgentRuntimeRepository
from agentqa.platform.identity.models import IdentityError
from agentqa.platform.providers.probe import format_key_hint, validate_provider_base_url
from agentqa.platform.security.credentials import CredentialService
from agentqa.platform.security.egress import EgressDenied, Resolver
from agentqa.platform.security.taint import SecurityError, TaintRegistry
from agentqa.platform.storage import tables
from agentqa.platform.storage.database import create_session_factory
from agentqa.platform.storage.scope import set_scope

NON_SLUG_RE = re.compile(r"[^a-z0-9_]+")


def normalize_server_slug(name: str) -> str:
    slug = NON_SLUG_RE.sub("_", name.strip().lower()).strip("_")
    return slug or "server"


def namespaced_mcp_tool(server_name: str, tool_name: str) -> str:
    return f"mcp.{normalize_server_slug(server_name)}.{tool_name.strip()}"


def validate_mcp_url(
    url: str,
    *,
    allow_private_hosts: bool = False,
    resolver: Resolver | None = None,
    resolve_dns: bool = False,
) -> str:
    try:
        return validate_provider_base_url(
            url,
            allow_private_hosts=allow_private_hosts,
            resolver=resolver,
            resolve_dns=resolve_dns,
        )
    except EgressDenied as exc:
        raise IdentityError(ErrorCode.PERMISSION_DENIED, exc.reason) from exc


class McpClientService:
    def __init__(
        self,
        engine: AsyncEngine,
        *,
        repository: AgentRuntimeRepository,
        credentials: CredentialService,
        taint: TaintRegistry | None = None,
        http_client: httpx.AsyncClient | None = None,
        allow_private_hosts: bool = False,
        dns_resolver: Resolver | None = None,
    ) -> None:
        self._factory = create_session_factory(engine)
        self._repo = repository
        self._credentials = credentials
        self._taint = taint
        self._http_client = http_client
        self._allow_private_hosts = allow_private_hosts
        self._dns_resolver = dns_resolver

    def _validate_url(self, url: str, *, resolve_dns: bool | None = None) -> str:
        should_resolve = (not self._allow_private_hosts) if resolve_dns is None else resolve_dns
        return validate_mcp_url(
            url,
            allow_private_hosts=self._allow_private_hosts,
            resolver=self._dns_resolver,
            resolve_dns=should_resolve,
        )

    async def register_server(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        name: str,
        transport: McpTransport,
        url: str,
        auth_token: str | None = None,
        custom_headers_meta: list[str] | None = None,
        enabled: bool = True,
    ) -> McpServerSpec:
        if transport not in (McpTransport.STREAMABLE_HTTP, McpTransport.SSE):
            raise IdentityError(ErrorCode.INPUT_INVALID, "Chỉ hỗ trợ remote MCP transport (streamable_http hoặc sse)")
        clean_url = self._validate_url(url, resolve_dns=self._dns_resolver is not None)
        credential_ref: str | None = None
        key_hint: str | None = None
        if auth_token and auth_token.strip():
            raw_token = auth_token.strip()
            if self._taint is not None:
                self._taint.register(raw_token)
            key_hint = format_key_hint(raw_token)
            credential_ref = f"mcp:{normalize_server_slug(name)}:{uuid4()}"
            async with self._factory() as session, session.begin():
                await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
                try:
                    await self._credentials.create_envelope(
                        session,
                        workspace_id=workspace_id,
                        credential_ref=credential_ref,
                        plaintext=raw_token,
                        actor=str(principal_id),
                    )
                except SecurityError as exc:
                    raise IdentityError(exc.code, exc.message) from exc
        return await self._repo.create_mcp_server(
            workspace_id=workspace_id,
            principal_id=principal_id,
            name=name,
            transport=transport,
            url=clean_url,
            credential_ref=credential_ref,
            key_hint=key_hint,
            custom_headers_meta=custom_headers_meta,
            enabled=enabled,
        )

    async def _resolve_token(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        credential_ref: str | None,
    ) -> SensitiveValue | None:
        if not credential_ref:
            return None
        async with self._factory() as session, session.begin():
            await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
            cred_row = (
                await session.execute(
                    sa.select(tables.credential_records.c.id, tables.credential_records.c.version)
                    .where(
                        tables.credential_records.c.workspace_id == workspace_id,
                        tables.credential_records.c.credential_ref == credential_ref,
                        tables.credential_records.c.status == "active",
                    )
                    .order_by(tables.credential_records.c.version.desc())
                    .limit(1)
                )
            ).one_or_none()
            if cred_row is None:
                raise IdentityError(ErrorCode.CAPABILITY_UNAVAILABLE, "Credential của MCP server không còn hiệu lực")
            try:
                return await self._credentials.resolve(
                    session,
                    workspace_id=workspace_id,
                    credential_id=cred_row.id,
                    version=cred_row.version,
                )
            except SecurityError as exc:
                raise IdentityError(exc.code, exc.message) from exc

    async def _rpc_call(
        self,
        *,
        server: McpServerSpec,
        workspace_id: UUID,
        principal_id: UUID,
        method: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        clean_url = self._validate_url(
            server.url,
            resolve_dns=(not self._allow_private_hosts)
            and (self._http_client is None or self._dns_resolver is not None),
        )
        headers: dict[str, str] = {
            "User-Agent": user_agent(),
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        secret = await self._resolve_token(
            workspace_id=workspace_id,
            principal_id=principal_id,
            credential_ref=server.credential_ref,
        )
        if secret is not None:
            headers["Authorization"] = f"Bearer {secret.reveal()}"

        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or {},
        }
        owns_client = self._http_client is None
        client = self._http_client or httpx.AsyncClient(timeout=20.0, follow_redirects=False)
        try:
            response = await client.post(clean_url, headers=headers, json=payload)
            if response.status_code >= 400:
                raise IdentityError(
                    ErrorCode.CAPABILITY_UNAVAILABLE,
                    f"MCP server '{server.name}' trả mã HTTP {response.status_code}",
                )
            content_type = response.headers.get("content-type", "")
            if "text/event-stream" in content_type or server.transport is McpTransport.SSE:
                data = _parse_sse_jsonrpc(response.text)
            else:
                data = response.json()
            if not isinstance(data, dict):
                raise IdentityError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Phản hồi MCP không hợp lệ")
            if data.get("error"):
                err = data["error"]
                message = err.get("message") if isinstance(err, dict) else str(err)
                raise IdentityError(ErrorCode.CAPABILITY_UNAVAILABLE, f"Lỗi MCP: {message}")
            result = data.get("result")
            return result if isinstance(result, dict) else {"value": result}
        finally:
            if owns_client:
                await client.aclose()

    async def sync_server(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        server_id: UUID,
    ) -> McpServerSpec:
        server = await self._repo.get_mcp_server(
            workspace_id=workspace_id,
            principal_id=principal_id,
            server_id=server_id,
        )
        try:
            result = await self._rpc_call(
                server=server,
                workspace_id=workspace_id,
                principal_id=principal_id,
                method="tools/list",
            )
            raw_tools = result.get("tools") or []
            discovered: list[McpDiscoveredTool] = []
            for item in raw_tools:
                if not isinstance(item, dict) or not item.get("name"):
                    continue
                tool_name = str(item["name"]).strip()
                discovered.append(
                    McpDiscoveredTool(
                        name=tool_name,
                        namespaced_name=namespaced_mcp_tool(server.name, tool_name),
                        description=str(item.get("description") or ""),
                        input_schema=item.get("inputSchema") if isinstance(item.get("inputSchema"), dict) else {},
                        risk_level=ToolRiskLevel.EXTERNAL,
                    )
                )
            return await self._repo.update_mcp_server(
                workspace_id=workspace_id,
                principal_id=principal_id,
                server_id=server_id,
                discovered_tools=discovered,
                status=McpServerStatus.ACTIVE,
                last_error=None,
                last_synced_at=datetime.now(UTC),
            )
        except Exception as exc:
            await self._repo.update_mcp_server(
                workspace_id=workspace_id,
                principal_id=principal_id,
                server_id=server_id,
                status=McpServerStatus.ERROR,
                last_error=str(exc),
                last_synced_at=datetime.now(UTC),
            )
            raise

    async def invoke_tool(
        self,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        namespaced_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        servers = await self._repo.list_mcp_servers(workspace_id=workspace_id, principal_id=principal_id)
        for server in servers:
            if not server.enabled:
                continue
            for tool in server.discovered_tools:
                if tool.namespaced_name == namespaced_name:
                    return await self._rpc_call(
                        server=server,
                        workspace_id=workspace_id,
                        principal_id=principal_id,
                        method="tools/call",
                        params={"name": tool.name, "arguments": arguments},
                    )
        raise IdentityError(ErrorCode.NOT_FOUND, f"Không tìm thấy công cụ MCP '{namespaced_name}'")


def _parse_sse_jsonrpc(body: str) -> dict[str, Any]:
    last_payload: dict[str, Any] | None = None
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("data:"):
            raw = stripped[5:].strip()
            if not raw or raw == "[DONE]":
                continue
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                last_payload = parsed
    if last_payload is not None:
        return last_payload
    try:
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    raise IdentityError(ErrorCode.PROVIDER_INVALID_OUTPUT, "Không đọc được gói JSON-RPC từ SSE stream MCP")
