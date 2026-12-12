"""Use case diagram (VP style): blue system boundary, blue ellipses, stick-figure actors."""
from .canvas import wrap_text, text_width
from .geom import Box
from .style import BLUE, BLACK, WHITE, FS, actor, finish_poly, log_edge
from .routing import route_all
from .labels import edge_label

ELL_MIN_W, ELL_MIN_H = 98, 46


def fit_ellipse(name, ep=None, size=None):
    if size:
        w, h = size
        lines=wrap_text(name,0.78*w,FS)
        return w,max(h,14*len(lines)+24),lines
    for w in range(ELL_MIN_W, 280, 10):
        lines = wrap_text(name, 0.82 * w, FS)
        if len(lines) <= 2 and max(map(lambda s:text_width(s,FS),lines),default=0)<=.82*w:
            break
    h = max(ELL_MIN_H, 14 * len(lines) + 24)
    if ep:
        w = max(w, 150, int(max(text_width(e, FS) for e in ep) * 1.1) + 30)
        h = max(h, 132 + 14 * (len(ep) - 1))
    return w, h, lines


def actor_size(a, O):
    """(w, h) of the clipping box; system actors are boxes."""
    if a.get("kind") == "system":
        w = max(text_width(O.nm(a["name"]), FS), text_width(O.stereotype("system", False), FS)) + 28
        return w, 46
    return max(30, text_width(O.nm(a["name"]), FS)), 79


def render(spec, c, O):
    nodes, kinds = {}, {}
    uc_list = spec.get("usecases", [])
    for u in uc_list:
        cx, cy = u["at"]
        w, h, lines = fit_ellipse(O.nm(u["name"]), u.get("extension_points"), u.get("size"))
        nodes[u["id"]] = Box(cx, cy, w, h, "ellipse")
        kinds[u["id"]] = "ellipse"
        u["_fit"] = (w, h, lines)
    for a in spec.get("actors", []):
        cx, cy = a["at"]
        w, h = actor_size(a, O)
        if a.get("kind") == "system":
            nodes[a["id"]] = Box(cx, cy, w, h, "rect")
        else:
            nodes[a["id"]] = Box(cx, cy + 9, w, h, "rect")
        nodes[a["id"]].actor = a.get("kind") != "system"
    c.nodes = {k: (b.x1, b.y1, b.x2, b.y2) for k, b in nodes.items()}
    c.node_kind = kinds

    # ---- system boundaries ---------------------------------------------------------------
    systems = list(spec.get("systems", []))
    if spec.get("system") is not None:
        s0 = dict(spec["system"]); s0.setdefault("id", "_sys")
        systems.append(s0)
    for sysd in systems:
        if "box" in sysd:
            bx, by, bw, bh = sysd["box"]
        else:
            sid = sysd["id"]
            members = [nodes[u["id"]] for u in uc_list
                       if not u.get("outside") and (u.get("system", "_sys" if spec.get("system") is not None else None) == sid
                                                    or (len(systems) == 1 and "system" not in u))]
            if not members:
                continue
            pad = sysd.get("padding", 28)
            bx = min(m.x1 for m in members) - pad
            bw = max(m.x2 for m in members) + pad - bx
            by = min(m.y1 for m in members) - pad - 16
            bh = max(m.y2 for m in members) + pad - by
        c.rect(bx, by, bw, bh, BLUE, BLACK, 1)
        if sysd.get("name"):
            c.text(bx + bw / 2, by + 11, O.tx(sysd["name"]), FS)

    # ---- relations ----------------------------------------------------------------------------
    relations=spec.get('relations',[])
    routes=route_all(nodes,relations,default='straight')
    c._planned_edges=[(r['from'],r['to'],pts) for r,pts in zip(relations,routes)]
    for r,pts in zip(relations,routes):
        A, B = nodes[r["from"]], nodes[r["to"]]
        t = r.get("type", "assoc")
        log_edge(c, r["from"], r["to"], pts)
        if t in ("include", "extend"):
            finish_poly(c, pts, head="open", dash=(5, 4))
            lab = r.get("label") or O.stereotype(t)
            edge_label(c,pts,lab,FS)
        elif t in ("generalize", "generalization"):
            finish_poly(c, pts, head="hollow")
        else:
            finish_poly(c, pts)
            if r.get("label"):
                edge_label(c,pts,O.tx(r['label']),FS)

    # ---- use cases ----------------------------------------------------------------------------
    for u in uc_list:
        b = nodes[u["id"]]
        w, h, lines = u["_fit"]
        c.ellipse(b.cx, b.cy, w / 2, h / 2, BLUE, BLACK, 1)
        ep = u.get("extension_points")
        if ep:
            ly = b.cy + 0.42 * (h / 2)
            half = (w / 2) * (1 - ((ly - b.cy) / (h / 2)) ** 2) ** 0.5
            c.line(b.cx - half, ly, b.cx + half, ly, BLACK, 1)
            mid = (b.y1 + ly) / 2
            y0 = mid - 7 * (len(lines) - 1)
            for i, ln in enumerate(lines):
                c.text(b.cx, y0 + 14 * i, ln, FS)
            c.text(b.cx, ly + 13, "extension points", FS, bold=True)
            for i, e in enumerate(ep):
                c.text(b.cx, ly + 28 + 14 * i, O.tx(e), FS)
        else:
            y0 = b.cy - 7 * (len(lines) - 1)
            for i, ln in enumerate(lines):
                c.text(b.cx, y0 + 14 * i, ln, FS)

    for a in spec.get("actors", []):
        cx, cy = a["at"]
        if a.get("kind") == "system":
            b = nodes[a["id"]]
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1)
            c.text(b.cx, b.cy - 8, O.stereotype("system", False), FS)
            c.text(b.cx, b.cy + 8, O.nm(a["name"]), FS)
        else:
            actor(c, cx, cy, O.nm(a["name"]))

