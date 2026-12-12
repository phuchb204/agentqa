from __future__ import annotations

import pytest

from agentqa.contracts.errors import AgentQAValidationError, ErrorCode
from agentqa.contracts.providers import DecisionMode
from agentqa.platform.calibration.models import (
    Budgets as CalibrationBudgets,
)
from agentqa.platform.calibration.models import (
    CalibrationManifest,
    verify_calibration_decision_provenance,
)
from agentqa.platform.experiments.manifests import (
    Arm,
    ExperimentManifest,
    verify_experiment_decision_provenance,
)
from agentqa.platform.experiments.manifests import (
    Budgets as ExperimentBudgets,
)


def _calibration_manifest(**budget_overrides) -> CalibrationManifest:
    budgets = {
        "max_calls": 100,
        "max_cost_usd": 5.0,
        "routes": {"opencode_go": "deepseek-v4.1-flash", "opencode_zen": "jev-1.13-free"},
        "model_pair": "opencode",
    }
    budgets.update(budget_overrides)
    return CalibrationManifest(
        profile_id="healing-v1",
        version="1.0.0",
        feature_schema="features/1",
        question_set="questions/1",
        splits={"calibration": ["fam-a"], "evaluation": ["fam-b"]},
        budgets=CalibrationBudgets(**budgets),
    )


def _experiment_manifest(rq: str = "rq2", **budget_overrides) -> ExperimentManifest:
    budgets = {
        "max_calls": 200,
        "max_cost_usd": 10.0,
        "routes": {"opencode_go": "deepseek-v4.1-flash", "opencode_zen": "jev-1.13-free"},
        "model_pair": "opencode",
    }
    budgets.update(budget_overrides)
    return ExperimentManifest(
        experiment_id="exp-rq2",
        version="1.0.0",
        research_question=rq,
        corpus={"cases": ["case-1"]},
        arms=[
            Arm(arm_id="a1", mode="agent", policy="llm", observation="semantic"),
            Arm(arm_id="a2", mode="agent", policy="jev_cascade", observation="semantic"),
            Arm(arm_id="a3", mode="agent", policy="llm", observation="hybrid"),
            Arm(arm_id="a4", mode="replay", policy="heuristic", observation="semantic"),
        ],
        budgets=ExperimentBudgets(**budgets),
    )


def test_calibration_manifest_rejects_conflicting_provider_and_decision_mode() -> None:
    with pytest.raises(AgentQAValidationError) as excinfo:
        _calibration_manifest(
            decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            decision_provider_id="google_gemini_decision",
        )
    assert excinfo.value.errors[0].code is ErrorCode.CAPABILITY_MISMATCH


def test_calibration_provenance_guard_fails_closed_on_mismatch() -> None:
    manifest = _calibration_manifest()
    verify_calibration_decision_provenance(
        manifest,
        actual_decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        actual_provider_id="opencode_zen",
        actual_model="jev-1.13-free",
    )

    with pytest.raises(AgentQAValidationError) as mode_err:
        verify_calibration_decision_provenance(
            manifest,
            actual_decision_mode=DecisionMode.STRUCTURED_LLM,
            actual_provider_id="opencode_zen",
            actual_model="jev-1.13-free",
        )
    assert mode_err.value.errors[0].code is ErrorCode.CAPABILITY_MISMATCH

    with pytest.raises(AgentQAValidationError) as provider_err:
        verify_calibration_decision_provenance(
            manifest,
            actual_decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            actual_provider_id="commandcode_decision",
            actual_model="jev-1.13-free",
        )
    assert provider_err.value.errors[0].code is ErrorCode.CAPABILITY_MISMATCH

    with pytest.raises(AgentQAValidationError) as model_err:
        verify_calibration_decision_provenance(
            manifest,
            actual_decision_mode=DecisionMode.NATIVE_SYSTEMONE,
            actual_provider_id="opencode_zen",
            actual_model="jev-2.0",
        )
    assert model_err.value.errors[0].code is ErrorCode.CAPABILITY_MISMATCH


def test_experiment_manifest_rejects_conflicting_provider_and_decision_mode() -> None:
    with pytest.raises(AgentQAValidationError) as excinfo:
        _experiment_manifest(
            decision_mode=DecisionMode.STRUCTURED_LLM,
            decision_provider_id="opencode_zen",
        )
    assert excinfo.value.errors[0].code is ErrorCode.CAPABILITY_MISMATCH


def test_experiment_provenance_guard_fails_closed_on_mismatch() -> None:
    manifest = _experiment_manifest()
    verify_experiment_decision_provenance(
        manifest,
        actual_decision_mode=DecisionMode.NATIVE_SYSTEMONE,
        actual_provider_id="opencode_zen",
        actual_model="jev-1.13-free",
    )

    with pytest.raises(AgentQAValidationError) as mode_err:
        verify_experiment_decision_provenance(
            manifest,
            actual_decision_mode=DecisionMode.STRUCTURED_LLM,
            actual_provider_id="google_gemini_decision",
            actual_model="gemini-2.5-flash",
        )
    codes = {error.code for error in mode_err.value.errors}
    assert codes == {ErrorCode.CAPABILITY_MISMATCH}
    assert len(mode_err.value.errors) == 3
