from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agentqa.agent.browser.contexts import ContextRegistry
from agentqa.agent.identity.resolver import SceneCandidate

SCENE_SCRIPT = """
() => {
  const roleOf = (el) => {
    const explicit = el.getAttribute('role');
    if (explicit) return explicit;
    const tag = el.tagName.toLowerCase();
    if (tag === 'input') {
      const type = (el.getAttribute('type') || 'text').toLowerCase();
      if (['button', 'submit', 'reset'].includes(type)) return 'button';
      if (type === 'checkbox') return 'checkbox';
      if (type === 'radio') return 'radio';
      return 'textbox';
    }
    if (tag === 'button') return 'button';
    if (tag === 'a') return 'link';
    if (tag === 'select') return 'combobox';
    if (tag === 'textarea') return 'textbox';
    if (tag === 'li') return 'listitem';
    if (['h1', 'h2', 'h3', 'h4', 'h5', 'h6'].includes(tag)) return 'heading';
    if (tag === 'form') return 'form';
    if (tag === 'img') return 'img';
    if (tag === 'canvas') return 'canvas';
    if (tag === 'svg') return 'svg';
    return tag;
  };
  const nodes = Array.from(
    document.querySelectorAll(
      'button,a,input,select,textarea,li,h1,h2,h3,img,canvas,svg,[role],[role="status"],[role="alert"],.job-status,.cart-error,[data-status]'
    )
  ).slice(0, 300);
  const candidates = nodes.map((el, index) => {
    const attributes = {};
    const attrNames = [
      'id', 'name', 'data-testid', 'data-item-id',
      'data-hotspot', 'data-color', 'placeholder', 'type',
    ];
    for (const name of attrNames) {
      const value = el.getAttribute(name);
      if (value !== null) attributes[name] = value;
    }
    const label = el.labels && el.labels.length ? el.labels[0].textContent : null;
    if (label) attributes['label'] = label.trim();
    const accessible = el.getAttribute('aria-label')
      || el.getAttribute('alt')
      || (label ? label.trim() : '')
      || (el.textContent || '').trim();
    const row = el.closest('li,tr,[data-entity-row]');
    const rect = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
    const box = rect && rect.width > 0 && rect.height > 0
      ? [Math.round(rect.x), Math.round(rect.y), Math.round(rect.width), Math.round(rect.height)]
      : null;
    const tag = el.tagName.toLowerCase();
    const inputType = (el.getAttribute('type') || '').toLowerCase();
    let value = null;
    if ((tag === 'input' && inputType !== 'password') || tag === 'textarea' || tag === 'select') {
      value = typeof el.value === 'string' ? el.value.slice(0, 200) : null;
    }
    let checked = null;
    if (tag === 'input' && (inputType === 'checkbox' || inputType === 'radio')) {
      checked = !!el.checked;
    }
    let options = [];
    if (tag === 'select' && el.options) {
      options = Array.from(el.options).slice(0, 40).map((opt) => ({
        value: String(opt.value || ''),
        label: String(opt.textContent || '').trim().slice(0, 80),
        selected: !!opt.selected,
      }));
    }
    return {
      candidate_id: 'c' + index,
      role: roleOf(el),
      link_title: tag === 'a' ? (el.getAttribute('title') || '').slice(0, 120) : '',
      name: accessible.slice(0, 120),
      text: (el.textContent || '').trim().slice(0, 200),
      visible: !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length),
      enabled: !el.disabled,
      checked,
      attributes,
      entity_text: row ? (row.textContent || '').trim().slice(0, 200) : null,
      box,
      value,
      options,
    };
  });
  return {
    url: String(window.location ? window.location.href : ''),
    title: String(document.title || ''),
    viewport: {
      width: Number(window.innerWidth || 1280),
      height: Number(window.innerHeight || 720),
      device_scale_factor: Number(window.devicePixelRatio || 1),
    },
    candidates,
  };
}
"""


@dataclass(frozen=True)
class SceneSnapshotMeta:
    url: str = ""
    title: str | None = None
    viewport_width: int = 1280
    viewport_height: int = 720
    device_scale_factor: float = 1.0
    candidates: list[SceneCandidate] = field(default_factory=list)


def _to_candidate(item: dict[str, Any]) -> SceneCandidate:
    raw_box = item.get("box")
    box = None
    if isinstance(raw_box, list) and len(raw_box) == 4:
        box = (float(raw_box[0]), float(raw_box[1]), float(raw_box[2]), float(raw_box[3]))
    raw_options = item.get("options")
    options = tuple(dict(opt) for opt in raw_options if isinstance(opt, dict)) if isinstance(raw_options, list) else ()
    attrs = dict(item.get("attributes", {}))
    if item.get("value") is not None and "value" not in attrs:
        attrs["value"] = str(item["value"])
    return SceneCandidate(
        candidate_id=item["candidate_id"],
        role=item.get("role"),
        link_title=item.get("link_title", ""),
        name=item.get("name"),
        text=item.get("text"),
        visible=bool(item.get("visible", True)),
        enabled=bool(item.get("enabled", True)),
        checked=item.get("checked") if isinstance(item.get("checked"), bool) else None,
        attributes=attrs,
        entity_text=item.get("entity_text"),
        box=box,
        value=str(item["value"]) if item.get("value") is not None else None,
        options=options,
    )


class PlaywrightSceneProvider:
    def __init__(self, contexts: ContextRegistry) -> None:
        self._contexts = contexts

    async def scene_with_meta(self, context_key: str) -> SceneSnapshotMeta:
        page = await self._contexts.page(context_key)
        raw: Any = await page.evaluate(SCENE_SCRIPT)
        if isinstance(raw, list):
            return SceneSnapshotMeta(
                url=getattr(page, "url", "") or "",
                title=None,
                candidates=[_to_candidate(item) for item in raw],
            )
        vp = raw.get("viewport") if isinstance(raw, dict) else {}
        items = raw.get("candidates", []) if isinstance(raw, dict) else []
        title = raw.get("title") if isinstance(raw, dict) else None
        return SceneSnapshotMeta(
            url=str(raw.get("url") or getattr(page, "url", "") or "") if isinstance(raw, dict) else "",
            title=str(title) if isinstance(title, str) and title.strip() else None,
            viewport_width=int((vp or {}).get("width", 1280)),
            viewport_height=int((vp or {}).get("height", 720)),
            device_scale_factor=float((vp or {}).get("device_scale_factor", 1.0)),
            candidates=[_to_candidate(item) for item in items],
        )

    async def scene(self, context_key: str) -> list[SceneCandidate]:
        snapshot = await self.scene_with_meta(context_key)
        return snapshot.candidates
