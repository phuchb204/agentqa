from unittest.mock import AsyncMock, Mock

import pytest
from tools import start_demo
from tools.demo import wikipedia

from agentqa.agent.healing import build_healer
from agentqa.agent.healing.healer import HealContext
from agentqa.agent.identity.guard import GuardContext, TargetGuard
from agentqa.agent.identity.resolver import SceneCandidate
from agentqa.contracts.actions import Operation
from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.healing import HealingActor
from agentqa.contracts.identity import TargetDescriptor
from agentqa.contracts.models import ChoiceAnswer, DecisionResult
from agentqa.platform.revisions.service import validate_content


@pytest.mark.parametrize("addresses", [[], ["127.0.0.1"], ["::1"], ["1.1.1.1", "192.168.1.1"], ["ff02::1"]])
def test_wikipedia_rejects_non_public_destinations(monkeypatch, addresses):
    monkeypatch.setattr(wikipedia, "system_resolver", lambda host: addresses)
    assert wikipedia.public_endpoint() is None


def test_wikipedia_endpoint_keeps_both_ip_versions(monkeypatch):
    monkeypatch.setattr(wikipedia, "system_resolver", lambda host: ["2606:4700:4700::1111", "1.1.1.1"])
    assert wikipedia.public_endpoint() == "vi.wikipedia.org:443:1.1.1.1|2606:4700:4700::1111"


def test_wikipedia_dns_unavailable(monkeypatch):
    def unavailable(host):
        raise OSError

    monkeypatch.setattr(wikipedia, "system_resolver", unavailable)
    assert wikipedia.public_endpoint() is None


@pytest.mark.asyncio
async def test_wikipedia_startup_retries_temporary_dns_failure(monkeypatch):
    resolve = Mock(side_effect=[OSError(), [], ["1.1.1.1"]])
    monkeypatch.setattr(wikipedia, "system_resolver", resolve)
    monkeypatch.setattr(start_demo.asyncio, "sleep", AsyncMock())
    assert await start_demo.resolve_wikipedia() == "vi.wikipedia.org:443:1.1.1.1"
    assert resolve.call_count == 3


@pytest.mark.asyncio
async def test_default_demo_never_silently_becomes_taskboard(monkeypatch):
    resolve = Mock(return_value=["127.0.0.1"])
    monkeypatch.setattr(wikipedia, "system_resolver", resolve)
    monkeypatch.setattr(start_demo.asyncio, "sleep", AsyncMock())
    bootstrap = AsyncMock()
    monkeypatch.setattr(start_demo.roles, "bootstrap_profile", bootstrap)
    args = start_demo.argparse.Namespace(app=False, offline=False, check=False, taskboard=False)
    with pytest.raises(start_demo.StartupError, match="--taskboard"):
        await start_demo.start(args)
    assert resolve.call_count == 3
    bootstrap.assert_not_awaited()


@pytest.mark.asyncio
async def test_wikipedia_recovery_only_changes_link_locator():
    normal = wikipedia.faq_case(stale=False)
    broken = wikipedia.faq_case(stale=True)
    validate_content("requirement", wikipedia.requirement())
    for case in (normal, broken):
        validate_content("case", case)
        assert all(node.get("side_effect", "read") == "read" for node in case["nodes"])
    assert normal["nodes"][0]["value"]["value"] == wikipedia.URL
    original = TargetDescriptor.model_validate(normal["nodes"][2]["target"])
    stale = TargetDescriptor.model_validate(broken["nodes"][2]["target"])
    assert broken["nodes"][2]["target"].pop("locators") == [{"kind": "css", "value": "#faq-old"}]
    assert normal["nodes"] == broken["nodes"]
    assert normal["completion"] == broken["completion"]
    scene = [
        SceneCandidate(candidate_id="c1", role="link", name="FAQ"),
        SceneCandidate(candidate_id="c2", role="link", name="Thư viện"),
    ]
    guard = TargetGuard()
    context = GuardContext(operation=Operation.CLICK)
    assert guard.check(original, scene, context).allowed
    assert guard.check(stale, scene, context).reason == "no_candidate"
    healer = build_healer(CalibrationProfile(profile_id="demo", version="1", ranker=RankerKind.CASCADE))
    decision = await healer.recover(
        stale, scene, HealContext(actor=HealingActor.ACTION, node_id="open_faq", operation=Operation.CLICK)
    )
    assert decision.recovered_target == original


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "confidence, second, reason", [(0.9, 0.1, None), (0.54, 0.1, "low_confidence"), (0.9, 0.45, "ambiguous_margin")]
)
async def test_wikipedia_ai_requires_new_choice_without_heading_hint(confidence, second, reason):
    case = wikipedia.ai_faq_case()
    validate_content("case", case)
    original = wikipedia.faq_case(stale=False)
    assert case["completion"] == original["completion"]
    assert [node for node in case["nodes"] if node["kind"] == "checkpoint"] == [
        node for node in original["nodes"] if node["kind"] == "checkpoint"
    ]
    descriptor = TargetDescriptor.model_validate(case["nodes"][2]["target"])
    scene = [SceneCandidate(candidate_id=f"c{i}", role="link", name=f"Trang {i}") for i in range(30)]
    scene.append(SceneCandidate(candidate_id="late", role="link", name="FAQ", link_title=wikipedia.HEADING))
    scene.append(SceneCandidate(candidate_id="other", role="link", name="Hỏi đáp"))
    requests = []

    class TestDecision:
        async def decide(self, request):
            requests.append(request)
            criteria = request.questions[0].criteria
            probabilities = dict.fromkeys(criteria, 0.0)
            probabilities.update(late=1 - second, other=second)
            return DecisionResult(
                model="fake",
                answers={
                    "heal_target": ChoiceAnswer(choice="late", confidence=confidence, probabilities=probabilities)
                },
            )

    profile = CalibrationProfile(profile_id="demo", version="1", ranker=RankerKind.DECISION)
    context = HealContext(actor=HealingActor.ACTION, node_id="open_faq", operation=Operation.CLICK)
    unavailable = await build_healer(profile).recover(descriptor, scene, context)
    assert not unavailable.recovered and unavailable.record.refusal_reason.startswith("model_unavailable")
    result = await build_healer(profile, decision=TestDecision()).recover(descriptor, scene, context)
    assert len(requests) == 1
    assert wikipedia.HEADING not in requests[0].model_dump_json()
    assert "FAQ" not in requests[0].state["intent"]
    assert len(requests[0].state["candidates"]) == 24
    assert requests[0].questions[0].criteria["late"] == "FAQ"
    assert result.record.ranking.decision_evidence.answer.choice == "late"
    if reason:
        assert not result.recovered and result.record.refusal_reason.startswith(reason)
    else:
        assert result.recovered_target.name == "FAQ"
