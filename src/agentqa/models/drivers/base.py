from __future__ import annotations

import base64
from collections.abc import Mapping
from typing import Any

import httpx

from agentqa.contracts.canonical import digest_artifact_bytes
from agentqa.contracts.errors import ErrorCode
from agentqa.contracts.models import GenerationImagePart
from agentqa.contracts.providers import AuthScheme
from agentqa.contracts.values import SensitiveValue
from agentqa.models.wire import ImageLoader, ImagePayload, ModelTransportError, authorization_header, user_agent


def build_auth_headers(
    api_key: SensitiveValue,
    *,
    auth_scheme: AuthScheme = AuthScheme.BEARER,
    auth_header_name: str | None = None,
    extra_headers: Mapping[str, str] | None = None,
) -> dict[str, str]:
    headers: dict[str, str] = {
        "content-type": "application/json",
        "user-agent": user_agent(),
    }
    secret = api_key.reveal()
    if auth_scheme is AuthScheme.NONE:
        pass
    elif auth_scheme is AuthScheme.BEARER:
        headers["authorization"] = authorization_header(secret)
    elif auth_scheme is AuthScheme.GOOGLE_API_KEY:
        headers["x-goog-api-key"] = secret
    elif auth_scheme is AuthScheme.ANTHROPIC_API_KEY:
        headers["x-api-key"] = secret
    elif auth_scheme is AuthScheme.CUSTOM_HEADER:
        header_name = (auth_header_name or "authorization").strip().lower()
        if not header_name:
            raise ModelTransportError(ErrorCode.INPUT_INVALID, "Tên header xác thực tùy biến không được rỗng")
        headers[header_name] = secret
    else:
        raise ModelTransportError(ErrorCode.INPUT_INVALID, f"Auth scheme không hỗ trợ: {auth_scheme}")
    if extra_headers:
        for key, value in extra_headers.items():
            headers[key.lower()] = value
    return headers


def load_verified_image(part: GenerationImagePart, image_loader: ImageLoader | None) -> tuple[ImagePayload, str]:
    if image_loader is None:
        raise ModelTransportError(
            ErrorCode.CAPABILITY_UNAVAILABLE,
            "Route chưa có image loader được cấu hình",
        )
    try:
        payload = image_loader(part.ref)
    except (KeyError, OSError) as error:
        raise ModelTransportError(ErrorCode.CAPABILITY_UNAVAILABLE, f"Không đọc được image ref '{part.ref}'") from error
    if digest_artifact_bytes(payload.data) != part.sha256:
        raise ModelTransportError(ErrorCode.INPUT_INVALID, f"Image ref '{part.ref}' không khớp digest")
    encoded = base64.b64encode(payload.data).decode("ascii")
    return payload, encoded


def parse_response_json_object(response: httpx.Response, *, driver_label: str) -> dict[str, Any]:
    try:
        payload = response.json()
    except ValueError as error:
        raise ModelTransportError(
            ErrorCode.PROVIDER_SCHEMA, f"{driver_label} response không phải JSON hợp lệ"
        ) from error
    if not isinstance(payload, dict):
        raise ModelTransportError(ErrorCode.PROVIDER_SCHEMA, f"{driver_label} response phải là JSON object")
    return payload
