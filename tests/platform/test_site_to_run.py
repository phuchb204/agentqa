from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from agentqa.contracts.agent_runtime import PermissionEffect, ToolRiskLevel, ToolSource
from agentqa.platform.authoring.prompt import input_reference
from agentqa.platform.chat.permissions import PermissionEvaluator
from agentqa.platform.chat.tools import BUILTIN_TOOLS
from agentqa.platform.requirements.impact import criterion_coverage
from agentqa.platform.revisions.content import EnvironmentRevisionContent


@pytest.mark.parametrize("url", ["file:///a", "http://user:pass@host/", "https://host/?id=1", "http://host:99999/"])
def test_site_rejects_nonpublic_addresses(url):
    with pytest.raises(ValidationError):
        EnvironmentRevisionContent(schema_version="environment/1", base_url=url, network_profile="dev")


def test_coverage_requires_associated_checkpoint_and_current_statement():
    statement = "Một dòng"
    content = {
        "requirements": ["cart"],
        "source_defs": {"s": input_reference("Thêm", [statement]).model_dump()},
        "nodes": [{"kind": "checkpoint", "assertions": [{"id": "count", "source_refs": ["s"]}]}],
    }
    item = SimpleNamespace(logical_key="add", content=content)
    rows = criterion_coverage("cart", [statement, "Điều kiện mới"], [item], [])
    assert rows[0]["ready"] == ["add"]
    assert rows[1]["ready"] == []
    assert criterion_coverage("other", [statement], [], [item])[0]["drafts"] == []
    assert criterion_coverage("cart", [statement], [], [item])[0]["drafts"] == ["add"]
    content["nodes"] = []
    assert not criterion_coverage("cart", [statement], [item], [])[0]["ready"]


def test_tool_contracts_and_profile_allowlist():
    names = {t.name for t in BUILTIN_TOOLS}
    assert len(names) == len(BUILTIN_TOOLS)
    assert {
        "list_sources",
        "list_test_environments",
        "register_test_environment",
        "explore_site",
        "propose_test_cases",
        "get_site_observations",
        "get_test_coverage",
    } <= names
    for tool in BUILTIN_TOOLS:
        assert set(tool.parameters.get("required", [])) <= set(tool.parameters["properties"])
    decision = PermissionEvaluator().evaluate(
        tool_name="mcp.test.read",
        tool_source=ToolSource.MCP,
        risk_level=ToolRiskLevel.EXTERNAL,
        profile_allowed_tools=["get_case"],
    )
    assert decision.effect == PermissionEffect.DENY
