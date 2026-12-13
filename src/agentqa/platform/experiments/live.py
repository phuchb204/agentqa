from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.platform.calibration.live import LiveResearchHarness, _run_db
from agentqa.platform.experiments.analysis import compute_analysis
from agentqa.platform.experiments.exports import build_bundle, write_bundle
from agentqa.platform.experiments.manifests import ExperimentManifest
from agentqa.platform.experiments.runner import ExperimentService

REPO_ROOT = Path(__file__).resolve().parents[4]
CAPABILITY_DIR = REPO_ROOT / "artifacts" / "model-capabilities"

POLICY_BY_ARM: dict[str, str] = {
    "replay_strict": "replay",
    "replay_healing": "replay_healing",
    "llm": "llm",
    "jev_cascade": "jev_cascade",
}

PARAMETER_DEFAULTS = {
    "item_name": "Việc live",
    "keyword": "Ly",
}

APP_DEFAULT_SEED = {
    "taskboard": "success",
    "shopflow": "catalog_default",
    "canvasdesk": "default",
}

CASE_SEEDS = {
    "taskboard_duplicate_label_rejected": "duplicate_rejected",
    "taskboard_delete_twins_healed": "twins",
    "taskboard_toggle_item": "success",
    "taskboard_relabel_item": "success",
    "taskboard_multi_item_workflow": "success",
    "shopflow_stock_rejected": "stock_shortage",
    "canvasdesk_unlabeled_hotspot_visual": "unlabeled_visual",
}

CASE_PARAMETERS = {
    "taskboard_duplicate_label_rejected": {"item_name": "Việc trùng"},
    "taskboard_delete_twins_healed": {"item_name": "Việc trùng"},
    "taskboard_relabel_item": {"item_name": "Việc cũ", "new_label": "Việc mới"},
    "taskboard_multi_item_workflow": {"item_a": "Việc A", "item_b": "Việc B"},
    "shopflow_search_filter": {"keyword": "Bút"},
    "shopflow_category_stock_combo": {"keyword": "Bút"},
    "shopflow_multi_item_cart_remove": {"keyword": "Bút"},
    "shopflow_checkout_order_history": {"keyword": "Ly"},
}


def _baseline_plan_for(case_key: str, fallback_plan_ref: str | None) -> dict[str, Any] | None:
    import yaml

    index_path = REPO_ROOT / "benchmarks" / "public" / "baselines" / "index.yaml"
    if index_path.is_file():
        index_doc = yaml.safe_load(index_path.read_text(encoding="utf-8")) or {}
        for entry in index_doc.get("case_baselines") or []:
            case_file = REPO_ROOT / str(entry.get("case", ""))
            if case_file.is_file():
                case_doc = yaml.safe_load(case_file.read_text(encoding="utf-8")) or {}
                if case_doc.get("logical_key") == case_key:
                    plan_path = REPO_ROOT / str(entry.get("plan", ""))
                    if plan_path.is_file():
                        return yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    if fallback_plan_ref:
        return yaml.safe_load((REPO_ROOT / str(fallback_plan_ref)).read_text(encoding="utf-8"))
    return None


SCRATCH_SEEDS = {
    "taskboard": "wrong_entity",
    "shopflow": "catalog_default",
    "canvasdesk": "default",
}


def chat_image_verified(
    pair: str | None,
    *,
    provider_id: str | None = None,
    model: str | None = None,
) -> bool:
    from datetime import UTC, datetime

    from agentqa.contracts.capabilities import CapabilityKind, CapabilityStatus
    from agentqa.models.routes import MODEL_PAIRS
    from agentqa.platform.models.capabilities import CapabilityReceiptStore

    if not CAPABILITY_DIR.is_dir():
        return False
    if provider_id is not None and model is not None:
        store = CapabilityReceiptStore(CAPABILITY_DIR)
        status = store.status(provider_id=provider_id, model=model, kind=CapabilityKind.IMAGE)
        return status is CapabilityStatus.VERIFIED
    if pair is None:
        return False
    try:
        chat_route, _ = MODEL_PAIRS[pair]
    except KeyError:
        return False
    receipts = sorted(CAPABILITY_DIR.glob(f"{chat_route.value}-*.json"), key=lambda path: path.stat().st_mtime)
    if not receipts:
        return False
    try:
        document = json.loads(receipts[-1].read_text(encoding="utf-8"))
    except ValueError:
        return False
    expires = document.get("expires_at")
    try:
        moment = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
    except ValueError:
        return False
    if moment < datetime.now(UTC):
        return False
    return (document.get("capabilities") or {}).get("image") == "verified"


