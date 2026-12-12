from __future__ import annotations

import pytest

from agentqa.contracts.agent_runtime import (
    AgentBaseMode,
    PermissionEffect,
    SkillSource,
    ToolRiskLevel,
    ToolSource,
)
from agentqa.contracts.errors import AgentQAValidationError
from agentqa.platform.chat.permissions import PermissionEvaluator
from agentqa.platform.chat.profiles import list_builtin_profiles, resolve_profile
from agentqa.platform.chat.skills import (
    build_skill_index,
    export_skill_markdown,
    list_builtin_skills,
    parse_skill_markdown,
)


def test_builtin_skills_and_index() -> None:
    skills = list_builtin_skills()
    slugs = [skill.slug for skill in skills]
    assert slugs == [
        "smoke-audit",
        "bug-triage",
        "healing-review",
        "case-authoring",
        "regression-compare",
    ]
    assert all(skill.source is SkillSource.BUILTIN for skill in skills)
    index = build_skill_index(skills)
    assert len(index) == 5
    assert all(entry.description for entry in index)


def test_parse_and_export_skill_markdown() -> None:
    raw = """---
slug: checkout-smoke
name: Checkout Smoke
description: Kiểm tra luồng thanh toán cốt lõi
allowed_tools:
  - get_case
  - start_case_run
---

# Hướng dẫn
Kiểm tra giỏ hàng và trang xác nhận đơn.
"""
    slug, name, description, allowed_tools, body = parse_skill_markdown(raw)
    assert slug == "checkout-smoke"
    assert name == "Checkout Smoke"
    assert description == "Kiểm tra luồng thanh toán cốt lõi"
    assert allowed_tools == ["get_case", "start_case_run"]
    assert "giỏ hàng" in body

    exported = export_skill_markdown(list_builtin_skills()[0])
    re_slug, re_name, re_desc, _, re_body = parse_skill_markdown(exported)
    assert re_slug == "smoke-audit"
    assert re_name == "Kiểm tra Smoke nhanh"
    assert re_desc
    assert "RunCoordinator" in re_body


def test_parse_skill_markdown_rejects_invalid_frontmatter() -> None:
    with pytest.raises(AgentQAValidationError):
        parse_skill_markdown("# Thiếu frontmatter")
    with pytest.raises(AgentQAValidationError):
        parse_skill_markdown("---\nname: Only Name\n---\n\nBody")


def test_builtin_profiles() -> None:
    profiles = list_builtin_profiles()
    assert [profile.slug for profile in profiles] == ["build", "plan", "triage", "author"]
    plan_profile = resolve_profile(profiles, profile_slug="plan")
    assert plan_profile.base_mode is AgentBaseMode.PLAN
    default_profile = resolve_profile(profiles, profile_slug="unknown")
    assert default_profile.slug == "build"


def test_permission_evaluator_precedence_and_plan_hard_block() -> None:
    evaluator = PermissionEvaluator()

    plan_write = evaluator.evaluate(
        tool_name="propose_case_create",
        risk_level=ToolRiskLevel.WRITE,
        base_mode=AgentBaseMode.PLAN,
        session_overrides={"propose_case_create": PermissionEffect.ALLOW},
    )
    assert plan_write.effect is PermissionEffect.DENY
    assert plan_write.matched_rule == "mode:plan"

    plan_exec = evaluator.evaluate(
        tool_name="start_adhoc_qa_run",
        risk_level=ToolRiskLevel.EXECUTE,
        base_mode=AgentBaseMode.PLAN,
        workspace_rules={"execute": PermissionEffect.ALLOW},
    )
    assert plan_exec.effect is PermissionEffect.DENY

    plan_read = evaluator.evaluate(
        tool_name="get_run_report",
        risk_level=ToolRiskLevel.READ,
        base_mode=AgentBaseMode.PLAN,
    )
    assert plan_read.effect is PermissionEffect.ALLOW

    session_wins = evaluator.evaluate(
        tool_name="propose_case_patch",
        risk_level=ToolRiskLevel.WRITE,
        base_mode=AgentBaseMode.BUILD,
        session_overrides={"propose_case_patch": PermissionEffect.ALLOW},
        profile_overrides={"write": PermissionEffect.DENY},
        workspace_rules={"write": PermissionEffect.DENY},
    )
    assert session_wins.effect is PermissionEffect.ALLOW
    assert session_wins.matched_rule == "session:propose_case_patch"

    mcp_default = evaluator.evaluate(
        tool_name="mcp.jira.create_issue",
        risk_level=ToolRiskLevel.EXTERNAL,
        tool_source=ToolSource.MCP,
        base_mode=AgentBaseMode.BUILD,
    )
    assert mcp_default.effect is PermissionEffect.ASK

    mcp_workspace = evaluator.evaluate(
        tool_name="mcp.jira.create_issue",
        risk_level=ToolRiskLevel.EXTERNAL,
        tool_source=ToolSource.MCP,
        base_mode=AgentBaseMode.BUILD,
        workspace_rules={"mcp.jira.*": PermissionEffect.DENY},
    )
    assert mcp_workspace.effect is PermissionEffect.DENY
    assert mcp_workspace.matched_rule == "workspace:mcp.jira.*"


def test_permission_evaluator_glob_patterns() -> None:
    evaluator = PermissionEvaluator()
    denied_start = evaluator.evaluate(
        tool_name="start_case_run",
        risk_level=ToolRiskLevel.EXECUTE,
        base_mode=AgentBaseMode.BUILD,
        workspace_rules={"start_*": PermissionEffect.DENY},
    )
    assert denied_start.effect is PermissionEffect.DENY
    assert denied_start.matched_rule == "workspace:start_*"

    allowed_propose = evaluator.evaluate(
        tool_name="propose_case_patch",
        risk_level=ToolRiskLevel.WRITE,
        base_mode=AgentBaseMode.BUILD,
        workspace_rules={"propose_*": PermissionEffect.ALLOW},
    )
    assert allowed_propose.effect is PermissionEffect.ALLOW
    assert allowed_propose.matched_rule == "workspace:propose_*"
