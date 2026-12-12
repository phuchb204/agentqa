"""State machine diagram (VP style).

Node kinds: state (default) | initial | final | choice | junction | history | deep_history | fork | join
            | entry_point | exit_point  (sit on the border of the composite state given by "of": id, "side", "t")
A state with "submachine": "Name" is a submachine state (shows  name : Name  and the small linked-boxes icon).
A state may have: entry / do / exit (strings), internal (list of lines), children (composite),
regions (list of child lists = concurrent regions, separated by dashed lines).
Transitions: {from,to,event,guard,action,label}; label shown as  event [guard] / action.
"""
from .routing import route_all
from .labels import edge_label
from .canvas import text_width, wrap_text
from .geom import Box
from .style import BLUE, BLACK, WHITE, FS, FS_SMALL, finish_poly, log_edge

PSEUDO = ("initial", "final", "choice", "junction", "history", "deep_history", "fork", "join", "entry_point", "exit_point")


def internal_lines(n, O):
    out = []
    for key in ("entry", "do", "exit"):
        if n.get(key):
            out.append("%s / %s" % (key, O.tx(n[key])))
    out += [O.tx(x) for x in n.get("internal", [])]
    return out


def leaf_size(n, O):
    if n.get("size"):
        return tuple(n["size"])
    k = n.get("kind", "state")
    if k in ("initial", "final"):
        return (18, 18)
    if k in ("choice",):
        return (26, 26)
    if k == "junction":
        return (12, 12)
    if k in ("history", "deep_history"):
        return (22, 22)
    if k in ("fork", "join"):
        return (90, 6)
    lines = internal_lines(n, O)
    if n.get("submachine"):
        w0 = text_width(O.tx(n["name"]) + " : " + O.tx(n["submachine"]), FS) + 30
        return (max(130, w0), 44)
    w = max(110, text_width(O.tx(n["name"]), FS) + 30, *(text_width(l, FS) + 20 for l in lines)) if lines else \
        max(110, text_width(O.tx(n["name"]), FS) + 30)
    h = 40 if not lines else 26 + 6 + 14 * len(lines) + 8
    return (w, h)


def label_of(t, O):
    if t.get("label"):
        return O.tx(t["label"])
    s = O.tx(t.get("event", ""))
    if t.get("guard"):
        g = O.tx(t["guard"])
        s += (" " if s else "") + (g if g.startswith("[") else "[" + g + "]")
    if t.get("action"):
        s += (" " if s else "") + "/ " + O.tx(t["action"])
    return s


def _groups(n):
    if n.get("regions"):
        return n["regions"]
    return [n["children"]] if n.get("children") else []


