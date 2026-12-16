from __future__ import annotations

import ipaddress
import time
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx

from agentqa.contracts.providers import (
    AuthScheme,
    ProviderCapabilitiesReceipt,
    ProviderConnectionSpec,
    WireProtocol,
)
from agentqa.contracts.values import SensitiveValue
from agentqa.models.catalog import get_provider
from agentqa.models.wire import ModelTransportError, user_agent
from agentqa.platform.security.egress import EgressDenied, Resolver, is_literal_address, system_resolver

ALLOWED_PROVIDER_SCHEMES = frozenset({"http", "https"})
BLOCKED_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "ip6-loopback",
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
        "instance-data",
    }
)
BLOCKED_HOSTNAME_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa")
ANTHROPIC_VERSION = "2023-06-01"


def format_key_hint(raw_key: str) -> str:
    stripped = raw_key.strip()
    if len(stripped) >= 4:
        return f"••••{stripped[-4:]}"
    return "••••"


def _is_blocked_ip(address: str) -> bool:
    cleaned = address.strip()
    if "%" in cleaned:
        cleaned = cleaned.split("%", 1)[0]
    try:
        ip = ipaddress.ip_address(cleaned)
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return _is_blocked_ip(str(ip.ipv4_mapped))
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    )


def validate_provider_base_url(
    base_url: str,
    *,
    allow_private_hosts: bool = False,
    resolver: Resolver | None = None,
    resolve_dns: bool = False,
) -> str:
    cleaned = base_url.strip()
    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_PROVIDER_SCHEMES:
        raise EgressDenied(f"scheme '{parts.scheme}' không được phép cho provider base_url")
    if parts.username is not None or parts.password is not None:
        raise EgressDenied("provider base_url không được chứa thông tin xác thực nhúng trong URL")
    host = (parts.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise EgressDenied("provider base_url thiếu hostname hợp lệ")
    if not allow_private_hosts:
        if host in BLOCKED_HOSTNAMES or any(host.endswith(suffix) for suffix in BLOCKED_HOSTNAME_SUFFIXES):
            raise EgressDenied(f"hostname nội bộ '{host}' bị chặn bởi SSRF guard")
        if is_literal_address(host):
            if _is_blocked_ip(host):
                raise EgressDenied(f"địa chỉ IP nội bộ/không công khai '{host}' bị chặn bởi SSRF guard")
        elif resolver is not None or resolve_dns:
            active_resolver = resolver or system_resolver
            try:
                resolved = list(active_resolver(host))
            except OSError as exc:
                raise EgressDenied(f"DNS resolution thất bại cho '{host}': {exc}") from exc
            if not resolved:
                raise EgressDenied(f"DNS resolution không trả địa chỉ nào cho '{host}'")
            blocked = [addr for addr in resolved if _is_blocked_ip(addr)]
            if blocked:
                raise EgressDenied(f"hostname '{host}' phân giải tới địa chỉ nội bộ bị chặn {blocked}")
    return cleaned.rstrip("/")


def _auth_headers(connection: ProviderConnectionSpec, api_key: SensitiveValue) -> dict[str, str]:
    headers: dict[str, str] = {"user-agent": user_agent(), "accept": "application/json"}
    secret = api_key.reveal()
    if connection.auth_scheme is AuthScheme.NONE:
        return headers
    if connection.auth_scheme is AuthScheme.BEARER:
        headers["authorization"] = f"Bearer {secret}"
    elif connection.auth_scheme is AuthScheme.GOOGLE_API_KEY:
        headers["x-goog-api-key"] = secret
    elif connection.auth_scheme is AuthScheme.ANTHROPIC_API_KEY:
        headers["x-api-key"] = secret
        headers["anthropic-version"] = ANTHROPIC_VERSION
    elif connection.auth_scheme is AuthScheme.CUSTOM_HEADER:
        header_name = (connection.auth_header_name or "x-api-key").strip()
        headers[header_name] = secret
    return headers


EXCLUDED_MODEL_SUBSTRINGS = (
    "-tts",
    "embedding",
    "imagen",
    "veo-",
    "lyria-",
    "transcribe",
    "robotics",
    "nano-banana",
    "-image",
)


def _is_usable_discovered_model(model_id: str) -> bool:
    lower = model_id.lower()
    return not any(token in lower for token in EXCLUDED_MODEL_SUBSTRINGS)


def _extract_models(driver: WireProtocol, payload: object) -> list[str]:
    if not isinstance(payload, dict):
        return []
    models: list[str] = []
    if driver is WireProtocol.GOOGLE_GEMINI:
        raw_items = payload.get("models")
        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, dict) and isinstance(item.get("name"), str):
                    name = item["name"].removeprefix("models/").strip()
                    if name and _is_usable_discovered_model(name):
                        models.append(name)
        return models
    raw_items = payload.get("data")
    if not isinstance(raw_items, list):
        raw_items = payload.get("models")
    if isinstance(raw_items, list):
        for item in raw_items:
            if isinstance(item, dict):
                mid = item.get("id") or item.get("name")
                if isinstance(mid, str) and mid.strip() and _is_usable_discovered_model(mid.strip()):
                    models.append(mid.strip())
            elif isinstance(item, str) and item.strip() and _is_usable_discovered_model(item.strip()):
                models.append(item.strip())
    return models


