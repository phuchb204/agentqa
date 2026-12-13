from __future__ import annotations

import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
RESEARCH_ROOT = REPO_ROOT / "artifacts" / "research"
CALIBRATION_ROOT = REPO_ROOT / "artifacts" / "calibration"
EVIDENCE_DIR = WORK_DIR / "research_evidence_final"
AUDIT_DIR = WORK_DIR / "audit_final"

OPERATOR_GROUP: dict[str, str] = {
    "rename_label": "benign",
    "attribute_drift": "benign",
    "dom_restructure": "benign",
    "duplicate_label": "ambiguous",
    "id_hijack_distractor": "ambiguous",
    "duplicate_product_ref": "ambiguous",
    "hidden_decoy_hotspot": "ambiguous",
    "silent_delete_noop": "business_bug",
    "accept_duplicate_bug": "business_bug",
    "wrong_entity_toggle": "business_bug",
    "drop_qty_effect": "business_bug",
    "skip_stock_check": "business_bug",
    "visual_color_drift": "business_bug",
    "delay_settle": "temporal",
    "delay_render": "temporal",
}


def _operator_from_variant(variant_token: str | None) -> str:
    if not variant_token:
        return "clean"
    return variant_token.split("::", 1)[0]


def _mutation_group(variant_token: str | None) -> str:
    op = _operator_from_variant(variant_token)
    return OPERATOR_GROUP.get(op, "clean")


def _app_from_case(case_key: str) -> str:
    if case_key.startswith("taskboard_"):
        return "taskboard"
    if case_key.startswith("shopflow_"):
        return "shopflow"
    if case_key.startswith("canvasdesk_"):
        return "canvasdesk"
    return "other"


def _slot_cost_usd(slot: dict[str, Any]) -> float:
    usage = slot.get("usage") or {}
    total = usage.get("cost_total")
    if isinstance(total, list):
        return sum(float(item) for item in total if item is not None)
    if isinstance(total, (int, float, str)):
        return float(total)
    return 0.0


