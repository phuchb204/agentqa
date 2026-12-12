"""Activity diagram (VP style).

node kinds: action (default) | initial | final | flow_final | decision | merge | fork | join |
            object | send_signal | receive_signal | container (children)
Swimlanes: spec['lanes'] = [{id,name,(x,w)}] and node['lane'] = lane id (vertical lanes).
"""
from .routing import route_all
from .labels import edge_label
from .canvas import text_width, wrap_text
from .geom import Box
from .style import BLUE, BLACK, WHITE, FS, FS_SMALL, finish_poly, log_edge

LANE_HEAD = 24


def node_size(n, O):
    if n.get("size"):
        w,h=n['size']
        lines=wrap_text(O.tx(n.get('name','')),max(30,w-20),FS)
        return w,max(h,14*len(lines)+18)
    k = n.get("kind", "action")
    if k in ("object",):
        nm = O.tx(n["name"])
        w = max(100, text_width(nm, FS) + 28)
        return w, (50 if n.get("state") else 36)
    lines = wrap_text(O.tx(n["name"]), 150, FS)
    w = max(100, max(text_width(l, FS) for l in lines) + 28)
    h = max(40, 16 * len(lines) + 26)
    if k in ("send_signal", "receive_signal"):
        w += 14
        h = max(40, h - 6)
    return w, h


