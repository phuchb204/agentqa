from __future__ import annotations

from hashlib import sha256
from ipaddress import ip_address
from urllib.parse import urlsplit

from agentqa.platform.security.egress import system_resolver

URL = "https://vi.wikipedia.org/wiki/Wikipedia:Trang_Ch%C3%ADnh"
SITE = "wikipedia-vietnamese"
CONTROL = "wikipedia_faq"
RECOVERY = "wikipedia_faq_recovery"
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
