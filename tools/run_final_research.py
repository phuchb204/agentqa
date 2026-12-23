from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from agentqa.contracts.calibration import CalibrationProfile, RankerKind  # noqa: E402
from agentqa.platform.calibration.live import (  # noqa: E402
    LiveResearchHarness,
    load_private_oracle,
    research_ref_resolver,
    start_benchmark_apps,
    stop_benchmark_apps,
)
from agentqa.platform.experiments.analysis import compute_analysis  # noqa: E402
from agentqa.platform.experiments.compiler import build_slots  # noqa: E402
from agentqa.platform.experiments.exports import build_bundle, recompute, write_bundle  # noqa: E402
from agentqa.platform.experiments.live import LiveSlotRunner, chat_image_verified  # noqa: E402
from agentqa.platform.experiments.manifests import ExperimentManifest  # noqa: E402
from agentqa.platform.experiments.runner import _order_slots  # noqa: E402
from agentqa.platform.storage.roles import admin_dsn  # noqa: E402

LLM_PROVIDER = "opencode_go"
LLM_MODEL = "deepseek-v4.1-flash"
DECISION_PROVIDER = "opencode_go_decision"
DECISION_MODEL = "gemini-decision-2"
DECISION_MODE = "native_systemone"

PINNED_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "deepseek-v4.1-flash": (0.27, 1.10),
    "gemini-decision-2": (0.10, 0.40),
}


def _estimate_slot_cost_usd(usage: dict[str, Any]) -> float:
    in_tok = int(usage.get("input_tokens", 0) or 0)
    out_tok = int(usage.get("output_tokens", 0) or 0)
    models = usage.get("model_resolved") or usage.get("model_requested") or []
    if not models:
        return 0.0
    if len(models) == 1 and models[0] in PINNED_PRICING_PER_1M:
        p_in, p_out = PINNED_PRICING_PER_1M[models[0]]
    else:
        p_in, p_out = PINNED_PRICING_PER_1M[LLM_MODEL]
    return round((in_tok / 1_000_000.0) * p_in + (out_tok / 1_000_000.0) * p_out, 8)


def _make_harness(apps, tmp_root: Path, oracle_module, provider_dsn: str) -> LiveResearchHarness:
    harness = LiveResearchHarness(
        apps=apps,
        root=tmp_root,
        ref_resolver=research_ref_resolver(oracle_module),
        agent_models_mode="pinned",
        llm_provider_id=LLM_PROVIDER,
        llm_model=LLM_MODEL,
        decision_provider_id=DECISION_PROVIDER,
        decision_model=DECISION_MODEL,
        decision_mode=DECISION_MODE,
        provider_dsn=provider_dsn,
    )
    harness.start()
    return harness


