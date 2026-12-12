"""Timing diagram (UNVERIFIED against real VP output): one row per lifeline, state levels on the left,
step line over time, optional messages between lifelines, time axis at the bottom."""
from .canvas import text_width
from .style import BLUE, BLACK, WHITE, FS, FS_SMALL, finish_poly, log_edge
from .labels import edge_label

LEVEL_H, PAD = 22, 14


def render(spec, c, O):
    lls = spec["lifelines"]
    duration = spec.get("duration") or max(t for l in lls for t, _ in l["changes"]) + 10
    scale = spec.get("scale", 6)
    tick = spec.get("tick", 10)
    name_w = max(text_width(O.nm(l["name"]), FS) for l in lls) + 24
    state_w = max(text_width(O.tx(s), FS_SMALL) for l in lls for s in l["states"]) + 16
    x_name = 20
    x0 = x_name + name_w + state_w
    W = duration * scale
    y = 20
    geo = {}
    for l in lls:
        h = LEVEL_H * len(l["states"]) + 2 * PAD
        c.rect(x_name, y, name_w, h, BLUE, BLACK, 1)
        c.text(x_name + name_w / 2, y + h / 2, O.nm(l["name"]), FS)
        c.rect(x0, y, W, h, WHITE, BLACK, 1)
        lvl = {}
        for k, s in enumerate(l["states"]):
            ly = y + PAD + LEVEL_H * k + LEVEL_H / 2
            lvl[s] = ly
            c.text(x0 - 8, ly, O.tx(s), FS_SMALL, anchor="end")
            if k:
                c.line(x0, y + PAD + LEVEL_H * k, x0 + W, y + PAD + LEVEL_H * k, BLACK, 1, (1, 4))
        ch = sorted(l["changes"], key=lambda p: p[0])
        pts = []
        for i, (t, s) in enumerate(ch):
            px, py = x0 + t * scale, lvl[s]
            if pts:
                pts.append((px, pts[-1][1]))                  # hold previous level until the change
            pts.append((px, py))
        pts.append((x0 + W, pts[-1][1]))
        c.polyline(pts, BLACK, 1.5)
        geo[l["id"]] = (l, lvl, ch)
        y += h + 8
    # time axis
    c.line(x0, y + 2, x0 + W, y + 2, BLACK, 1)
    t = 0
    while t <= duration:
        c.line(x0 + t * scale, y + 2, x0 + t * scale, y + 7, BLACK, 1)
        c.text(x0 + t * scale, y + 17, str(t), FS_SMALL)
        t += tick

    def level_at(lid, t):
        l, lvl, ch = geo[lid]
        cur = ch[0][1]
        for tt, s in ch:
            if tt <= t:
                cur = s
        return lvl[cur]

    for m in spec.get("messages", []):
        p1 = (x0 + m["at"] * scale, level_at(m["from"], m["at"]))
        p2 = (x0 + m.get("to_at", m["at"]) * scale, level_at(m["to"], m.get("to_at", m["at"])))
        finish_poly(c, [p1, p2], head="open")
        log_edge(c,m['from'],m['to'],[p1,p2])
        if m.get("text"):
            edge_label(c,[p1,p2],O.tx(m['text']),FS_SMALL)
