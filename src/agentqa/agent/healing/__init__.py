from __future__ import annotations

from agentqa.agent.healing.cascade import CascadeRanker
from agentqa.agent.healing.features import FEATURE_KEYS, candidate_features, descriptor_signature, name_similarity
from agentqa.agent.healing.healer import AsyncHeuristicRanker, HealContext, HealDecision, Healer, build_runtime_target
from agentqa.agent.healing.llm_ranker import GenerativeLLMRanker
from agentqa.agent.healing.model import ModelRanker
from agentqa.agent.healing.ranker import HeuristicRanker, RankContext, filter_candidates, score_candidates
from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.ports import DecisionModelPort, GenerativeModelPort


def build_ranker(
    profile: CalibrationProfile,
    decision: DecisionModelPort | None,
    *,
    generative: GenerativeModelPort | None = None,
):
    heuristic = HeuristicRanker(profile)
    if profile.ranker == RankerKind.DECISION:
        return ModelRanker(decision, profile)
    if profile.ranker == RankerKind.HEURISTIC:
        return AsyncHeuristicRanker(heuristic)
    if profile.ranker == RankerKind.LLM:
        if generative is not None:
            return GenerativeLLMRanker(generative, profile)
        if decision is not None:
            return ModelRanker(decision, profile)
        return AsyncHeuristicRanker(heuristic)
    if decision is None:
        if generative is not None:
            return CascadeRanker(heuristic, GenerativeLLMRanker(generative, profile), profile)
        return AsyncHeuristicRanker(heuristic)
    decision_ranker = ModelRanker(decision, profile)
    llm_fallback = GenerativeLLMRanker(generative, profile) if generative is not None else None
    return CascadeRanker(heuristic, decision_ranker, profile, llm_fallback=llm_fallback)


def build_healer(
    profile: CalibrationProfile,
    *,
    decision: DecisionModelPort | None = None,
    generative: GenerativeModelPort | None = None,
) -> Healer:
    return Healer(profile=profile, ranker=build_ranker(profile, decision, generative=generative))


__all__ = [
    "FEATURE_KEYS",
    "AsyncHeuristicRanker",
    "CascadeRanker",
    "GenerativeLLMRanker",
    "HealContext",
    "HealDecision",
    "Healer",
    "HeuristicRanker",
    "ModelRanker",
    "RankContext",
    "build_healer",
    "build_ranker",
    "build_runtime_target",
    "candidate_features",
    "descriptor_signature",
    "filter_candidates",
    "name_similarity",
    "score_candidates",
]
