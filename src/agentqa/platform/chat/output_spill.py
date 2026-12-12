from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from agentqa.platform.artifacts.service import ArtifactService

DEFAULT_SPILL_LIMIT_BYTES = 8 * 1024
DEFAULT_PREVIEW_CHARS = 2400


@dataclass(frozen=True)
class SpillResult:
    preview_text: str
    truncated: bool
    total_bytes: int
    shown_bytes: int
    artifact_id: UUID | None = None
    artifact_ref: str | None = None


def serialize_tool_output(payload: Any) -> tuple[str, str]:
    if isinstance(payload, str):
        return payload, "text/plain"
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str), "application/json"


class ToolOutputSpiller:
    def __init__(
        self,
        artifacts: ArtifactService | None = None,
        *,
        max_bytes: int = DEFAULT_SPILL_LIMIT_BYTES,
        preview_chars: int = DEFAULT_PREVIEW_CHARS,
    ) -> None:
        self._artifacts = artifacts
        self._max_bytes = max_bytes
        self._preview_chars = preview_chars

    @property
    def max_bytes(self) -> int:
        return self._max_bytes

    async def process(
        self,
        payload: Any,
        *,
        workspace_id: UUID,
        principal_id: UUID,
        tool_name: str,
    ) -> SpillResult:
        text, media_type = serialize_tool_output(payload)
        raw_bytes = text.encode("utf-8")
        total_bytes = len(raw_bytes)
        if total_bytes <= self._max_bytes:
            return SpillResult(
                preview_text=text,
                truncated=False,
                total_bytes=total_bytes,
                shown_bytes=total_bytes,
            )

        artifact_id: UUID | None = None
        artifact_ref: str | None = None
        if self._artifacts is not None:
            view = await self._artifacts.stage(
                workspace_id=workspace_id,
                principal_id=principal_id,
                kind=f"tool_output:{tool_name}",
                media_type=media_type,
                payload=raw_bytes,
                retention="workspace",
            )
            artifact_id = view.id
            artifact_ref = f"artifact:{view.id}"

        excerpt = text[: self._preview_chars].rstrip()
        notice = (
            f"\n\n[Kết quả từ '{tool_name}' dài {total_bytes} bytes (> {self._max_bytes} bytes), "
            f"đã lưu đầy đủ vào {artifact_ref or 'ArtifactStore'}. Dùng read_artifact_excerpt để đọc tiếp.]"
        )
        preview = f"{excerpt}{notice}"
        return SpillResult(
            preview_text=preview,
            truncated=True,
            total_bytes=total_bytes,
            shown_bytes=len(preview.encode("utf-8")),
            artifact_id=artifact_id,
            artifact_ref=artifact_ref,
        )