def go_image_verified() -> bool:
    return chat_image_verified("opencode")


def corpus_cases() -> dict[str, tuple[str, dict[str, Any]]]:
    import yaml

    found: dict[str, tuple[str, dict[str, Any]]] = {}
    cases_root = REPO_ROOT / "benchmarks" / "public" / "cases"
    for path in sorted(cases_root.rglob("*.yaml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(document, dict) and document.get("schema_version") == "case/1":
            app = path.parent.name
            found[str(document["logical_key"])] = (app, document)
    return found


def _parameters_for(document: dict[str, Any]) -> dict[str, Any]:
    parameters: dict[str, Any] = {}
    for name in document.get("parameter_defs") or {}:
        parameters[name] = PARAMETER_DEFAULTS.get(name, "live")
    return parameters


def _load_profile_from_ref(ref: str, ranker: RankerKind, version: str) -> CalibrationProfile | None:
    path = Path(ref)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.is_file():
        return None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    winner = document.get("winner") or {}
    params = winner.get("params") or {}
    return CalibrationProfile(
        profile_id=str(document.get("receipt_id") or f"calibrated-{ranker.value}"),
        version=version,
        ranker=ranker,
        min_score=float(params.get("min_score", 0.55)),
        margin_min=float(params.get("margin_min", 0.15)),
        max_candidates=int(params.get("max_candidates", 24)),
    )


def _healing_profile(arm_payload: dict[str, Any], manifest: ExperimentManifest) -> CalibrationProfile | None:
    if not arm_payload.get("healing"):
        return None
    arm_id = str(arm_payload.get("arm_id", ""))
    ranker = {
        "heuristic": RankerKind.HEURISTIC,
        "llm": RankerKind.LLM,
        "cascade": RankerKind.CASCADE,
    }.get(arm_id.split("_")[-1], RankerKind.HEURISTIC)
    if arm_id in ("healing_go_llm", "healing_llm"):
        ranker = RankerKind.LLM
    elif arm_id in ("jev_cascade", "decision_cascade", "healing_replay"):
        ranker = RankerKind.CASCADE
    elif arm_id == "heuristic_ranker":
        ranker = RankerKind.HEURISTIC
    ref = manifest.profile_refs.get(ranker.value) or manifest.profile_refs.get(arm_id)
    if ref:
        loaded = _load_profile_from_ref(ref, ranker, manifest.version)
        if loaded is not None:
            return loaded
    return CalibrationProfile(
        profile_id=f"live-{arm_id}",
        version=manifest.version,
        ranker=ranker,
        min_score=0.55,
        margin_min=0.15,
    )


class LiveSlotRunner:
    def __init__(
        self,
        *,
        harness: LiveResearchHarness,
        manifest: ExperimentManifest,
        oracle_module,
        image_verified: bool,
        slot_limit: int | None = None,
    ) -> None:
        self.harness = harness
        self.manifest = manifest
        self.oracle_module = oracle_module
        self.image_verified = image_verified
        self.slot_limit = slot_limit
        self.executed = 0
        self.calls_used = 0
        self.case_revisions: dict[str, UUID] = {}
        self.case_docs = corpus_cases()
        self.apps = {app.name: app for app in harness.apps}
        self.blocked: list[dict[str, Any]] = []

    def _prepare(self, arm_payload: dict[str, Any], slot) -> dict[str, Any]:
        if arm_payload.get("observation") == "vision_first" and not self.image_verified:
            return {"status": "blocked", "blocked_reason": "image_capability_unverified"}
        if self.slot_limit is not None and self.executed >= self.slot_limit:
            return {"status": "blocked", "blocked_reason": "slot_limit_reached"}
        if self.calls_used >= self.manifest.budgets.max_calls:
            return {"status": "blocked", "blocked_reason": "budget_exceeded"}
        entry = self.case_docs.get(slot.case_key)
        if entry is None:
            return {"status": "blocked", "blocked_reason": "case_not_in_corpus"}
        app_name, document = entry
        app = self.apps.get(app_name)
        if app is None:
            return {"status": "blocked", "blocked_reason": f"app_missing:{app_name}"}
        namespace = f"rq-{slot.arm_id[:16]}-{uuid4().hex[:8]}".replace(".", "_")
        seed = CASE_SEEDS.get(slot.case_key, APP_DEFAULT_SEED.get(app_name, "success"))
        variant_manifest = None
        if slot.variant_token:
            from agentqa.platform.experiments.variants import OPERATORS, generate_variant

            token_parts = slot.variant_token.split("::", 1)
            explicit_op = token_parts[0] if len(token_parts) == 2 and token_parts[0] in OPERATORS else None
            if explicit_op == "duplicate_label" and app_name == "taskboard":
                seed = "duplicate_rejected"
            scratch = f"scratch-{uuid4().hex[:8]}"
            scratch_seed = (
                "duplicate_rejected"
                if (explicit_op == "duplicate_label" and app_name == "taskboard")
                else SCRATCH_SEEDS.get(app_name, seed)
            )
            self.harness.prepare_namespace(app, scratch, scratch_seed)
            explicit_params = (
                {"label": "Việc trùng"} if (explicit_op == "duplicate_label" and app_name == "taskboard") else None
            )
            outcome = None
            if explicit_op is not None:
                op_spec = OPERATORS[explicit_op]
                outcome = generate_variant(
                    app=app.name,
                    base_url=app.base_url,
                    control_token=app.control_token,
                    control_header={
                        "taskboard": "x-taskboard-control",
                        "shopflow": "x-shopflow-control",
                        "canvasdesk": "x-canvasdesk-control",
                    }[app.name],
                    namespace=scratch,
                    fixture_ref=app.fixture_ref,
                    case_key=slot.case_key,
                    group=op_spec.group,
                    operator=explicit_op,
                    params=explicit_params,
                )
            else:
                for candidate_group in ("benign", "distractor", "business_bug", "temporal"):
                    try:
                        cand = generate_variant(
                            app=app.name,
                            base_url=app.base_url,
                            control_token=app.control_token,
                            control_header={
                                "taskboard": "x-taskboard-control",
                                "shopflow": "x-shopflow-control",
                                "canvasdesk": "x-canvasdesk-control",
                            }[app.name],
                            namespace=scratch,
                            fixture_ref=app.fixture_ref,
                            case_key=slot.case_key,
                            group=candidate_group,
                        )
                    except KeyError:
                        continue
                    if (
                        cand.valid
                        and cand.manifest is not None
                        and cand.manifest["variant_token"] == slot.variant_token
                    ):
                        outcome = cand
                        break
                    if outcome is None:
                        outcome = cand
            if outcome is None or not outcome.valid or outcome.manifest is None:
                reason = outcome.reason if outcome is not None else "variant_not_found"
                return {"status": "blocked", "blocked_reason": f"variant_invalid:{reason}"}
            if explicit_op is None and outcome.manifest["variant_token"] != slot.variant_token:
                return {"status": "blocked", "blocked_reason": "variant_token_mismatch"}
            armed = self.harness.arm_mutation(
                app,
                namespace,
                str(outcome.manifest["operator"]["name"]),
                dict(outcome.manifest.get("params") or {}),
            )
            if not armed.get("armed"):
                return {"status": "blocked", "blocked_reason": f"variant_arm_failed:{armed.get('reason')}"}
            variant_manifest = outcome.manifest
        else:
            self.harness.prepare_namespace(app, namespace, seed)
        case_document = document
        if arm_payload.get("baseline"):
            loaded_baseline = _baseline_plan_for(slot.case_key, arm_payload.get("plan_ref"))
            if loaded_baseline is not None:
                case_document = loaded_baseline
        revision = self._case_revision(case_document)
        parameters = {**_parameters_for(document), **CASE_PARAMETERS.get(slot.case_key, {})}
        if slot.variant_token and slot.variant_token.startswith("duplicate_label::") and app_name == "taskboard":
            parameters["item_name"] = "Việc trùng"
        environment = self.harness.seed_environment(
            app=app, namespace=namespace, parameters=parameters, fixture_seed=seed
        )
        policy = POLICY_BY_ARM.get(str(arm_payload.get("policy")), "replay")
        gate_profile = str(arm_payload.get("gate_profile", "strict"))
        if gate_profile not in ("strict", "allow_healing"):
            return {"status": "blocked", "blocked_reason": f"gate_profile_invalid:{gate_profile}"}
        run = self.harness.run_case(
            case_revision_id=revision,
            environment_revision_id=environment,
            policy=policy,
            observation=str(arm_payload.get("observation", "semantic")),
            healing_profile=_healing_profile(arm_payload, self.manifest),
            gate_profile=gate_profile,
        )
        self.executed += 1
        self.calls_used += int(run.usage.get("calls", 0))
        if variant_manifest is not None:
            oracle_record = self.oracle_module.variant_oracle_record(variant_manifest)
        else:
            base = self.oracle_module.record_for(slot.case_key)
            if base is None:
                return {"status": "error", "blocked_reason": "oracle_record_missing"}
            oracle_record = dict(base)
            oracle_record["case_key"] = slot.case_key
        try:
            scoring = self.harness.score_run(run.run_id, oracle_record)
        except Exception as error:
            scoring = {"task_outcome": "unscorable", "counters": {}, "false_pass": False, "error": type(error).__name__}
        product = {"verdict": run.state.get("verdict"), "gate": run.state.get("gate")}
        gate_detail = self.harness.final_gate(run.run_id)
        gate = {"result": run.state.get("gate"), "reasons": list(gate_detail.get("reasons") or [])}
        oracle = {
            "task_outcome": scoring.get("oracle_task_outcome"),
            "counters": scoring.get("counters") or {},
            "false_pass": bool(scoring.get("false_pass")),
            "scorable": bool(scoring.get("scorable", True)),
            "unscorable_reason": scoring.get("unscorable_reason"),
        }
        payload: dict[str, Any] = {
            "status": "completed",
            "run_id": str(run.run_id),
            "product": product,
            "oracle": oracle,
            "gate": gate,
            "degraded": bool(gate_detail.get("degraded", False)),
            "usage": run.usage,
            "reasons": list(run.state.get("reasons") or []),
            "aborted_reason": self.harness.abort_reason(run.run_id),
            "model_requested": ",".join(run.usage.get("model_requested") or []) or None,
            "model_resolved": ",".join(run.usage.get("model_resolved") or []) or None,
            "provider_cache_observed": bool(run.usage.get("provider_cache_observed")),
            "cost_basis": (run.usage.get("cost_bases") or [None])[0],
            "variant_token": slot.variant_token,
            "mutation_group": (variant_manifest.get("group") if variant_manifest is not None else None),
            "execution_wall_time_seconds": run.usage.get("execution_wall_time_seconds"),
        }
        return payload

    def _case_revision(self, document: dict[str, Any]) -> UUID:
        key = str(document["logical_key"])
        if key not in self.case_revisions:
            self.case_revisions[key] = self.harness.seed_case(logical_key=key, document=document)
        return self.case_revisions[key]

    async def run_slot(self, slot, arm_payload: dict[str, Any]) -> dict[str, Any]:
        result = await asyncio.to_thread(self._prepare, arm_payload, slot)
        if result.get("status") != "completed":
            self.blocked.append({"slot_key": slot.slot_key, **result})
        return result


def run_live_experiment(
    manifest: ExperimentManifest,
    harness: LiveResearchHarness,
    oracle_module,
    *,
    slot_limit: int | None = None,
) -> dict[str, Any]:
    image_verified = chat_image_verified(
        manifest.budgets.model_pair,
        provider_id=manifest.budgets.llm_provider_id,
        model=manifest.budgets.llm_model,
    )
    runner = LiveSlotRunner(
        harness=harness,
        manifest=manifest,
        oracle_module=oracle_module,
        image_verified=image_verified,
        slot_limit=slot_limit,
    )

    async def execute() -> dict[str, Any]:
        service = ExperimentService(harness._engines["agentqa_api"])
        revision = await service.create_revision(
            workspace_id=harness.workspace_id,
            principal_id=harness.user_id,
            actor=harness.username,
            logical_key=f"{manifest.experiment_id}-{manifest.version}",
            content=manifest.model_dump(mode="json"),
        )
        summary = await service.execute(
            workspace_id=harness.workspace_id,
            principal_id=harness.user_id,
            revision_id=revision.revision_id,
            slot_runner=runner,
        )
        results = await service.results(
            workspace_id=harness.workspace_id, principal_id=harness.user_id, revision_id=revision.revision_id
        )
        return {"revision": revision, "summary": summary, "results": results}

    outcome = _run_db(execute())
    analysis = compute_analysis(manifest, outcome["results"]["slots"])
    root = Path("artifacts") / "research" / f"{manifest.experiment_id}-{manifest.version}-{int(time.time())}"
    bundle_files = build_bundle(results=outcome["results"], analysis=analysis)
    write_bundle(root, bundle_files)
    (root / "slot-summary.json").write_text(
        json.dumps(
            {
                "summary": outcome["summary"],
                "calls_used": runner.calls_used,
                "blocked": runner.blocked,
                "image_capability_verified": image_verified,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return {
        "revision_id": str(outcome["revision"].revision_id),
        "summary": outcome["summary"],
        "analysis": analysis,
        "calls_used": runner.calls_used,
        "blocked": runner.blocked,
        "image_capability_verified": image_verified,
        "bundle_dir": str(root),
    }
