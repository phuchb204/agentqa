from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from typing import Literal

from agentqa.contracts.agent_runtime import CommandArgSpec, SlashCommandSpec

PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")
DOLLAR_POS_RE = re.compile(r"\$([1-9][0-9]*)")

SYSTEM_COMMANDS: tuple[SlashCommandSpec, ...] = (
    SlashCommandSpec(
        slug="plan",
        description="Chuyển phiên chat sang chế độ Plan (chỉ đọc, chặn ghi và chạy).",
        default_profile_slug="plan",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="build",
        description="Chuyển phiên chat sang chế độ Build (QA Engineer đầy đủ).",
        default_profile_slug="build",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="triage",
        description="Chuyển sang hồ sơ Triage để điều tra lỗi và so sánh run.",
        default_profile_slug="triage",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="author",
        description="Chuyển sang hồ sơ Author để soạn thảo ca kiểm thử.",
        default_profile_slug="author",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="compact",
        description="Nén lịch sử hội thoại hiện tại, bảo toàn run IDs, verdicts, diffs và pinned context.",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="clear",
        description="Xoá lịch sử tin nhắn trong phiên chat hiện tại.",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="run",
        description="Yêu cầu chạy kiểm thử cho một ca, bộ ca hoặc URL mục tiêu.",
        template_markdown=(
            "Hãy khởi chạy kiểm thử qua RunCoordinator và báo cáo verdict độc lập từ Verify cho: {{args}}"
        ),
        arg_schema=[CommandArgSpec(name="args", description="Ca/bộ ca hoặc URL cần chạy", required=True)],
        is_system=True,
    ),
    SlashCommandSpec(
        slug="case",
        description="Soạn hoặc chỉnh sửa một ca kiểm thử qua diff proposal.",
        template_markdown=(
            "Hãy đề xuất ca kiểm thử hợp lệ (dùng propose_case_create hoặc propose_case_patch) cho: {{args}}"
        ),
        arg_schema=[CommandArgSpec(name="args", description="Mô tả ca kiểm thử", required=True)],
        default_profile_slug="author",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="compare",
        description="So sánh kết quả giữa hai run.",
        template_markdown="Hãy gọi compare_runs để phân tích regression và khác biệt cho: {{args}}",
        arg_schema=[CommandArgSpec(name="args", description="Cặp run ID cần so sánh", required=True)],
        default_profile_slug="triage",
        is_system=True,
    ),
    SlashCommandSpec(
        slug="heal",
        description="Rà soát danh sách ứng viên tự phục hồi (healing candidates).",
        template_markdown="Hãy nạp skill healing-review và kiểm tra các ứng viên self-healing cho: {{args}}",
        arg_schema=[CommandArgSpec(name="args", description="Run ID hoặc phạm vi cần kiểm tra", required=False)],
        is_system=True,
    ),
    SlashCommandSpec(
        slug="skill",
        description="Nạp một QA Skill theo slug vào ngữ cảnh phiên hiện tại.",
        arg_schema=[CommandArgSpec(name="slug", description="Slug của skill", required=True)],
        is_system=True,
    ),
)

SYSTEM_COMMANDS_BY_SLUG: dict[str, SlashCommandSpec] = {cmd.slug: cmd for cmd in SYSTEM_COMMANDS}


def list_all_commands(custom_commands: list[SlashCommandSpec]) -> list[SlashCommandSpec]:
    by_slug: dict[str, SlashCommandSpec] = dict(SYSTEM_COMMANDS_BY_SLUG)
    for cmd in custom_commands:
        if cmd.enabled and cmd.slug not in SYSTEM_COMMANDS_BY_SLUG:
            by_slug[cmd.slug] = cmd
    return sorted(by_slug.values(), key=lambda item: (0 if item.is_system else 1, item.slug))


@dataclass(frozen=True)
class CommandExpansionResult:
    action: Literal["none", "switch_profile", "compact", "clear", "load_skill", "prompt"]
    expanded_text: str
    command_slug: str | None = None
    target_profile_slug: str | None = None
    target_skill_slug: str | None = None


class CommandExpander:
    def expand(
        self,
        raw_text: str,
        *,
        custom_commands: list[SlashCommandSpec] | None = None,
    ) -> CommandExpansionResult:
        stripped = raw_text.strip()
        if not stripped.startswith("/"):
            return CommandExpansionResult(action="none", expanded_text=raw_text)

        parts = stripped.split(None, 1)
        head = parts[0].lstrip("/").lower()
        rest = parts[1].strip() if len(parts) > 1 else ""

        if head in ("plan", "build", "triage", "author"):
            return CommandExpansionResult(
                action="switch_profile",
                expanded_text=rest,
                command_slug=head,
                target_profile_slug=head,
            )
        if head == "compact":
            return CommandExpansionResult(action="compact", expanded_text=rest, command_slug="compact")
        if head == "clear":
            return CommandExpansionResult(action="clear", expanded_text="", command_slug="clear")
        if head == "skill":
            skill_slug = rest.split()[0].lstrip("@") if rest else ""
            remainder = rest[len(skill_slug) :].strip() if skill_slug else ""
            return CommandExpansionResult(
                action="load_skill",
                expanded_text=remainder,
                command_slug="skill",
                target_skill_slug=skill_slug.lower() if skill_slug else None,
            )

        custom_by_slug = {cmd.slug: cmd for cmd in (custom_commands or []) if cmd.enabled}
        command = custom_by_slug.get(head) or SYSTEM_COMMANDS_BY_SLUG.get(head)
        if command is None:
            return CommandExpansionResult(action="none", expanded_text=raw_text)

        expanded = _render_template(command, rest)
        return CommandExpansionResult(
            action="prompt",
            expanded_text=expanded,
            command_slug=command.slug,
            target_profile_slug=command.default_profile_slug,
        )


def _render_template(command: SlashCommandSpec, raw_args: str) -> str:
    try:
        tokens = shlex.split(raw_args) if raw_args else []
    except ValueError:
        tokens = raw_args.split()

    values: dict[str, str] = {"args": raw_args}
    positional: list[str] = []
    for token in tokens:
        if "=" in token:
            key, val = token.split("=", 1)
            values[key.strip()] = val.strip()
        else:
            positional.append(token)

    for index, arg in enumerate(command.arg_schema):
        if arg.name not in values:
            if index < len(positional):
                values[arg.name] = positional[index]
            elif arg.default is not None:
                values[arg.name] = arg.default
            else:
                values[arg.name] = ""

    placeholders = [name for name in PLACEHOLDER_RE.findall(command.template_markdown) if name != "args"]
    pos_idx = 0
    for name in placeholders:
        if name not in values:
            values[name] = positional[pos_idx] if pos_idx < len(positional) else ""
            pos_idx += 1

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        return values.get(key, "")

    rendered = PLACEHOLDER_RE.sub(_replace, command.template_markdown)
    rendered = rendered.replace("$ARGUMENTS", raw_args)
    rendered = DOLLAR_POS_RE.sub(
        lambda m: positional[int(m.group(1)) - 1] if int(m.group(1)) - 1 < len(positional) else "",
        rendered,
    )
    rendered = rendered.strip()
    return rendered or raw_args
