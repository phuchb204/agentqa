from __future__ import annotations

from hashlib import sha256
from ipaddress import ip_address
from urllib.parse import urlsplit

from agentqa.contracts.calibration import LIVE_DECISION_PROFILE
from agentqa.contracts.canonical import digest_content
from agentqa.platform.security.egress import system_resolver

URL = "https://vi.wikipedia.org/wiki/Wikipedia:Trang_Ch%C3%ADnh"
SITE = "wikipedia-vietnamese"
CONTROL = "wikipedia_faq"
RECOVERY = "wikipedia_faq_recovery"
AI_RECOVERY = "wikipedia_faq_ai_recovery"
HEADING = "Wikipedia:Câu hỏi thường gặp"
GOAL = f"Từ Trang Chính Wikipedia tiếng Việt, bấm liên kết FAQ. Trang đích phải hiển thị tiêu đề “{HEADING}”."


def public_endpoint() -> str | None:
    host = urlsplit(URL).hostname
    try:
        addresses = [ip_address(value) for value in system_resolver(host)]
    except (OSError, ValueError):
        return None
    if not addresses or any(not ip.is_global or ip.is_multicast for ip in addresses):
        return None
    return f"{host}:443:" + "|".join(str(ip) for ip in sorted(addresses, key=lambda ip: ip.version))


def requirement() -> dict:
    return {
        "schema_version": "requirement/1",
        "logical_key": CONTROL,
        "text": GOAL,
        "source_refs": [CONTROL],
        "acceptance_statements": [GOAL],
    }


def faq_case(*, stale: bool) -> dict:
    digest = sha256(GOAL.encode()).hexdigest()
    link = {"intent": "open_faq", "role": "link", "name": "FAQ"}
    if stale:
        link["locators"] = [{"kind": "css", "value": "#faq-old"}]
    return {
        "schema_version": "case/1",
        "logical_key": RECOVERY if stale else CONTROL,
        "title": "Wikipedia · Phục hồi liên kết FAQ" if stale else "Wikipedia · Mở liên kết FAQ",
        "goal": GOAL,
        "requirements": [CONTROL],
        "source_defs": {
            CONTROL: {
                "source_content_digest": digest,
                "anchor": {"type": "section", "value": CONTROL},
                "quote_digest": digest,
                "provenance": "user",
            }
        },
        "nodes": [
            {
                "id": "open_home",
                "kind": "action",
                "operation": "navigate",
                "value": {"kind": "literal", "value": URL},
                "side_effect": "read",
            },
            {
                "id": "home",
                "kind": "checkpoint",
                "assertions": [
                    {
                        "id": "faq_link_visible",
                        "required": True,
                        "target": {"intent": "faq_link", "role": "link", "name": "FAQ"},
                        "comparator": "visible",
                        "expected": {"kind": "literal", "value": True},
                        "source_refs": [CONTROL],
                    }
                ],
            },
            {"id": "open_faq", "kind": "action", "operation": "click", "target": link, "side_effect": "read"},
            {
                "id": "result",
                "kind": "checkpoint",
                "assertions": [
                    {
                        "id": "faq_heading",
                        "required": True,
                        "target": {"intent": "faq_heading", "role": "heading", "name": HEADING},
                        "comparator": "visible",
                        "expected": {"kind": "literal", "value": True},
                        "source_refs": [CONTROL],
                    }
                ],
            },
        ],
        "completion": {
            "required_nodes": ["open_home", "home", "open_faq", "result"],
            "required_assertions": ["faq_link_visible", "faq_heading"],
        },
    }


def ai_faq_case() -> dict:
    case = faq_case(stale=True)
    case["logical_key"] = AI_RECOVERY
    case["title"] = "Wikipedia · Phục hồi bằng AI khi liên kết đổi tên"
    action = next(node for node in case["nodes"] if node["id"] == "open_faq")
    action["target"] = {
        "intent": "Mở trang tổng hợp những câu hỏi người đọc thường gặp",
        "role": "link",
        "name": "Những câu hỏi phổ biến",
        "locators": [{"kind": "css", "value": "#help-questions-old"}],
    }
    return case


def summarize_ai_run(evidence: dict) -> dict:
    detail = evidence["detail"]
    snapshot = detail["snapshot"]
    usage = detail["usage"] or {}
    records = evidence["healing"]
    record = records[0] if records else {}
    ranking = record.get("ranking") or {}
    decision = ranking.get("decision_evidence") or {}
    answer = decision.get("answer") or {}
    choice = answer.get("choice")
    selected = decision.get("criteria", {}).get(choice)
    target = record.get("actual_target") or {}
    assertions = [a for execution in detail["executions"] for a in execution["assertions"]]
    checks = {
        "case": snapshot["content_digests"] == [digest_content(ai_faq_case())] and evidence["case"] == ai_faq_case(),
        "profile": snapshot["policy"] == "replay_healing" and snapshot.get("calibration_ref") == LIVE_DECISION_PROFILE,
        "fresh_call": snapshot.get("cache_profile") == "off"
        and usage.get("settled_calls") == 1
        and usage.get("unknown_calls") == 0,
        "provider": decision.get("provider") == "opencode_go_decision"
        and decision.get("model") == "gemini-decision-2"
        and decision.get("mode") == "native_systemone",
        "selection": ranking.get("ranker") == "decision"
        and selected == target.get("name") == "FAQ"
        and target.get("role") == "link",
        "action": len(records) == 1
        and record.get("decision") == "recovered"
        and record.get("node_id") == "open_faq"
        and record.get("dispatch_outcome") == "succeeded"
        and bool(record.get("guard_checks")),
        "verification": len(assertions) == 2
        and {
            a["assertion_id"] for a in assertions if a["result"] == "passed" and a["proof"].get("evidence") == "present"
        }
        == {"faq_link_visible", "faq_heading"},
        "result": detail["verdict"] == "passed" and detail["gate"] == "refused" and "healed" in detail["reasons"],
    }
    return {
        "run_id": detail["run_id"],
        "verified": all(checks.values()),
        "checks": checks,
        "model": decision.get("model"),
        "rule_outcome": decision.get("rule_outcome"),
        "rule_margin": decision.get("rule_margin"),
        "choice": choice,
        "name": selected,
        "confidence": answer.get("confidence"),
        "margin": ranking.get("margin"),
        "duration_ms": decision.get("duration_ms"),
        "usage": usage,
    }
