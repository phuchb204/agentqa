from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    PermissionEffect,
    ToolRiskLevel,
    ToolSource,
)


@dataclass(frozen=True)
class PermissionDecision:
    effect: PermissionEffect
    matched_rule: str
    reason: str


DEFAULT_RISK_EFFECTS: dict[ToolRiskLevel, PermissionEffect] = {
    ToolRiskLevel.READ: PermissionEffect.ALLOW,
    ToolRiskLevel.WRITE: PermissionEffect.ASK,
    ToolRiskLevel.EXECUTE: PermissionEffect.ASK,
    ToolRiskLevel.EXTERNAL: PermissionEffect.ASK,
}


def _candidate_keys(tool_name: str, risk_level: ToolRiskLevel, tool_source: ToolSource) -> list[str]:
    keys: list[str] = [tool_name]
    if tool_source is ToolSource.MCP and tool_name.startswith("mcp."):
        parts = tool_name.split(".")
        if len(parts) >= 3:
            keys.append(f"mcp.{parts[1]}.*")
        keys.append("mcp.*")
    keys.append(risk_level.value)
    keys.append("*")
    return keys


def _lookup_rule(
    rules: Mapping[str, PermissionEffect | str] | None,
    candidates: list[str],
) -> tuple[str, PermissionEffect] | None:
    if not rules:
        return None
    for key in candidates:
        if key in rules:
            raw = rules[key]
            effect = raw if isinstance(raw, PermissionEffect) else PermissionEffect(str(raw))
            return key, effect
    return None


class PermissionEvaluator:
    def evaluate(
        self,
        *,
        tool_name: str,
        risk_level: ToolRiskLevel,
        tool_source: ToolSource = ToolSource.BUILTIN,
        base_mode: AgentBaseMode = AgentBaseMode.BUILD,
        session_overrides: Mapping[str, PermissionEffect | str] | None = None,
        profile_overrides: Mapping[str, PermissionEffect | str] | None = None,
        workspace_rules: Mapping[str, PermissionEffect | str] | None = None,
        profile_allowed_tools: list[str] | None = None,
    ) -> PermissionDecision:
        if base_mode is AgentBaseMode.PLAN and risk_level is not ToolRiskLevel.READ:
            return PermissionDecision(
                effect=PermissionEffect.DENY,
                matched_rule="mode:plan",
                reason=f"Chế độ Plan chỉ đọc: chặn cứng công cụ '{tool_name}' (nhóm {risk_level.value})",
            )

        if profile_allowed_tools and tool_name not in profile_allowed_tools and tool_source is ToolSource.BUILTIN:
            return PermissionDecision(
                effect=PermissionEffect.DENY,
                matched_rule="profile:allowed_tools",
                reason=f"Công cụ '{tool_name}' không nằm trong danh sách cho phép của profile hiện tại",
            )

        candidates = _candidate_keys(tool_name, risk_level, tool_source)

        for scope_name, rules in (
            ("session", session_overrides),
            ("profile", profile_overrides),
            ("workspace", workspace_rules),
        ):
            hit = _lookup_rule(rules, candidates)
            if hit is not None:
                key, effect = hit
                return PermissionDecision(
                    effect=effect,
                    matched_rule=f"{scope_name}:{key}",
                    reason=f"Áp dụng quy tắc {scope_name} '{key}' -> {effect.value}",
                )

        if tool_source is ToolSource.MCP:
            return PermissionDecision(
                effect=PermissionEffect.ASK,
                matched_rule="default:mcp.*",
                reason="Mặc định công cụ MCP cần xác nhận trước khi thực thi",
            )

        default_effect = DEFAULT_RISK_EFFECTS.get(risk_level, PermissionEffect.ASK)
        return PermissionDecision(
            effect=default_effect,
            matched_rule=f"default:{risk_level.value}",
            reason=f"Mặc định nhóm {risk_level.value} -> {default_effect.value}",
        )