def run_resumable_experiment(
    *,
    manifest_path: Path,
    out_dir: Path,
    provider_dsn: str,
    max_reps: int | None = None,
    slot_limit: int | None = None,
) -> dict[str, Any]:
    raw_doc = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if max_reps is not None:
        raw_doc.setdefault("samples", {})["repetitions"] = max_reps
    manifest = ExperimentManifest.model_validate(raw_doc)
    out_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = out_dir / "checkpoint.jsonl"

    completed_by_key: dict[str, dict[str, Any]] = {}
    if checkpoint_path.is_file():
        for line in checkpoint_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("status") == "completed":
                completed_by_key[str(record["slot_key"])] = record

    oracle_module = load_private_oracle()
    image_verified = chat_image_verified(
        manifest.budgets.model_pair,
        provider_id=manifest.budgets.llm_provider_id,
        model=manifest.budgets.llm_model,
    )
    all_slots = _order_slots(build_slots(manifest), manifest)
    arms_by_id = {arm.arm_id: arm.model_dump(mode="json") for arm in manifest.arms}

    print(
        json.dumps(
            {
                "event": "experiment_start",
                "experiment_id": manifest.experiment_id,
                "total_slots": len(all_slots),
                "already_completed": len(completed_by_key),
                "image_verified": image_verified,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )

    apps = start_benchmark_apps()
    tmp_dir = Path(tempfile.mkdtemp(prefix="agentqa-final-research-"))
    harness = _make_harness(apps, tmp_dir, oracle_module, provider_dsn)
    try:
        runner = LiveSlotRunner(
            harness=harness,
            manifest=manifest,
            oracle_module=oracle_module,
            image_verified=image_verified,
            slot_limit=slot_limit,
        )
        executed_now = 0
        for idx, slot in enumerate(all_slots, start=1):
            if slot.slot_key in completed_by_key:
                continue
            if slot_limit is not None and executed_now >= slot_limit:
                break
            started = time.perf_counter()
            arm_payload = arms_by_id[slot.arm_id]
            try:
                payload = runner._prepare(arm_payload, slot)
            except Exception as exc:
                payload = {
                    "status": "error",
                    "blocked_reason": f"exception:{type(exc).__name__}:{str(exc)[:120]}",
                }
            elapsed = round(time.perf_counter() - started, 3)
            usage = dict(payload.get("usage") or {})
            if usage.get("execution_wall_time_seconds") is None:
                usage["execution_wall_time_seconds"] = elapsed
            cost_usd = _estimate_slot_cost_usd(usage)
            if not usage.get("cost_total"):
                usage["cost_total"] = [f"{cost_usd:.8f}"]
            if payload.get("cost_basis") is None:
                payload["cost_basis"] = "pinned_list_price"
            payload["usage"] = usage
            payload["execution_wall_time_seconds"] = usage["execution_wall_time_seconds"]
            slot_record = {
                "slot_key": slot.slot_key,
                "arm_id": slot.arm_id,
                "case_key": slot.case_key,
                "variant_token": slot.variant_token,
                "data_row": slot.data_row,
                "repetition": slot.repetition,
                "attempt_no": 1,
                "status": payload.get("status", "error"),
                "blocked_reason": payload.get("blocked_reason"),
                "payload": payload,
            }
            with checkpoint_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(slot_record, ensure_ascii=False, sort_keys=True) + "\n")
            completed_by_key[slot.slot_key] = slot_record
            executed_now += 1
            if executed_now % 5 == 0 or idx == len(all_slots):
                print(
                    json.dumps(
                        {
                            "event": "progress",
                            "experiment_id": manifest.experiment_id,
                            "done": len(completed_by_key),
                            "total": len(all_slots),
                            "last_arm": slot.arm_id,
                            "last_case": slot.case_key,
                            "last_status": slot_record["status"],
                            "last_wall_s": elapsed,
                        },
                        ensure_ascii=False,
                    ),
                    flush=True,
                )
    finally:
        harness.stop()
        stop_benchmark_apps(apps)

    ordered_records = [completed_by_key[s.slot_key] for s in all_slots if s.slot_key in completed_by_key]
    results = {
        "revision_id": f"{manifest.experiment_id}-{manifest.version}",
        "content_digest": manifest.digest(),
        "manifest": manifest.model_dump(mode="json"),
        "slots": ordered_records,
    }
    analysis = compute_analysis(manifest, ordered_records)
    bundle_files = build_bundle(results=results, analysis=analysis)
    write_bundle(out_dir, bundle_files)
    recomp = recompute(out_dir)
    summary = {
        "experiment_id": manifest.experiment_id,
        "out_dir": str(out_dir),
        "slots_recorded": len(ordered_records),
        "slots_expected": len(all_slots),
        "recompute_matches": recomp["matches"],
        "recompute_diffs": recomp["diffs"],
        "generated_at": datetime.now(UTC).isoformat(),
    }
    (out_dir / "run-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return summary


def run_calibration_stage(provider_dsn: str) -> dict[str, Any]:
    from agentqa.platform.statistics.bounds import exact_one_sided

    oracle_module = load_private_oracle()
    apps = start_benchmark_apps()
    tmp_dir = Path(tempfile.mkdtemp(prefix="agentqa-final-cal-"))
    harness = _make_harness(apps, tmp_dir, oracle_module, provider_dsn)
    cal_dir = REPO_ROOT / "artifacts" / "calibration"
    cal_dir.mkdir(parents=True, exist_ok=True)
    scenarios = [
        (
            "fam_tb_rename",
            "taskboard",
            "taskboard_delete_item_healed",
            "success",
            "rename_label",
            {"from": "Xoá", "to": "Xoá cũ"},
            {"item_name": "Việc cal 1"},
        ),
        (
            "fam_tb_attr",
            "taskboard",
            "taskboard_delete_item_healed",
            "success",
            "attribute_drift",
            {"suffix": "v2"},
            {"item_name": "Việc cal 2"},
        ),
        (
            "fam_tb_dom",
            "taskboard",
            "taskboard_delete_item_healed",
            "success",
            "dom_restructure",
            {},
            {"item_name": "Việc cal 3"},
        ),
        (
            "fam_tb_dup",
            "taskboard",
            "taskboard_delete_item_healed",
            "duplicate_rejected",
            "duplicate_label",
            {"label": "Việc trùng"},
            {"item_name": "Việc trùng"},
        ),
        (
            "fam_cd_rename",
            "canvasdesk",
            "canvasdesk_hotspot_select",
            "default",
            "rename_label",
            {"from": "Ô B", "to": "Vùng B"},
            {},
        ),
        (
            "fam_cd_ambig",
            "canvasdesk",
            "canvasdesk_hotspot_select",
            "default",
            "rename_label",
            {"from": "Ô B", "to": "Ô A"},
            {},
        ),
    ]
    grid = [
        (0.50, 0.10),
        (0.60, 0.15),
    ]
    receipts: dict[str, Any] = {}
    try:
        from agentqa.platform.experiments.live import corpus_cases

        docs = corpus_cases()
        case_revs = {ck: harness.seed_case(logical_key=ck, document=docs[ck][1]) for ck in {s[2] for s in scenarios}}
        apps_map = {a.name: a for a in apps}
        for ranker in (RankerKind.HEURISTIC, RankerKind.LLM, RankerKind.CASCADE):
            ranking_rows = []
            for min_score, margin_min in grid:
                profile = CalibrationProfile(
                    profile_id=f"final-{ranker.value}-{min_score}-{margin_min}",
                    version="2.0",
                    ranker=ranker,
                    min_score=min_score,
                    margin_min=margin_min,
                )
                correct = 0
                false_h = 0
                refusals = 0
                unscorable = 0
                family_errors: dict[str, int] = {}
                for fam, app_name, case_key, seed, op, op_params, run_params in scenarios:
                    app = apps_map[app_name]
                    ns = f"cal-{ranker.value[:3]}-{int(time.time() * 1000) % 1000000}"
                    harness.arm_mutation(app, ns, op, op_params)
                    env_id = harness.seed_environment(app=app, namespace=ns, parameters=run_params, fixture_seed=seed)
                    run = harness.run_case(
                        case_revision_id=case_revs[case_key],
                        environment_revision_id=env_id,
                        policy="replay_healing",
                        observation="semantic",
                        healing_profile=profile,
                        gate_profile="allow_healing",
                    )
                    oracle_rec = oracle_module.variant_oracle_record(
                        {
                            "case_key": case_key,
                            "variant_token": f"{op}::{fam}",
                            "operator": {"name": op},
                            "params": op_params,
                            "applied_patch": op_params,
                        }
                    )
                    scoring = harness.score_run(run.run_id, oracle_rec)
                    counters = scoring.get("counters") or {}
                    fh = int(counters.get("false_heals", 0))
                    ch = int(counters.get("correct_heals", 0))
                    rf = int(counters.get("refusals", 0))
                    correct += ch
                    false_h += fh
                    refusals += rf
                    if fh == 0 and ch == 0 and rf == 0:
                        unscorable += 1
                    family_errors[fam] = family_errors.get(fam, 0) + (1 if fh > 0 else 0)
                n_units = len(scenarios)
                cluster_err = sum(1 for v in family_errors.values() if v > 0)
                unit_bound = exact_one_sided(false_h, max(n_units - unscorable, 1), confidence=0.95)
                cluster_bound = exact_one_sided(cluster_err, len(family_errors), confidence=0.95)
                ranking_rows.append(
                    {
                        "params": {"min_score": min_score, "margin_min": margin_min, "max_candidates": 24},
                        "correct_heals": correct,
                        "false_heals": false_h,
                        "refusals": refusals,
                        "unscorable_units": unscorable,
                        "unit_bound_upper": unit_bound.upper,
                        "cluster_bound_upper": cluster_bound.upper,
                        "families": len(family_errors),
                    }
                )
            ranking_rows.sort(key=lambda r: (r["false_heals"], -r["correct_heals"], -r["refusals"]))
            winner = ranking_rows[0]
            receipt_doc = {
                "schema_version": "calibration-receipt/1",
                "receipt_id": f"final-{ranker.value}-v2",
                "ranker": ranker.value,
                "llm_provider_id": LLM_PROVIDER,
                "llm_model": LLM_MODEL,
                "decision_provider_id": DECISION_PROVIDER,
                "decision_model": DECISION_MODEL,
                "decision_mode": DECISION_MODE,
                "winner": winner,
                "ranking": ranking_rows,
                "generated_at": datetime.now(UTC).isoformat(),
            }
            out_file = cal_dir / f"final-{ranker.value}.json"
            out_file.write_text(
                json.dumps(receipt_doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            receipts[ranker.value] = str(out_file)
            print(
                json.dumps({"event": "calibration_done", "ranker": ranker.value, "winner": winner}, ensure_ascii=False),
                flush=True,
            )
    finally:
        harness.stop()
        stop_benchmark_apps(apps)
    return receipts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=["calibration", "pilot", "rq1", "rq2", "rq3"])
    parser.add_argument("--provider-dsn", default="")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--manifest", default="", help="manifest riêng cho đợt chạy, giữ nguyên manifest lịch sử")
    parser.add_argument("--max-reps", type=int, default=None)
    parser.add_argument("--slot-limit", type=int, default=None)
    args = parser.parse_args(argv)
    provider_dsn = args.provider_dsn or admin_dsn("agentqa")
    if args.stage == "calibration":
        run_calibration_stage(provider_dsn)
        return 0
    if args.stage == "pilot":
        for rq in ("rq1", "rq2", "rq3"):
            run_resumable_experiment(
                manifest_path=REPO_ROOT / "benchmarks" / "experiments" / f"{rq}-final.yaml",
                out_dir=REPO_ROOT / "artifacts" / "research" / f"{rq}-pilot",
                provider_dsn=provider_dsn,
                max_reps=1,
                slot_limit=6,
            )
        return 0
    if args.manifest:
        manifest_path = Path(args.manifest)
    else:
        manifest_path = REPO_ROOT / "benchmarks" / "experiments" / f"{args.stage}-final.yaml"
    if not manifest_path.is_absolute():
        manifest_path = REPO_ROOT / manifest_path
    out_dir = Path(args.out_dir) if args.out_dir else (REPO_ROOT / "artifacts" / "research" / f"{args.stage}-final")
    run_resumable_experiment(
        manifest_path=manifest_path,
        out_dir=out_dir,
        provider_dsn=provider_dsn,
        max_reps=args.max_reps,
        slot_limit=args.slot_limit,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