def render(spec, c, O):
    boxes, nodes = {}, {}
    flat = []

    def collect(lst):
        for n in lst:
            flat.append(n)
            nodes[n["id"]] = n
            if n.get("children"):
                collect(n["children"])

    collect(spec["nodes"])
    for n in flat:
        t = n.get("kind", "action")
        cx, cy = n["at"] if "at" in n else (0, 0)
        if t == "initial" and n.get("name"):
            boxes[n["id"]] = Box(cx, cy + 11, 18, 40)
        elif t in ("initial", "final", "flow_final"):
            boxes[n["id"]] = Box(cx, cy, 18, 18)
        elif t in ("decision", "merge"):
            boxes[n["id"]] = Box(cx, cy, 30, 30)
        elif t in ("fork", "join"):
            w, h = n.get("size", (90, 6))
            boxes[n["id"]] = Box(cx, cy, w, h)
        elif t == "container":
            pass
        else:
            w, h = node_size(n, O)
            boxes[n["id"]] = Box(cx, cy, w, h)

    def fit(n):
        for ch in n.get("children", []):
            if ch.get("kind") == "container":
                fit(ch)
        if n.get("kind") == "container":
            if n.get("size") and "at" in n:
                boxes[n["id"]] = Box(n["at"][0], n["at"][1], n["size"][0], n["size"][1])
            else:
                kids = [boxes[k["id"]] for k in n["children"]]
                pad = n.get("padding", 22)
                x1 = min(k.x1 for k in kids) - pad
                x2 = max(k.x2 for k in kids) + pad
                y1 = min(k.y1 for k in kids) - pad - 14
                y2 = max(k.y2 for k in kids) + pad
                boxes[n["id"]] = Box((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)

    for n in spec["nodes"]:
        fit(n)
    for nid,b in boxes.items(): b.container=nodes[nid].get('kind')=='container'
    c.nodes = {i: (b.x1, b.y1, b.x2, b.y2) for i, b in boxes.items() if nodes[i].get("kind") != "container"}

    # ---- swimlanes (behind everything) ----------------------------------------------------------------
    lanes = spec.get("lanes", [])
    if lanes and spec.get("lane_dir") == "horizontal":
        allb = [b for i, b in boxes.items() if nodes[i].get("kind") != "container"]
        left = min(b.x1 for b in allb) - LANE_HEAD - 30
        right = max(b.x2 for b in allb) + 30
        prev_y2 = None
        for ln in lanes:
            members = [boxes[i] for i, n in nodes.items() if n.get("lane") == ln["id"] and i in boxes]
            if "y" in ln and "h" in ln:
                y1, h = ln["y"], ln["h"]
            else:
                y1 = min(b.y1 for b in members) - 26
                y2 = max(b.y2 for b in members) + 26
                h = max(90, y2 - y1)
                y1 = (y1 + y2) / 2 - h / 2
            if prev_y2 is not None and y1 < prev_y2:
                y1 = prev_y2
            c.rect(left, y1, LANE_HEAD, h, BLUE, BLACK, 1)
            c.rect(left + LANE_HEAD, y1, right - left - LANE_HEAD, h, "none", BLACK, 1)
            c.rtext(left + LANE_HEAD / 2, y1 + h / 2, O.tx(ln["name"]), FS, bold=True)
            prev_y2 = y1 + h
    elif lanes:
        allb = [b for i, b in boxes.items() if nodes[i].get("kind") != "container"]
        top = min(b.y1 for b in allb) - LANE_HEAD - 30
        bot = max(b.y2 for b in allb) + 30
        prev_x2 = None
        for ln in lanes:
            members = [boxes[i] for i, n in nodes.items() if n.get("lane") == ln["id"] and i in boxes]
            if "x" in ln and "w" in ln:
                x1, w = ln["x"], ln["w"]
            else:
                x1 = min(b.x1 for b in members) - 30
                x2 = max(b.x2 for b in members) + 30
                w = max(160, x2 - x1)
                x1 = (x1 + x2) / 2 - w / 2
            if prev_x2 is not None and x1 < prev_x2:
                x1 = prev_x2
            c.rect(x1, top, w, LANE_HEAD, BLUE, BLACK, 1)
            c.rect(x1, top + LANE_HEAD, w, bot - top - LANE_HEAD, "none", BLACK, 1)
            c.text(x1 + w / 2, top + LANE_HEAD / 2, O.tx(ln["name"]), FS, bold=True)
            prev_x2 = x1 + w

    def draw(n):
        b = boxes[n["id"]]
        t = n.get("kind", "action")
        if t == "container":
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1, rx=14)
            c.text(b.x1 + 8, b.y1 + 14, O.tx(n["name"]), FS, bold=True, anchor="start")
            for ch in n.get("children", []):
                draw(ch)
        elif t == "initial":
            cy0 = b.cy - 11 if n.get("name") else b.cy
            c.ellipse(b.cx, cy0, 9, 9, BLACK, BLACK, 1)
            if n.get("name"):
                c.text(b.cx, cy0 + 22, O.tx(n["name"]), FS)
        elif t == "final":
            c.ellipse(b.cx, b.cy, 9, 9, WHITE, BLACK, 1)
            c.ellipse(b.cx, b.cy, 5.5, 5.5, BLACK, BLACK, 1)
            if n.get("name"):
                c.text(b.cx, b.cy + 22, O.tx(n["name"]), FS)
        elif t == "flow_final":
            c.ellipse(b.cx, b.cy, 9, 9, WHITE, BLACK, 1)
            c.line(b.cx - 6.4, b.cy - 6.4, b.cx + 6.4, b.cy + 6.4, BLACK, 1)
            c.line(b.cx - 6.4, b.cy + 6.4, b.cx + 6.4, b.cy - 6.4, BLACK, 1)
        elif t in ("decision", "merge"):
            c.polygon([(b.cx, b.y1), (b.x2, b.cy), (b.cx, b.y2), (b.x1, b.cy)], BLUE, BLACK, 1)
            if n.get("name"):
                c.text(b.cx + 20, b.y1 - 4, O.tx(n["name"]), FS_SMALL, anchor="start")
        elif t in ("fork", "join"):
            c.rect(b.x1, b.y1, b.w, b.h, BLACK, BLACK, 1)
        elif t == "ref":                              # interaction overview: interaction use
            c.rect(b.x1, b.y1, b.w, b.h, WHITE, BLACK, 1)
            c.polygon([(b.x1, b.y1), (b.x1 + 34, b.y1), (b.x1 + 34, b.y1 + 9), (b.x1 + 26, b.y1 + 18), (b.x1, b.y1 + 18)], WHITE, BLACK, 1)
            c.text(b.x1 + 15, b.y1 + 9, "ref", FS, bold=True)
            c.text(b.cx, b.cy + 6, O.tx(n["name"]), FS)
        elif t == "object":
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1)
            if n.get("state"):
                c.text(b.cx, b.cy - 7, O.tx(n["name"]), FS)
                c.text(b.cx, b.cy + 9, "[%s]" % O.tx(n["state"]), FS_SMALL)
            else:
                c.text(b.cx, b.cy, O.tx(n["name"]), FS)
        elif t in ("send_signal", "receive_signal"):
            d = 14
            if t == "send_signal":
                pts = [(b.x1, b.y1), (b.x2 - d, b.y1), (b.x2, b.cy), (b.x2 - d, b.y2), (b.x1, b.y2)]
            else:
                pts = [(b.x1, b.y1), (b.x2, b.y1), (b.x2, b.y2), (b.x1, b.y2), (b.x1 + d, b.cy)]
            c.polygon(pts, BLUE, BLACK, 1)
            lines = wrap_text(O.tx(n["name"]), b.w - 36, FS)
            y0 = b.cy - 7 * (len(lines) - 1)
            for i, ln in enumerate(lines):
                c.text(b.cx, y0 + 14 * i, ln, FS)
        else:
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1, rx=13)
            lines = wrap_text(O.tx(n["name"]), b.w - 20, FS)
            top = b.y1 + (min(18, b.h / 2) if b.h > 38 else b.h / 2) - (0 if b.h > 38 else 7 * (len(lines) - 1))
            for i, ln in enumerate(lines):
                c.text(b.cx, top + 14 * i, ln, FS)

    for n in spec["nodes"]:
        draw(n)

    edges=spec.get('edges',[])
    routes=route_all(boxes,edges)
    c._planned_edges=[(e['from'],e['to'],pts) for e,pts in zip(edges,routes)]
    for e,pts in zip(edges,routes):
        log_edge(c,e['from'],e['to'],pts)
        finish_poly(c,pts,head='open')
        if e.get('guard'):
            guard=e['guard']
            guard=guard if guard.startswith('[') else '['+guard+']'
            edge_label(c,pts,O.tx(guard),FS_SMALL)