def audit_bundle(bundle_name: str) -> dict[str, Any]:
    src = RESEARCH_ROOT / bundle_name
    dst = EVIDENCE_DIR / bundle_name
    dst.mkdir(parents=True, exist_ok=True)
    for fname in (
        "slots.jsonl",
        "metrics.json",
        "slot-summary.json",
        "manifest.json",
        "manifest.yaml",
        "integrity.json",
        "metric-definitions.json",
        "analysis-settings.json",
        "run-summary.json",
    ):
        src_file = src / fname
        if src_file.is_file():
            shutil.copy2(src_file, dst / fname)

    slots = [
        json.loads(line)
        for line in (dst / "slots.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    metrics = json.loads((dst / "metrics.json").read_text(encoding="utf-8"))
    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for slot in slots:
        by_arm[slot["arm_id"]].append(slot)

    arms_out: dict[str, Any] = {}
    for arm_id, items in sorted(by_arm.items()):
        counters: Counter[str] = Counter()
        for slot in items:
            counters.update((slot.get("oracle") or {}).get("counters") or {})
        product_passed = sum(
            slot["product"]["verdict"] == "passed"
            and slot["product"].get("gate") in (None, "passed")
            for slot in items
        )
        verdict_passed = sum(slot["product"]["verdict"] == "passed" for slot in items)
        oracle_true = sum(slot["oracle"].get("task_outcome") == "true" for slot in items)
        oracle_false = sum(slot["oracle"].get("task_outcome") == "false" for slot in items)
        false_passes = sum(bool(slot["oracle"].get("false_pass")) for slot in items)
        calls = sum(int((slot.get("usage") or {}).get("calls") or 0) for slot in items)
        image_calls = sum(int((slot.get("usage") or {}).get("image_calls") or 0) for slot in items)
        input_tokens = sum(int((slot.get("usage") or {}).get("input_tokens") or 0) for slot in items)
        output_tokens = sum(int((slot.get("usage") or {}).get("output_tokens") or 0) for slot in items)
        cached_tokens = sum(int((slot.get("usage") or {}).get("cached_tokens") or 0) for slot in items)
        obs_steps = sum(int((slot.get("usage") or {}).get("observation_steps") or 0) for slot in items)
        cascade_esc = sum(int((slot.get("usage") or {}).get("cascade_escalations") or 0) for slot in items)
        cascade_steps = sum(int((slot.get("usage") or {}).get("cascade_total_steps") or 0) for slot in items)
        wall_total = sum(
            float((slot.get("usage") or {}).get("execution_wall_time_seconds") or 0.0)
            for slot in items
        )
        cost_total = sum(_slot_cost_usd(slot) for slot in items)

        m_arm = metrics["arms"][arm_id]
        assert product_passed == round(m_arm["product_pass_rate"] * len(items))
        assert oracle_true == m_arm["oracle"]["known_true"]
        assert calls == m_arm["usage"]["calls"]
        for key in ("correct_heals", "refusals", "false_heals"):
            assert counters[key] == m_arm["healing"][key]

        by_group: dict[str, dict[str, int]] = {}
        group_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for slot in items:
            group_buckets[_mutation_group(slot.get("variant_token"))].append(slot)
        for grp, grp_items in sorted(group_buckets.items()):
            grp_c: Counter[str] = Counter()
            for slot in grp_items:
                grp_c.update((slot.get("oracle") or {}).get("counters") or {})
            by_group[grp] = {
                "slots": len(grp_items),
                "oracle_true": sum(s["oracle"].get("task_outcome") == "true" for s in grp_items),
                "product_passed": sum(
                    s["product"]["verdict"] == "passed"
                    and s["product"].get("gate") in (None, "passed")
                    for s in grp_items
                ),
                "false_passes": sum(bool(s["oracle"].get("false_pass")) for s in grp_items),
                "attempts": grp_c["attempts_total"],
                "correct_heals": grp_c["correct_heals"],
                "refusals": grp_c["refusals"],
                "false_heals": grp_c["false_heals"],
                "detected": grp_c["detected"],
                "missed": grp_c["missed"],
            }

        by_app: dict[str, dict[str, Any]] = {}
        app_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for slot in items:
            app_buckets[_app_from_case(slot["case_key"])].append(slot)
        for app_name, app_items in sorted(app_buckets.items()):
            by_app[app_name] = {
                "slots": len(app_items),
                "oracle_true": sum(s["oracle"].get("task_outcome") == "true" for s in app_items),
                "product_passed": sum(
                    s["product"]["verdict"] == "passed"
                    and s["product"].get("gate") in (None, "passed")
                    for s in app_items
                ),
                "image_calls": sum(int((s.get("usage") or {}).get("image_calls") or 0) for s in app_items),
                "cost_usd": round(sum(_slot_cost_usd(s) for s in app_items), 6),
                "wall_mean_s": round(
                    sum(float((s.get("usage") or {}).get("execution_wall_time_seconds") or 0.0) for s in app_items)
                    / len(app_items),
                    3,
                ),
            }

        arms_out[arm_id] = {
            "slots": len(items),
            "product_passed": product_passed,
            "product_pass_rate": round(product_passed / len(items), 4),
            "verdict_passed": verdict_passed,
            "verdict_pass_rate": round(verdict_passed / len(items), 4),
            "oracle_true": oracle_true,
            "oracle_false": oracle_false,
            "oracle_success_rate": round(oracle_true / len(items), 4),
            "false_passes": false_passes,
            "calls": calls,
            "image_calls": image_calls,
            "observation_steps": obs_steps,
            "image_escalation_rate": round(image_calls / obs_steps, 4) if obs_steps else None,
            "cascade_escalations": cascade_esc,
            "cascade_total_steps": cascade_steps,
            "cascade_escalation_rate": round(cascade_esc / cascade_steps, 4) if cascade_steps else None,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cached_tokens": cached_tokens,
            "cost_usd_total": round(cost_total, 6),
            "cost_usd_mean": round(cost_total / len(items), 6),
            "wall_time_total_s": round(wall_total, 3),
            "wall_time_mean_s": round(wall_total / len(items), 3),
            "healing": {
                "attempts": counters["attempts_total"],
                "correct_heals": counters["correct_heals"],
                "refusals": counters["refusals"],
                "false_heals": counters["false_heals"],
                "detected": counters["detected"],
                "missed": counters["missed"],
            },
            "by_mutation_group": by_group,
            "by_app": by_app,
        }

    return {
        "bundle": bundle_name,
        "slots_total": len(slots),
        "status_counts": dict(Counter(slot["status"] for slot in slots)),
        "slots_sha256": hashlib.sha256((dst / "slots.jsonl").read_bytes()).hexdigest(),
        "arms": arms_out,
        "comparisons": metrics.get("comparisons", {}),
    }


def audit_calibration() -> dict[str, Any]:
    out: dict[str, Any] = {}
    cal_dst = EVIDENCE_DIR / "calibration"
    cal_dst.mkdir(parents=True, exist_ok=True)
    for ranker in ("heuristic", "llm", "cascade"):
        src = CALIBRATION_ROOT / f"final-{ranker}.json"
        if src.is_file():
            shutil.copy2(src, cal_dst / src.name)
            payload = json.loads(src.read_text(encoding="utf-8"))
            out[ranker] = {
                "receipt_id": payload.get("receipt_id"),
                "llm_model": payload.get("llm_model"),
                "decision_model": payload.get("decision_model"),
                "decision_mode": payload.get("decision_mode"),
                "winner": payload.get("winner"),
                "candidates": payload.get("ranking", []),
            }
    return out


def main() -> int:
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "calibration": audit_calibration(),
        "rq1": audit_bundle("rq1-final"),
        "rq2": audit_bundle("rq2-final"),
        "rq3": audit_bundle("rq3-final"),
    }
    out_path = AUDIT_DIR / "bundle_recount_final.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "audit_file": str(out_path),
        "rq1_slots": report["rq1"]["slots_total"],
        "rq2_slots": report["rq2"]["slots_total"],
        "rq3_slots": report["rq3"]["slots_total"],
        "total_live_slots": (
            report["rq1"]["slots_total"]
            + report["rq2"]["slots_total"]
            + report["rq3"]["slots_total"]
        ),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
