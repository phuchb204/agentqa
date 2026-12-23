import pytest
from tools.demo import wikipedia

from agentqa.agent.healing import build_healer
from agentqa.agent.healing.healer import HealContext
from agentqa.agent.identity.guard import GuardContext, TargetGuard
from agentqa.agent.identity.resolver import SceneCandidate
from agentqa.contracts.actions import Operation
from agentqa.contracts.calibration import CalibrationProfile, RankerKind
from agentqa.contracts.healing import HealingActor
from agentqa.contracts.identity import TargetDescriptor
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