def render(spec, c, O):
    boxes, nodes = {}, {}
    flat = []

    def collect(lst):
        for n in lst:
            flat.append(n)
            nodes[n["id"]] = n
            for g in _groups(n):
                collect(g)

    collect(spec["states"])
    for n in flat:
        if _groups(n) or n.get("of"):
            continue
        cx, cy = n.get("at", (0, 0))
        w, h = leaf_size(n, O)
        boxes[n["id"]] = Box(cx, cy, w, h)

    def fit(n):
        for g in _groups(n):
            for ch in g:
                if _groups(ch):
                    fit(ch)
        if _groups(n):
            if n.get("size") and "at" in n:
                boxes[n["id"]] = Box(n["at"][0], n["at"][1], n["size"][0], n["size"][1])
            else:
                kids = [boxes[k["id"]] for g in _groups(n) for k in g]
                pad = n.get("padding", 22)
                x1 = min(k.x1 for k in kids) - pad
                x2 = max(k.x2 for k in kids) + pad
                y1 = min(k.y1 for k in kids) - pad - 20
                y2 = max(k.y2 for k in kids) + pad
                boxes[n["id"]] = Box((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)

    for n in spec["states"]:
        fit(n)
    for n in flat:                                           # entry / exit points on a composite's border
        if n.get("of"):
            host = boxes[n["of"]]
            px, py = host.side_point(n.get("side", "left" if n.get("kind") == "entry_point" else "right"), n.get("t", 0.5))
            boxes[n["id"]] = Box(px, py, 12, 12)
    c.nodes = {i: (b.x1, b.y1, b.x2, b.y2) for i, b in boxes.items() if not _groups(nodes[i]) and not nodes[i].get("of")}
    for nid,b in boxes.items(): b.container=bool(_groups(nodes[nid]))

    def draw(n):
        b = boxes[n["id"]]
        k = n.get("kind", "state")
        if _groups(n):
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1, rx=12)
            c.text(b.cx, b.y1 + 13, O.tx(n["name"]), FS)
            c.line(b.x1, b.y1 + 25, b.x2, b.y1 + 25, BLACK, 1)
            gs = _groups(n)
            if n.get("regions") and len(gs) > 1:
                for a in range(len(gs) - 1):
                    top = max(boxes[q["id"]].y2 for q in gs[a])
                    nxt = min(boxes[q["id"]].y1 for q in gs[a + 1])
                    sy = (top + nxt) / 2
                    c.line(b.x1, sy, b.x2, sy, BLACK, 1, (6, 4))
            for g in gs:
                for ch in g:
                    draw(ch)
        elif k in ("entry_point", "exit_point"):
            c.ellipse(b.cx, b.cy, 6, 6, WHITE, BLACK, 1)
            if k == "exit_point":
                c.line(b.cx - 4.2, b.cy - 4.2, b.cx + 4.2, b.cy + 4.2, BLACK, 1)
                c.line(b.cx - 4.2, b.cy + 4.2, b.cx + 4.2, b.cy - 4.2, BLACK, 1)
            if n.get("name"):
                if n.get("side", "left" if k == "entry_point" else "right") in ("top", "bottom"):
                    c.text(b.cx + 10, b.cy - 9, O.tx(n["name"]), FS_SMALL, anchor="start")
                else:
                    c.text(b.cx, b.cy - 12, O.tx(n["name"]), FS_SMALL)
        elif k == "initial":
            c.ellipse(b.cx, b.cy, 9, 9, BLACK, BLACK, 1)
        elif k == "final":
            c.ellipse(b.cx, b.cy, 9, 9, WHITE, BLACK, 1)
            c.ellipse(b.cx, b.cy, 5.5, 5.5, BLACK, BLACK, 1)
        elif k == "choice":
            c.polygon([(b.cx, b.y1), (b.x2, b.cy), (b.cx, b.y2), (b.x1, b.cy)], BLUE, BLACK, 1)
        elif k == "junction":
            c.ellipse(b.cx, b.cy, 5, 5, BLACK, BLACK, 1)
        elif k in ("history", "deep_history"):
            c.ellipse(b.cx, b.cy, 11, 11, BLUE, BLACK, 1)
            c.text(b.cx, b.cy, "H*" if k == "deep_history" else "H", FS, bold=True)
        elif k in ("fork", "join"):
            c.rect(b.x1, b.y1, b.w, b.h, BLACK, BLACK, 1)
        else:
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1, rx=12)
            if n.get("submachine"):                              # linked-boxes icon, bottom right
                c.rect(b.x2 - 30, b.y2 - 16, 9, 6, WHITE, BLACK, 1)
                c.rect(b.x2 - 15, b.y2 - 16, 9, 6, WHITE, BLACK, 1)
                c.line(b.x2 - 21, b.y2 - 13, b.x2 - 15, b.y2 - 13, BLACK, 1)
            lines = internal_lines(n, O)
            if lines:
                c.text(b.cx, b.y1 + 13, O.tx(n["name"]), FS)
                c.line(b.x1, b.y1 + 26, b.x2, b.y1 + 26, BLACK, 1)
                for i, ln in enumerate(lines):
                    c.text(b.x1 + 8, b.y1 + 26 + 13 + 14 * i, ln, FS, anchor="start")
            else:
                label = O.tx(n["name"]) + ((" : " + O.tx(n["submachine"])) if n.get("submachine") else "")
                nl = wrap_text(label, b.w - 16, FS)
                y0 = b.cy - 7 * (len(nl) - 1)
                for i, ln in enumerate(nl):
                    c.text(b.cx, y0 + 14 * i, ln, FS)

    for n in spec["states"]:
        draw(n)

    transitions=spec.get("transitions",[])
    opposite={'left':'right','right':'left','top':'bottom','bottom':'top'}
    for t in transitions:
        na,nb=nodes[t['from']],nodes[t['to']]
        if na.get('of') and not t.get('from_side'):
            side=na.get('side','left' if na.get('kind')=='entry_point' else 'right')
            t['from_side']=opposite[side] if na.get('kind')=='entry_point' else side
        if nb.get('of') and not t.get('to_side'):
            side=nb.get('side','left' if nb.get('kind')=='entry_point' else 'right')
            t['to_side']=side if nb.get('kind')=='entry_point' else opposite[side]
    routes=route_all(boxes,transitions)
    c._planned_edges=[(t['from'],t['to'],pts) for t,pts in zip(transitions,routes)]
    for t,pts in zip(transitions,routes):
        log_edge(c,t['from'],t['to'],pts)
        finish_poly(c,pts,head='open')
        label=label_of(t,O)
        if label:edge_label(c,pts,label,FS_SMALL)
