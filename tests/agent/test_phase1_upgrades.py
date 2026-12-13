from __future__ import annotations

import io
from uuid import uuid4

import pytest

from agentqa.agent.healing import GenerativeLLMRanker, RankContext, build_ranker
from agentqa.agent.history import ActionHistory
from agentqa.agent.identity.resolver import SceneCandidate
from agentqa.agent.observation.hybrid import CapabilityGate, HybridPolicy
from agentqa.agent.observation.vision import render_set_of_marks
from agentqa.agent.planning.observation import AgentObservation
from agentqa.agent.planning.planner import PlanningPlan, Subgoal
from agentqa.agent.policies.cascade import JevCascadePolicy
from agentqa.agent.policies.llm import LLMPolicy
from agentqa.agent.policies.profiles import CASCADE_PROFILE, LLM_PROFILE
from agentqa.contracts.actions import Operation
from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.healing import RankingOutcome
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.models import GenerationImagePart, GenerationRequest, GenerationResult
from agentqa.contracts.observation import Modality, SemanticCandidate, VisionMark


class _FakeGenerative:
    def __init__(self, reply: dict) -> None:
        self._reply = reply
        self.requests: list[GenerationRequest] = []

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        self.requests.append(request)
        return GenerationResult(
            model="fake-llm",
            raw_text="",
            structured=self._reply,
        )


class _UnusedDecision:
    async def decide(self, request):
        raise AssertionError("Decision model should not be called on planned navigate")


@pytest.mark.asyncio
async def test_generative_llm_ranker_recovers_and_refuses() -> None:
    profile = CalibrationProfile(profile_id="test", version="1", ranker=RankerKind.LLM, min_score=0.6, margin_min=0.1)
    model = _FakeGenerative({"selected": "c1", "confidence": 0.92, "margin": 0.4, "rationale": "khớp ngữ nghĩa"})
    ranker = build_ranker(profile, None, generative=model)
    assert isinstance(ranker, GenerativeLLMRanker)
    scene = [
        SceneCandidate(candidate_id="c0", role="button", name="Hủy", box=(10, 10, 80, 30)),
        SceneCandidate(candidate_id="c1", role="button", name="Gỡ bỏ mục", box=(100, 10, 100, 30)),
    ]
    descriptor = TargetDescriptor(intent="delete_item", role="button", name="Xoá việc")
    ranking = await ranker.rank(descriptor, scene, RankContext(node_id="n1", operation=Operation.CLICK))
    assert ranking.outcome == RankingOutcome.RECOVER
    assert ranking.ranker == RankerKind.LLM
    assert ranking.scores[0].candidate_id == "c1"


def test_render_set_of_marks_produces_valid_png() -> None:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (200, 100), (255, 255, 255)).save(buf, format="PNG")
    marked = render_set_of_marks(buf.getvalue(), [VisionMark(marker_id="m0", x=10, y=20, width=50, height=30)])
    assert marked != buf.getvalue()
    with Image.open(io.BytesIO(marked)) as img:
        assert img.size == (200, 100)


def test_hybrid_policy_scoped_ambiguity_ignores_unrelated_duplicates() -> None:
    policy = HybridPolicy(CapabilityGate(), model="deepseek-v4.1-flash-1017")
    candidates = [
        SemanticCandidate(candidate_id="c0", role="button", name="Xoá", entity_key="Việc A"),
        SemanticCandidate(candidate_id="c1", role="button", name="Xoá", entity_key="Việc B"),
        SemanticCandidate(candidate_id="c2", role="button", name="Lưu"),
    ]
    target = TargetDescriptor(intent="save", role="button", name="Lưu")
    decision = policy.decide(target=target, candidates=candidates)
    assert decision.use_image is False
    assert decision.reason == "semantic_sufficient"


@pytest.mark.asyncio
async def test_llm_policy_attaches_image_part_and_accepts_vision_marks() -> None:
    model = _FakeGenerative(
        {
            "decision": "action",
            "operation": "click",
            "candidate": "m0",
            "confidence": 0.9,
            "progress": 0.5,
            "rationale": "chọn ô thị giác m0",
        }
    )
    policy = LLMPolicy(model, profile=LLM_PROFILE)
    obs = AgentObservation(
        observation_id=uuid4(),
        scene_version=1,
        modality=Modality.VISION_FIRST,
        candidates=[SemanticCandidate(candidate_id="c0", role="button", name="")],
        payload={"marks": [{"marker_id": "m0", "x": 10, "y": 10, "width": 40, "height": 40}]},
        image_ref="vision://1/viewport",
        image_media_type="image/png",
        image_sha256="a" * 64,
        vision_marks={"m0": "c0"},
    )
    plan = PlanningPlan(plan_id="p1", version="1", goal="Chọn ô màu đỏ")
    outcome = await policy.propose(observation=obs, plan=plan, history=ActionHistory(run_snapshot_digest="d1"))
    assert outcome.proposal is not None
    assert outcome.proposal.candidate_id == "m0"
    assert any(isinstance(part, GenerationImagePart) for part in model.requests[0].messages[-1].parts)


@pytest.mark.asyncio
async def test_cascade_policy_handles_initial_navigate_without_degradation() -> None:
    policy = JevCascadePolicy(_UnusedDecision(), profile=CASCADE_PROFILE)
    obs = AgentObservation(observation_id=uuid4(), scene_version=1, modality=Modality.SEMANTIC, candidates=[])
    plan = PlanningPlan(
        plan_id="p1",
        version="1",
        goal="Mở trang chính",
        subgoals=(Subgoal(subgoal_id="node:open", goal="navigate", node_ids=("open",), value_hint="/login"),),
    )
    outcome = await policy.propose(observation=obs, plan=plan, history=ActionHistory(run_snapshot_digest="d1"))
    assert outcome.degraded is False
    assert outcome.proposal is not None
    assert outcome.proposal.operation is Operation.NAVIGATE
