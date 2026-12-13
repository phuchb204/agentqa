from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from agentqa.contracts.canonical import digest_content
from agentqa.contracts.errors import AgentQAValidationError, ErrorCode, field_error
from agentqa.contracts.providers import DecisionMode
from agentqa.contracts.values import StrictModel

MANIFEST_SCHEMA = "calibration-manifest/1"
RECEIPT_SCHEMA = "calibration-receipt/1"
CRITERIA_VERSION = "acceptance-refusal-loss/1"
VERIFICATION_CRITERIA_VERSION = "acceptance-refusal-loss-trial/1"


class QualityPolicy(StrictModel):
    max_false_heal_rate: float = 0.01
    confidence: float = 0.95
    scope: str = "healing"
    ordering: list[str] = Field(
        default_factory=lambda: ["false_heal_rate", "refusal_efficiency", "correct_heal_efficiency"]
    )

    @model_validator(mode="after")
    def validate_policy(self) -> QualityPolicy:
        if not 0.0 < self.max_false_heal_rate < 1.0:
            raise AgentQAValidationError(
                [field_error(("quality_policy", "max_false_heal_rate"), ErrorCode.INPUT_INVALID, "ngoài (0, 1)")]
            )
        if not 0.0 < self.confidence < 1.0:
            raise AgentQAValidationError(
                [field_error(("quality_policy", "confidence"), ErrorCode.INPUT_INVALID, "ngoài (0, 1)")]
            )
        return self


class SearchSpace(StrictModel):
    rankers: list[str] = Field(default_factory=lambda: ["heuristic", "llm", "cascade"])
    min_score: list[float] = Field(default_factory=lambda: [0.5, 0.55, 0.6])
    margin_min: list[float] = Field(default_factory=lambda: [0.1, 0.15])
    max_candidates: list[int] = Field(default_factory=lambda: [24])


class VerificationPlan(StrictModel):
    candidate_id: str
    ranker: str
    min_score: float = 0.55
    margin_min: float = 0.15
    max_candidates: int = 24
    families: list[str] = Field(default_factory=list)
    items_per_family: int = 0
    seeds: list[int] = Field(default_factory=lambda: [20261010])
    shuffle_seed: int = 20261010

    @model_validator(mode="after")
    def validate_plan(self) -> VerificationPlan:
        if not self.families:
            raise AgentQAValidationError(
                [field_error(("verification", "families"), ErrorCode.INPUT_INVALID, "families rỗng")]
            )
        if self.items_per_family <= 0:
            raise AgentQAValidationError(
                [field_error(("verification", "items_per_family"), ErrorCode.INPUT_INVALID, "phải dương")]
            )
        if not self.seeds:
            raise AgentQAValidationError(
                [field_error(("verification", "seeds"), ErrorCode.INPUT_INVALID, "seeds rỗng")]
            )
        return self

    def trial_count(self) -> int:
        return len(self.families) * self.items_per_family * len(self.seeds)


class Budgets(StrictModel):
    max_calls: int
    max_cost_usd: float
    routes: dict[str, str] = Field(default_factory=dict)
    model_pair: str | None = "opencode"
    decision_mode: DecisionMode = DecisionMode.NATIVE_SYSTEMONE
    decision_provider_id: str | None = None
    decision_model: str | None = None
    llm_provider_id: str | None = None
    llm_model: str | None = None

    @model_validator(mode="after")
    def validate_pair(self) -> Budgets:
        from agentqa.models.catalog import PROVIDER_CATALOG
        from agentqa.models.drivers import is_google_native_decision_model
        from agentqa.models.routes import MODEL_PAIRS

        has_pinned = bool(self.llm_provider_id or self.decision_provider_id)
        if self.model_pair is not None and self.model_pair != "pinned" and self.model_pair not in MODEL_PAIRS:
            raise AgentQAValidationError(
                [
                    field_error(
                        ("budgets", "model_pair"), ErrorCode.INPUT_INVALID, f"pair không hỗ trợ: {self.model_pair}"
                    )
                ]
            )
        if (self.model_pair is None or self.model_pair == "pinned") and not has_pinned:
            raise AgentQAValidationError(
                [
                    field_error(
                        ("budgets", "model_pair"),
                        ErrorCode.INPUT_INVALID,
                        "cần model_pair hoặc pin llm_provider_id/decision_provider_id",
                    )
                ]
            )
        if self.decision_provider_id is not None:
            definition = PROVIDER_CATALOG.get(self.decision_provider_id)
            if definition is None:
                raise AgentQAValidationError(
                    [
                        field_error(
                            ("budgets", "decision_provider_id"),
                            ErrorCode.CAPABILITY_MISMATCH,
                            f"decision provider không tồn tại: {self.decision_provider_id}",
                        )
                    ]
                )
            expected_mode = definition.decision_mode
            if self.decision_provider_id == "google_gemini_decision" and self.decision_model:
                expected_mode = (
                    DecisionMode.NATIVE_SYSTEMONE
                    if is_google_native_decision_model(self.decision_model)
                    else DecisionMode.STRUCTURED_LLM
                )
            if expected_mode is not None and expected_mode is not self.decision_mode:
                raise AgentQAValidationError(
                    [
                        field_error(
                            ("budgets", "decision_mode"),
                            ErrorCode.CAPABILITY_MISMATCH,
                            (
                                f"decision_mode '{self.decision_mode.value}' "
                                f"không khớp provider '{self.decision_provider_id}'"
                            ),
                        )
                    ]
                )
        return self


