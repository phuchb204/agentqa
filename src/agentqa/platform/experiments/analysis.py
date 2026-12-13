from __future__ import annotations

import contextlib
from collections import defaultdict
from statistics import median
from typing import Any

from agentqa.contracts.canonical import digest_content
from agentqa.platform.evaluation.scoring import success_bounds
from agentqa.platform.experiments.manifests import ExperimentManifest
from agentqa.platform.statistics.missingness import denominator
from agentqa.platform.statistics.multiple import holm_adjust
from agentqa.platform.statistics.paired import paired_bootstrap

ANALYSIS_VERSION = "2"


def _latest_attempt_slots(slots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for index, slot in enumerate(slots):
        key = str(slot.get("slot_key") or f"idx:{index}")
        attempt = int(slot.get("attempt_no") or 1)
        previous = latest.get(key)
        if previous is None or attempt >= int(previous.get("attempt_no") or 1):
            latest[key] = slot
    return list(latest.values())


def _distribution(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "median": None, "p95": None, "total": 0.0}
    ordered = sorted(values)
    p95_idx = min(len(ordered) - 1, max(0, int(0.95 * (len(ordered) - 1))))
    return {
        "mean": round(sum(ordered) / len(ordered), 4),
        "median": round(float(median(ordered)), 4),
        "p95": round(ordered[p95_idx], 4),
        "total": round(sum(ordered), 4),
    }


def _arm_metrics(slots: list[dict[str, Any]]) -> dict[str, Any]:
    valid = [slot for slot in slots if slot["status"] in ("completed", "blocked", "error")]
    completed = [slot for slot in slots if slot["status"] == "completed"]
    product_passed = 0
    verdict_passed = 0
    known_true = known_false = unscorable = 0
    detected = missed = attempts = correct = false_heals = refusals = 0
    false_passes = 0
    usage_calls = usage_input = usage_output = usage_cached = 0
    model_wall_time = 0.0
    exec_wall_times: list[float] = []
    model_wall_times: list[float] = []
    input_token_list: list[float] = []
    cost_usd_list: list[float] = []
    obs_steps_total = image_esc_total = image_calls_total = 0
    cascade_steps_total = cascade_esc_total = 0
    phase_totals: dict[str, float] = defaultdict(float)
    unverified_models: set[str] = set()
    cache_observed = False
    cost_bases: set[str] = set()
    by_group: dict[str, dict[str, int]] = defaultdict(
        lambda: {"slots": 0, "correct_heals": 0, "false_heals": 0, "refusals": 0, "false_passes": 0, "oracle_true": 0}
    )

    for slot in valid:
        payload = slot.get("payload") or {}
        oracle = payload.get("oracle") or {}
        outcome = oracle.get("task_outcome")
        if outcome == "true":
            known_true += 1
        elif outcome == "false":
            known_false += 1
        else:
            unscorable += 1

    for slot in completed:
        payload = slot.get("payload") or {}
        product = payload.get("product") or {}
        oracle = payload.get("oracle") or {}
        if product.get("verdict") == "passed":
            verdict_passed += 1
        if product.get("verdict") == "passed" and product.get("gate") in ("passed", None):
            product_passed += 1
        counters = oracle.get("counters") or {}
        slot_detected = int(counters.get("detected", 0))
        slot_missed = int(counters.get("missed", 0))
        slot_attempts = int(counters.get("attempts_total", 0))
        slot_correct = int(counters.get("correct_heals", 0))
        slot_false = int(counters.get("false_heals", 0))
        slot_refusals = int(counters.get("refusals", 0))
        detected += slot_detected
        missed += slot_missed
        attempts += slot_attempts
        correct += slot_correct
        false_heals += slot_false
        refusals += slot_refusals
        if oracle.get("false_pass"):
            false_passes += 1

        group = str(payload.get("mutation_group") or "clean")
        bucket = by_group[group]
        bucket["slots"] += 1
        bucket["correct_heals"] += slot_correct
        bucket["false_heals"] += slot_false
        bucket["refusals"] += slot_refusals
        if oracle.get("false_pass"):
            bucket["false_passes"] += 1
        if oracle.get("task_outcome") == "true":
            bucket["oracle_true"] += 1

        usage = payload.get("usage") or {}
        usage_calls += int(usage.get("calls", 0))
        slot_in = int(usage.get("input_tokens", 0) or 0)
        slot_out = int(usage.get("output_tokens", 0) or 0)
        usage_input += slot_in
        usage_output += slot_out
        usage_cached += int(usage.get("cached_tokens", 0) or 0)
        input_token_list.append(float(slot_in))
        slot_model_wall = float(usage.get("model_wall_time_seconds", usage.get("wall_time_seconds", 0.0)) or 0.0)
        raw_exec_wall = usage.get("execution_wall_time_seconds")
        if raw_exec_wall is None:
            raw_exec_wall = payload.get("execution_wall_time_seconds")
        slot_exec_wall = float(slot_model_wall if raw_exec_wall is None else raw_exec_wall)
        model_wall_time += slot_model_wall
        model_wall_times.append(slot_model_wall)
        exec_wall_times.append(slot_exec_wall)
        for phase_name, phase_val in (usage.get("phase_durations") or {}).items():
            phase_totals[str(phase_name)] += float(phase_val or 0.0)
        obs_steps_total += int(usage.get("observation_steps", 0) or 0)
        image_esc_total += int(usage.get("image_escalations", 0) or 0)
        image_calls_total += int(usage.get("image_calls", 0) or 0)
        cascade_steps_total += int(usage.get("cascade_total_steps", 0) or 0)
        cascade_esc_total += int(usage.get("cascade_escalations", 0) or 0)
        for raw_cost in usage.get("cost_total") or []:
            with contextlib.suppress(TypeError, ValueError):
                cost_usd_list.append(float(raw_cost))
        resolved = payload.get("model_resolved")
        requested = payload.get("model_requested")
        if requested and not resolved:
            unverified_models.add(str(requested))
        if payload.get("provider_cache_observed"):
            cache_observed = True
        basis = payload.get("cost_basis")
        if basis:
            cost_bases.add(str(basis))

    lower, upper, coverage = success_bounds(known_true, unscorable, len(valid))
    detection_denominator = detected + missed
    return {
        "slots_total": len(slots),
        "valid_scheduled": len(valid),
        "completed": len(completed),
        "blocked": sum(1 for slot in slots if slot["status"] == "blocked"),
        "errors": sum(1 for slot in slots if slot["status"] == "error"),
        "product_pass_rate": (product_passed / len(completed)) if completed else None,
        "verdict_pass_rate": (verdict_passed / len(completed)) if completed else None,
        "product_denominator": denominator(completed).__dict__,
        "oracle": {
            "known_true": known_true,
            "known_false": known_false,
            "unscorable": unscorable,
            "success_lower_bound": lower,
            "success_upper_bound": upper,
            "coverage": coverage,
            "unscorable_ratio": (unscorable / len(valid)) if valid else None,
        },
        "detection": {
            "detected": detected,
            "missed": missed,
            "precision_denominator": detection_denominator,
            "recall_denominator": detection_denominator,
            "detection_ratio": (detected / detection_denominator) if detection_denominator else None,
            "not_applicable": detection_denominator == 0,
        },
        "healing": {
            "attempts": attempts,
            "correct_heals": correct,
            "false_heals": false_heals,
            "refusals": refusals,
            "refusal_ratio": (refusals / attempts) if attempts else None,
            "correct_heal_ratio": (correct / attempts) if attempts else None,
            "false_heal_ratio": (false_heals / attempts) if attempts else None,
            "attempt_denominator": denominator([1] * attempts).__dict__,
        },
        "by_mutation_group": dict(by_group),
        "false_passes": false_passes,
        "usage": {
            "calls": usage_calls,
            "input_tokens": usage_input,
            "output_tokens": usage_output,
            "cached_tokens": usage_cached,
            "wall_time_seconds": round(sum(exec_wall_times) if exec_wall_times else model_wall_time, 3),
            "model_wall_time_seconds": round(model_wall_time, 3),
            "execution_wall_time": _distribution(exec_wall_times),
            "model_wall_time": _distribution(model_wall_times),
            "input_tokens_dist": _distribution(input_token_list),
            "cost_usd": _distribution(cost_usd_list) if cost_usd_list else None,
            "phase_durations_seconds": {k: round(v, 3) for k, v in sorted(phase_totals.items())},
            "observation_steps": obs_steps_total,
            "image_escalations": image_esc_total,
            "image_calls": image_calls_total,
            "image_escalation_rate": round(image_esc_total / obs_steps_total, 4) if obs_steps_total else None,
            "cascade_total_steps": cascade_steps_total,
            "cascade_escalations": cascade_esc_total,
            "cascade_escalation_rate": round(cascade_esc_total / cascade_steps_total, 4)
            if cascade_steps_total
            else None,
        },
        "confounds": {
            "unverified_model_alias": sorted(unverified_models),
            "provider_cache_observed": cache_observed,
            "cost_basis_mixed": len(cost_bases) > 1,
            "cost_bases": sorted(cost_bases),
        },
    }


def _pairs_for_arm(slots: list[dict[str, Any]]) -> dict[tuple[str, str, str, int], dict[str, float]]:
    pairs: dict[tuple[str, str, str, int], dict[str, float]] = {}
    for slot in slots:
        if slot["status"] != "completed":
            continue
        payload = slot.get("payload") or {}
        oracle = payload.get("oracle") or {}
        outcome = oracle.get("task_outcome")
        if outcome not in ("true", "false"):
            continue
        usage = payload.get("usage") or {}
        product = payload.get("product") or {}
        counters = oracle.get("counters") or {}
        key = (
            str(slot["case_key"]),
            str(slot.get("variant_token") or "-"),
            str(slot.get("data_row") or "-"),
            int(slot.get("repetition") or 1),
        )
        slot_model_wall = float(usage.get("model_wall_time_seconds", usage.get("wall_time_seconds", 0.0)) or 0.0)
        raw_exec_wall = usage.get("execution_wall_time_seconds")
        if raw_exec_wall is None:
            raw_exec_wall = payload.get("execution_wall_time_seconds")
        slot_exec_wall = float(slot_model_wall if raw_exec_wall is None else raw_exec_wall)
        cost_vals = usage.get("cost_total") or []
        cost_sum = sum(float(v) for v in cost_vals) if cost_vals else 0.0
        attempts = int(counters.get("attempts_total", 0))
        pairs[key] = {
            "oracle_task_success": 1.0 if outcome == "true" else 0.0,
            "product_pass_rate": 1.0
            if (product.get("verdict") == "passed" and product.get("gate") in ("passed", None))
            else 0.0,
            "wall_time_seconds": slot_exec_wall,
            "execution_wall_time_seconds": slot_exec_wall,
            "model_wall_time_seconds": slot_model_wall,
            "input_tokens": float(usage.get("input_tokens", 0) or 0),
            "output_tokens": float(usage.get("output_tokens", 0) or 0),
            "calls": float(usage.get("calls", 0) or 0),
            "cost": cost_sum,
            "false_heals": float(counters.get("false_heals", 0)),
            "refusal_ratio": (float(counters.get("refusals", 0)) / attempts) if attempts else 0.0,
            "detection_ratio": (
                float(counters.get("detected", 0)) / (int(counters.get("detected", 0)) + int(counters.get("missed", 0)))
            )
            if (int(counters.get("detected", 0)) + int(counters.get("missed", 0))) > 0
            else 0.0,
        }
    return pairs


def compute_analysis(manifest: ExperimentManifest, slots: list[dict[str, Any]]) -> dict[str, Any]:
    deduped = _latest_attempt_slots(slots)
    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for slot in deduped:
        by_arm[slot["arm_id"]].append(slot)
    arms = {arm.arm_id: _arm_metrics(by_arm.get(arm.arm_id, [])) for arm in manifest.arms}

    comparisons: list[dict[str, Any]] = []
    endpoint_comparisons: list[dict[str, Any]] = []
    p_values: list[float] = []
    labels: list[str] = []
    holm_targets: list[dict[str, Any]] = []

    for left_id, right_id in manifest.analysis.comparisons:
        left_pairs = _pairs_for_arm(by_arm.get(left_id, []))
        right_pairs = _pairs_for_arm(by_arm.get(right_id, []))
        shared = sorted(set(left_pairs) & set(right_pairs))
        strata: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for key in shared:
            cluster_key = f"{key[0]}|{key[1]}"
            strata[cluster_key].append(
                (left_pairs[key]["oracle_task_success"], right_pairs[key]["oracle_task_success"])
            )
        result = paired_bootstrap(
            strata,
            confidence=manifest.samples.confidence,
            replicates=manifest.analysis.bootstrap_replicates,
            seed=manifest.analysis.bootstrap_seed,
        )
        is_non_inferiority = (
            manifest.research_question == "rq1"
            and manifest.samples.non_inferiority_margin is not None
            and left_id == "agent_llm_hybrid"
            and right_id == "agent_llm_vision_first"
        )
        p_value = result.p_value if result.sufficient_support else None
        comparison: dict[str, Any] = {
            "left": left_id,
            "right": right_id,
            "endpoint": "oracle_task_success",
            "pairs": len(shared),
            "clusters": len(strata),
            "estimate": result.estimate,
            "lower": result.lower,
            "upper": result.upper,
            "confidence": result.confidence,
            "seed": result.seed,
            "replicates": result.replicates,
            "sufficient_support": result.sufficient_support,
            "reason": result.reason,
            "p_value": p_value,
            "exploratory": not is_non_inferiority,
        }
        if is_non_inferiority:
            margin = manifest.samples.non_inferiority_margin
            comparison["non_inferiority_margin"] = margin
            comparison["non_inferior"] = None if result.lower is None else result.lower >= -margin
        elif p_value is not None:
            labels.append(f"{left_id}_vs_{right_id}")
            p_values.append(p_value)
            holm_targets.append(comparison)
        comparisons.append(comparison)

        for endpoint in manifest.analysis.primary_endpoints:
            if endpoint == "oracle_task_success":
                continue
            ep_strata: dict[str, list[tuple[float, float]]] = defaultdict(list)
            for key in shared:
                if endpoint in left_pairs[key] and endpoint in right_pairs[key]:
                    cluster_key = f"{key[0]}|{key[1]}"
                    ep_strata[cluster_key].append((left_pairs[key][endpoint], right_pairs[key][endpoint]))
            ep_res = paired_bootstrap(
                ep_strata,
                confidence=manifest.samples.confidence,
                replicates=manifest.analysis.bootstrap_replicates,
                seed=manifest.analysis.bootstrap_seed,
            )
            endpoint_comparisons.append(
                {
                    "left": left_id,
                    "right": right_id,
                    "endpoint": endpoint,
                    "pairs": len(shared),
                    "clusters": len(ep_strata),
                    "estimate": ep_res.estimate,
                    "lower": ep_res.lower,
                    "upper": ep_res.upper,
                    "p_value": ep_res.p_value if ep_res.sufficient_support else None,
                    "sufficient_support": ep_res.sufficient_support,
                    "reason": ep_res.reason,
                }
            )

    if p_values:
        adjusted = holm_adjust(labels, p_values, alpha=1.0 - manifest.samples.confidence)
        for index, comparison in enumerate(holm_targets):
            comparison["holm_adjusted_p"] = adjusted.adjusted[index]
            comparison["holm_rejected"] = adjusted.rejected[index]

    return {
        "analysis_version": ANALYSIS_VERSION,
        "manifest_digest": manifest.digest(),
        "analysis_settings": manifest.analysis.model_dump(mode="json"),
        "seeds": list(manifest.seeds),
        "arms": arms,
        "comparisons": comparisons,
        "endpoint_comparisons": endpoint_comparisons,
        "metric_definitions": {
            "oracle_task_success": (
                "known_true / valid_scheduled (lower) và (known_true+unscorable)/valid_scheduled (upper)"
            ),
            "false_pass": "product passed và oracle false trên cùng slot",
            "detection_ratio": "detected / (detected + missed) trên oracle opportunities",
            "execution_wall_time_seconds": (
                "thời gian thực thi toàn trình trên trình duyệt thật (prepare + execute + finalize)"
            ),
            "image_escalation_rate": "image_escalations / observation_steps",
        },
        "charts": _charts(arms),
    }


def _charts(arms: dict[str, Any]) -> dict[str, Any]:
    cumulative: list[dict[str, Any]] = []
    horizons = (1, 5, 10, 20, 50)
    for arm_id, metrics in sorted(arms.items()):
        completed = max(int(metrics.get("completed") or 0), 1)
        usage = metrics.get("usage") or {}
        per_run_tokens = (int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)) / completed
        exec_dist = usage.get("execution_wall_time") or {}
        per_run_wall = float(exec_dist.get("mean") or 0.0)
        cost_dist = usage.get("cost_usd") or {}
        per_run_cost = cost_dist.get("mean")
        for n in horizons:
            cumulative.append(
                {
                    "arm": arm_id,
                    "runs": n,
                    "cumulative_tokens": round(per_run_tokens * n, 1),
                    "cumulative_wall_time_seconds": round(per_run_wall * n, 2),
                    "cumulative_cost_usd": round(float(per_run_cost) * n, 6) if per_run_cost is not None else None,
                }
            )
    return {
        "oracle_success": [
            {
                "arm": arm_id,
                "lower": metrics["oracle"]["success_lower_bound"],
                "upper": metrics["oracle"]["success_upper_bound"],
                "product_pass_rate": metrics["product_pass_rate"],
                "verdict_pass_rate": metrics["verdict_pass_rate"],
            }
            for arm_id, metrics in sorted(arms.items())
        ],
        "false_heals": [
            {
                "arm": arm_id,
                "false_heals": metrics["healing"]["false_heals"],
                "correct_heals": metrics["healing"]["correct_heals"],
                "refusals": metrics["healing"]["refusals"],
            }
            for arm_id, metrics in sorted(arms.items())
        ],
        "wall_time": [
            {
                "arm": arm_id,
                "wall_time_seconds": metrics["usage"]["wall_time_seconds"],
                "model_wall_time_seconds": metrics["usage"]["model_wall_time_seconds"],
                "phase_durations_seconds": metrics["usage"]["phase_durations_seconds"],
            }
            for arm_id, metrics in sorted(arms.items())
        ],
        "healing_by_group": [
            {"arm": arm_id, "groups": metrics["by_mutation_group"]} for arm_id, metrics in sorted(arms.items())
        ],
        "rq3_cumulative_cost": cumulative,
    }


def analysis_digest(analysis: dict[str, Any]) -> str:
    return digest_content(analysis)
