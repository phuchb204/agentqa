from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from tests.support.security import csrf_headers

pytestmark = pytest.mark.asyncio

REPO_ROOT = Path(__file__).resolve().parents[2]


async def test_preset_catalog_excludes_incompatible_experiment_manifests(api_client, owner) -> None:
    workspace_id, _ = owner

    response = await api_client.get(f"/api/v1/workspaces/{workspace_id}/experiments/presets")

    assert response.status_code == 200, response.text
    preset_ids = {item["preset_id"] for item in response.json()["items"]}
    assert "rq3-final" in preset_ids
    assert "agent-cascade-evaluation" not in preset_ids
    assert "agent-cascade-evaluation-v2" not in preset_ids
    assert "agent-cascade-evaluation-v3" not in preset_ids


async def test_invalid_experiment_manifest_returns_structured_field_errors(api_client, owner) -> None:
    workspace_id, csrf = owner
    manifest = yaml.safe_load((REPO_ROOT / "benchmarks" / "experiments" / "rq3-final.yaml").read_text(encoding="utf-8"))
    manifest["arms"] = manifest["arms"][:2]

    response = await api_client.post(
        f"/api/v1/workspaces/{workspace_id}/experiments/revisions",
        json={"logical_key": "invalid-rq3", "content": manifest},
        headers=csrf_headers(csrf),
    )

    assert response.status_code == 422, response.text
    payload = response.json()
    assert payload["code"] == "input_invalid"
    assert payload["field_errors"]
    assert payload["field_errors"][0]["message"] == "RQ3 cần năm arm"