class CalibrationManifest(StrictModel):
    schema_version: Literal["calibration-manifest/1"] = MANIFEST_SCHEMA
    profile_id: str
    version: str
    feature_schema: str
    question_set: str
    splits: dict[str, list[str]]
    search_space: SearchSpace = SearchSpace()
    quality_policy: QualityPolicy = QualityPolicy()
    budgets: Budgets
    seeds: list[int] = Field(default_factory=lambda: [20261010])
    verification: VerificationPlan | None = None

    @model_validator(mode="after")
    def validate_splits(self) -> CalibrationManifest:
        calibration = set(self.splits.get("calibration", []))
        pilot = set(self.splits.get("pilot", []))
        evaluation = set(self.splits.get("evaluation", []))
        if not calibration:
            raise AgentQAValidationError(
                [field_error(("splits", "calibration"), ErrorCode.INPUT_INVALID, "calibration split rỗng")]
            )
        if not evaluation:
            raise AgentQAValidationError(
                [field_error(("splits", "evaluation"), ErrorCode.INPUT_INVALID, "evaluation split rỗng")]
            )
        if calibration & evaluation or calibration & pilot or pilot & evaluation:
            raise AgentQAValidationError(
                [field_error(("splits",), ErrorCode.INPUT_INVALID, "split phải rời nhau theo family")]
            )
        if self.budgets.max_calls <= 0 or self.budgets.max_cost_usd <= 0:
            raise AgentQAValidationError([field_error(("budgets",), ErrorCode.INPUT_INVALID, "budget phải dương")])
        if not self.budgets.routes:
            raise AgentQAValidationError(
                [field_error(("budgets", "routes"), ErrorCode.INPUT_INVALID, "routes pin rỗng")]
            )
        return self

    def digest(self) -> str:
        return digest_content(self.model_dump(mode="json"))


def verify_calibration_decision_provenance(
    manifest: CalibrationManifest,
    *,
    actual_decision_mode: DecisionMode,
    actual_provider_id: str | None = None,
    actual_model: str | None = None,
) -> None:
    from agentqa.models.catalog import ROUTE_TO_PROVIDER_ID
    from agentqa.models.routes import resolve_pair

    errors = []
    if actual_decision_mode is not manifest.budgets.decision_mode:
        errors.append(
            field_error(
                ("budgets", "decision_mode"),
                ErrorCode.CAPABILITY_MISMATCH,
                (
                    f"Calibration yêu cầu decision_mode='{manifest.budgets.decision_mode.value}', "
                    f"nhận '{actual_decision_mode.value}'"
                ),
            )
        )
    _, decision_route = resolve_pair(manifest.budgets.model_pair)
    expected_provider = manifest.budgets.decision_provider_id or ROUTE_TO_PROVIDER_ID.get(decision_route)
    if expected_provider is not None and actual_provider_id is not None and actual_provider_id != expected_provider:
        errors.append(
            field_error(
                ("budgets", "decision_provider_id"),
                ErrorCode.CAPABILITY_MISMATCH,
                f"Calibration yêu cầu provider_id='{expected_provider}', nhận '{actual_provider_id}'",
            )
        )
    expected_model = manifest.budgets.decision_model or manifest.budgets.routes.get(decision_route.value)
    if expected_model is not None and actual_model is not None and actual_model != expected_model:
        errors.append(
            field_error(
                ("budgets", "decision_model"),
                ErrorCode.CAPABILITY_MISMATCH,
                f"Calibration yêu cầu model='{expected_model}', nhận '{actual_model}'",
            )
        )
    if errors:
        raise AgentQAValidationError(errors)


class CandidateResult(StrictModel):
    candidate_id: str
    ranker: str
    params: dict[str, float | int | str] = Field(default_factory=dict)


class TrialLabels(StrictModel):
    false_heal: bool = False
    correct_heal: bool = False
    refusal: bool = False
    unscorable: bool = False
    synthetic: bool = False


class CalibrationTrial(StrictModel):
    candidate_id: str
    case_key: str
    family: str
    split: str
    labels: TrialLabels


class CalibrationReceipt(StrictModel):
    schema_version: Literal["calibration-receipt/1"] = RECEIPT_SCHEMA
    profile_id: str
    version: str
    evidence: Literal["measured", "synthetic_test"]
    sample_units: int
    unscorable_units: int = 0
    groups: int
    bound_upper: float | None
    bound_method: str
    confidence: float
    refusal_coverage: float | None
    criteria_version: str = CRITERIA_VERSION
    profile_digest: str
    manifest_digest: str
    generated_at: datetime
    status: Literal["ready", "provisional"]
    reason: str | None = None
    ranking: list[dict] = Field(default_factory=list)
    sample_size: dict | None = None

    def as_dict(self) -> dict:
        return self.model_dump(mode="json")