def _sanitize_error(message: str, api_key: SensitiveValue) -> str:
    secret = api_key.reveal()
    if secret and secret in message:
        return message.replace(secret, "[REDACTED]")
    return message


async def _probe_systemone(
    client: httpx.AsyncClient,
    *,
    systemone_url: str,
    headers: dict[str, str],
    model_id: str,
    vision: bool,
    context_window: int | None,
    started: float,
) -> ProviderCapabilitiesReceipt:
    ping = await client.post(
        systemone_url,
        headers={**headers, "content-type": "application/json"},
        json={
            "model": model_id,
            "state": "ping",
            "questions": {
                "ok": {
                    "type": "choice",
                    "instructions": "Confirm service readiness",
                    "criteria": {"yes": "ready", "no": "not ready"},
                }
            },
        },
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    ok = 200 <= ping.status_code < 300
    return ProviderCapabilitiesReceipt(
        vision=vision,
        structured_output=True,
        tool_calling=False,
        context_window=context_window,
        latency_ms=latency_ms,
        discovered_models=[],
        checked_at=datetime.now(UTC),
        ok=ok,
        error=None if ok else f"HTTP {ping.status_code}",
    )


async def probe_provider_connection(
    connection: ProviderConnectionSpec,
    *,
    api_key: SensitiveValue,
    client: httpx.AsyncClient | None = None,
    allow_private_hosts: bool = False,
    resolver: Resolver | None = None,
    timeout: float = 15.0,
) -> ProviderCapabilitiesReceipt:
    effective_allow_private = allow_private_hosts or connection.provider_id == "ollama"
    base_url = validate_provider_base_url(
        connection.base_url,
        allow_private_hosts=effective_allow_private,
        resolver=resolver,
        resolve_dns=True,
    )
    try:
        definition = get_provider(connection.provider_id)
    except ModelTransportError:
        definition = None
    default_vision = connection.driver in (
        WireProtocol.OPENAI_CHAT,
        WireProtocol.GOOGLE_GEMINI,
        WireProtocol.ANTHROPIC_MESSAGES,
    )
    default_structured = connection.driver in (
        WireProtocol.OPENAI_CHAT,
        WireProtocol.GOOGLE_GEMINI,
        WireProtocol.ANTHROPIC_MESSAGES,
    )
    default_tools = connection.driver in (
        WireProtocol.OPENAI_CHAT,
        WireProtocol.GOOGLE_GEMINI,
        WireProtocol.ANTHROPIC_MESSAGES,
    )
    context_window: int | None = None
    if definition is not None and definition.curated_models:
        context_window = definition.curated_models[0].context_window

    headers = _auth_headers(connection, api_key)
    models_url = f"{base_url}/models"
    systemone_url = base_url if base_url.endswith("/systemone") else f"{base_url}/systemone"
    systemone_model = (
        connection.default_model
        or (definition.curated_models[0].model_id if definition is not None and definition.curated_models else None)
        or "jev-latest"
    )
    systemone_vision = False
    if definition is not None:
        matched_model = next(
            (item for item in definition.curated_models if item.model_id == systemone_model),
            None,
        )
        if matched_model is not None:
            systemone_vision = matched_model.supports_vision
            if matched_model.context_window is not None:
                context_window = matched_model.context_window
    started = time.perf_counter()
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=timeout)
    try:
        skip_models_discovery = (
            connection.driver is WireProtocol.SYSTEMONE
            and definition is not None
            and not definition.supports_model_discovery
        )
        if skip_models_discovery:
            return await _probe_systemone(
                active_client,
                systemone_url=systemone_url,
                headers=headers,
                model_id=systemone_model,
                vision=systemone_vision,
                context_window=context_window,
                started=started,
            )
        response = await active_client.get(models_url, headers=headers)
        latency_ms = int((time.perf_counter() - started) * 1000)
        if 200 <= response.status_code < 300:
            try:
                body = response.json()
            except ValueError:
                body = {}
            discovered = _extract_models(connection.driver, body)
            return ProviderCapabilitiesReceipt(
                vision=default_vision,
                structured_output=default_structured,
                tool_calling=default_tools,
                context_window=context_window,
                latency_ms=latency_ms,
                discovered_models=discovered,
                checked_at=datetime.now(UTC),
                ok=True,
                error=None,
            )
        if connection.driver is WireProtocol.SYSTEMONE and response.status_code in (404, 405):
            return await _probe_systemone(
                active_client,
                systemone_url=systemone_url,
                headers=headers,
                model_id=systemone_model,
                vision=systemone_vision,
                context_window=context_window,
                started=started,
            )
        return ProviderCapabilitiesReceipt(
            vision=default_vision,
            structured_output=default_structured,
            tool_calling=default_tools,
            context_window=context_window,
            latency_ms=latency_ms,
            discovered_models=[],
            checked_at=datetime.now(UTC),
            ok=False,
            error=f"HTTP {response.status_code}",
        )
    except Exception as exc:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return ProviderCapabilitiesReceipt(
            vision=default_vision,
            structured_output=default_structured,
            tool_calling=default_tools,
            context_window=context_window,
            latency_ms=latency_ms,
            discovered_models=[],
            checked_at=datetime.now(UTC),
            ok=False,
            error=_sanitize_error(str(exc), api_key),
        )
    finally:
        if owns_client:
            await active_client.aclose()
