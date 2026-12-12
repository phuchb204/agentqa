from __future__ import annotations

import json
from pathlib import Path

from tools.acceptance.canary_scan import run_canary_scan

from agentqa.platform.supervisor.runtime import build_target_descriptor_from_dom

CANARY = "canary-synthetic-4b91d0"


def _write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_scan_passes_on_clean_artifacts(tmp_path: Path) -> None:
    _write(tmp_path, "artifacts/ui-e2e/run/report.json", json.dumps({"ok": True}))
    _write(tmp_path, "artifacts/acceptance/run/report.json", json.dumps({"ok": True}))
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is True
    assert result["scanned_files"] == 2
    assert result["matches"] == []


def test_scan_detects_known_literal(tmp_path: Path) -> None:
    _write(tmp_path, "artifacts/ui-e2e/run/harness.log", f"provider key={CANARY} used")
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is False
    assert any(match["kind"] == "literal" and match["value"] == CANARY for match in result["matches"])


def test_scan_detects_unknown_pattern(tmp_path: Path) -> None:
    _write(tmp_path, "artifacts/workloads/W1/metrics.json", '{"note": "canary-abcdef1234 leaked"}')
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is False
    assert any(match["kind"] == "pattern" for match in result["matches"])


def test_scan_ignores_test_identifier_names(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "artifacts/acceptance/run/pytest-junit.xml",
        (
            'name="canary_is_blocked_before_storage" '
            'name="test_canary_is_blocked" '
            'name="canary_out_of_sinks" '
            'name="canary_pixel_check"'
        ),
    )
    _write(tmp_path, "artifacts/ui-e2e/latest.json", '{"checks": [{"name": "canary-absent-events"}]}')
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is True
    assert result["matches"] == []


def test_scan_skips_own_report_file(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "artifacts/acceptance/canary-scan.json",
        json.dumps({"matches": [{"value": CANARY}]}),
    )
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is True
    assert result["scanned_files"] == 0


def test_scan_ignores_missing_roots(tmp_path: Path) -> None:
    result = run_canary_scan(repo_root=tmp_path)
    assert result["ok"] is True
    assert result["scanned_files"] == 0


def test_scan_covers_v2_chat_skills_mcp_provider_and_browser_sinks(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "artifacts/ui-e2e/v2/chat_transcript.json",
        json.dumps({"session_id": "s1", "compacted_summary": "run passed", "key_hint": "••••4a9f"}),
    )
    _write(
        tmp_path,
        "artifacts/ui-e2e/v2/skills_and_mcp.json",
        json.dumps({"skill": "smoke-audit", "mcp_server": "jira", "auth": "[REDACTED]"}),
    )
    _write(
        tmp_path,
        "artifacts/ui-e2e/v2/provider_connections.json",
        json.dumps({"provider_id": "custom", "key_hint": "••••7f21", "driver": "openai_chat"}),
    )
    descriptor, preview, _ = build_target_descriptor_from_dom(
        {
            "tag": "input",
            "role": "textbox",
            "name": CANARY,
            "test_id": "secret-input",
            "css_selector": '[data-testid="secret-input"]',
            "is_password": True,
            "box": {"x": 0, "y": 0, "w": 100, "h": 30},
        }
    )
    _write(
        tmp_path,
        "artifacts/ui-e2e/v2/browser_picker.json",
        json.dumps({"descriptor": descriptor.model_dump(mode="json"), "preview": preview}),
    )
    clean = run_canary_scan(repo_root=tmp_path)
    assert clean["ok"] is True
    assert clean["scanned_files"] == 4

    for sink_name in ("chat_spill.log", "skill_import.log", "mcp_trace.log", "provider_probe.log", "browser_input.log"):
        sink_root = tmp_path / sink_name.replace(".log", "")
        _write(sink_root, f"artifacts/ui-e2e/v2/{sink_name}", f"leaked={CANARY}")
        dirty = run_canary_scan(repo_root=sink_root)
        assert dirty["ok"] is False
        assert any(match["value"] == CANARY for match in dirty["matches"])
