from __future__ import annotations

import json
from typing import Any

from agentqa.agent.healing.features import scope_value
from agentqa.agent.healing.ranker import HeuristicRanker, RankContext, filter_candidates, score_candidates
from agentqa.agent.identity.resolver import SceneCandidate
from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.healing import HealingCandidateScore, HealingRanking, RankingOutcome
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.models import (
    GenerationMessage,
    GenerationMessageRole,
    GenerationRequest,
    GenerationTextPart,
    MessagePurpose,
    OutputFormat,
)
from agentqa.contracts.ports import GenerativeModelPort

SENTINEL_NONE = "none"
SENTINEL_CONTEXT = "need_more_context"


def _extract_json(raw_text: str) -> dict[str, Any] | None:
    text = raw_text.strip()
    if not text:
        return None
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()
    start = text.find("{")
    while start != -1:
        try:
            payload, _ = json.JSONDecoder().raw_decode(text[start:])
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
            continue
        if isinstance(payload, dict):
            return payload
        start = text.find("{", start + 1)
    return None


class GenerativeLLMRanker:
    def __init__(self, model: GenerativeModelPort, profile: CalibrationProfile) -> None:
        self._model = model
        self._profile = profile
        self._heuristic = HeuristicRanker(profile)

    async def rank(
        self,
        descriptor: TargetDescriptor,
        scene: list[SceneCandidate],
        context: RankContext,
    ) -> HealingRanking:
        filtered = filter_candidates(descriptor, scene, context)
        if not filtered:
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="no_eligible_candidates",
            )
        scored = score_candidates(descriptor, filtered, self._profile, context)[: self._profile.max_candidates]
        shortlist = [candidate for candidate, _, _ in scored]
        candidate_ids = {candidate.candidate_id for candidate in shortlist}
        payload = {
            "node_id": context.node_id,
            "operation": context.operation.value if context.operation else None,
            "original_target": {
                "intent": descriptor.intent,
                "role": descriptor.role,
                "name": descriptor.name,
                "entity_scope": scope_value(descriptor),
                "attributes": dict(descriptor.attributes),
            },
            "candidates": [
                {
                    "id": candidate.candidate_id,
                    "role": candidate.role,
                    "name": candidate.name,
                    "text": candidate.text,
                    "entity_text": candidate.entity_text,
                    "attributes": dict(candidate.attributes),
                    "visible": candidate.visible,
                    "enabled": candidate.enabled,
                }
                for candidate in shortlist
            ],
            "response_schema": {
                "selected": "candidate_id trong danh sách candidates, hoặc 'none', hoặc 'need_more_context'",
                "confidence": "số thực trong [0, 1]",
                "margin": "chênh lệch độ chắc chắn giữa ứng viên đứng nhất và đứng nhì trong [0, 1]",
                "rationale": "lý do ngắn gọn bằng tiếng Việt",
            },
        }
        request = GenerationRequest(
            purpose=MessagePurpose.DECIDE,
            schema_name="healing_ranker",
            schema_version="1",
            prompt_ref=f"healing://llm/{self._profile.profile_id}/{self._profile.version}",
            output_format=OutputFormat.JSON_OBJECT,
            max_output_tokens=512,
            reasoning_variant="low",
            messages=[
                GenerationMessage(
                    role=GenerationMessageRole.SYSTEM,
                    parts=[
                        GenerationTextPart(
                            text=(
                                "Bạn là bộ chọn ứng viên phục hồi locator an toàn cho kiểm thử web. "
                                "Chỉ trả về đúng một JSON object theo response_schema. "
                                "Nếu nhiều ứng viên trùng danh tính hoặc mơ hồ không phân biệt được, "
                                "BẮT BUỘC trả selected='none' với confidence thấp."
                            )
                        )
                    ],
                ),
                GenerationMessage(
                    role=GenerationMessageRole.USER,
                    parts=[GenerationTextPart(text=json.dumps(payload, ensure_ascii=False))],
                ),
            ],
        )
        result = await self._model.generate(request)
        parsed = result.structured if isinstance(result.structured, dict) else _extract_json(result.raw_text or "")
        if not isinstance(parsed, dict):
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="llm_invalid_output",
                scores=[score for _, score, _ in scored],
            )
        selected = parsed.get("selected")
        raw_conf = parsed.get("confidence")
        raw_margin = parsed.get("margin")
        confidence = float(raw_conf) if isinstance(raw_conf, (int, float)) and not isinstance(raw_conf, bool) else 0.0
        margin = (
            float(raw_margin)
            if isinstance(raw_margin, (int, float)) and not isinstance(raw_margin, bool)
            else confidence
        )
        if not (0.0 <= confidence <= 1.0) or not (0.0 <= margin <= 1.0):
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="llm_invalid_scores",
                scores=[score for _, score, _ in scored],
            )
        if selected == SENTINEL_CONTEXT:
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.NEED_MORE_CONTEXT,
                reason="llm_need_more_context",
                margin=margin,
                scores=[score for _, score, _ in scored],
            )
        if selected == SENTINEL_NONE or not isinstance(selected, str) or selected not in candidate_ids:
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="llm_refused" if selected == SENTINEL_NONE else "llm_unknown_candidate",
                margin=margin,
                scores=[score for _, score, _ in scored],
            )
        base_by_id = {score.candidate_id: score for _, score, _ in scored}
        chosen_base = base_by_id[selected]
        chosen_score = HealingCandidateScore(
            candidate_id=selected,
            score=round(confidence, 4),
            feature_scores=dict(chosen_base.feature_scores),
            missing=list(chosen_base.missing),
            reasons=[*chosen_base.reasons, f"llm_confidence={confidence:.4f}"],
        )
        rest = [score for _, score, _ in scored if score.candidate_id != selected]
        ordered = [chosen_score, *rest]
        if confidence < self._profile.min_score:
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="llm_below_min_score",
                margin=margin,
                scores=ordered,
            )
        if margin < self._profile.margin_min:
            return HealingRanking(
                ranker=RankerKind.LLM,
                profile_id=self._profile.profile_id,
                profile_version=self._profile.version,
                outcome=RankingOutcome.REFUSE,
                reason="llm_low_margin",
                margin=margin,
                scores=ordered,
            )
        return HealingRanking(
            ranker=RankerKind.LLM,
            profile_id=self._profile.profile_id,
            profile_version=self._profile.version,
            outcome=RankingOutcome.RECOVER,
            margin=margin,
            scores=ordered,
        )
