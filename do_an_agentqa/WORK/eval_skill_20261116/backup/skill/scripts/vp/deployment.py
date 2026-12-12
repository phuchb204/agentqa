"""Deployment diagram (VP style): 3-D node boxes (blue), components, artifacts, communication paths.

nodes: [{id,name,kind:"node|device|execution_environment",stereotype?,at,size?,children:[nodes|components|artifacts]}]
 child kinds: component | artifact | node (nested)
links: [{from,to,label,type:"assoc|dependency"}]
"""
from .routing import route_all
from .labels import edge_label
from .canvas import text_width, wrap_text
from .geom import Box, ortho, straight, longest_segment, midpoint
from .style import BLUE, BLACK, WHITE, FS, finish_poly, log_edge

D = 12   # 3-D depth


def _stereo(n, O):
    k = n.get("kind", "node")
    st = n.get("stereotype")
    if st is None and k in ("device", "execution_environment"):
        st = k.replace("_", " ")
    if st is None and k == "artifact":
        st = "artifact"
    if st is None and k == "component":
        st = "component"
    return O.stereotype(st, False) if st else None


def leaf_size(n, O):
    if n.get("size"):
        return tuple(n["size"])
    k = n.get("kind", "node")
    nm = O.nm(n["name"])
    st = _stereo(n, O)
    tw = max(text_width(nm, FS, True), text_width(st, FS) if st else 0)
    if k == "component":
        return (max(120, tw + 50), 50)
    if k == "artifact":
        return (max(100, tw + 30), 52)
    return (max(130, tw + 36), 96)


def render(spec, c, O):
    boxes, nodes, flat = {}, {}, []

    def collect(lst):
        for n in lst:
            flat.append(n)
            nodes[n["id"]] = n
            collect(n.get("children", []))

    collect(spec["nodes"])
    for n in flat:
        if n.get("children"):
            continue
        cx, cy = n.get("at", (0, 0))
        w, h = leaf_size(n, O)
        boxes[n["id"]] = Box(cx, cy, w, h)

    def fit(n):
        for ch in n.get("children", []):
            if ch.get("children"):
                fit(ch)
        if n.get("children"):
            if n.get("size") and "at" in n:
                boxes[n["id"]] = Box(n["at"][0], n["at"][1], n["size"][0], n["size"][1])
            else:
                kids = [boxes[k["id"]] for k in n["children"]]
                pad = n.get("padding", 24)
                x1 = min(k.x1 for k in kids) - pad
                x2 = max(k.x2 for k in kids) + pad + D
                y1 = min(k.y1 for k in kids) - pad - 36 - D
                y2 = max(k.y2 for k in kids) + pad
                boxes[n["id"]] = Box((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)

    for n in spec["nodes"]:
        fit(n)
    c.nodes = {i: (b.x1, b.y1, b.x2, b.y2) for i, b in boxes.items() if not nodes[i].get("children")}

    def draw(n):
        b = boxes[n["id"]]
        k = n.get("kind", "node")
        st = _stereo(n, O)
        nm = O.nm(n["name"])
        if k == "component":
            c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1)
            c.rect(b.x1 - 7, b.y1 + 10, 14, 7, BLUE, BLACK, 1)
            c.rect(b.x1 - 7, b.y1 + 25, 14, 7, BLUE, BLACK, 1)
            c.text(b.cx + 4, b.cy, nm, FS)
        elif k == "artifact":
            f = 11
            c.polygon([(b.x1, b.y1), (b.x2 - f, b.y1), (b.x2, b.y1 + f), (b.x2, b.y2), (b.x1, b.y2)], BLUE, BLACK, 1)
            c.polyline([(b.x2 - f, b.y1), (b.x2 - f, b.y1 + f), (b.x2, b.y1 + f)], BLACK, 1)
            c.text(b.cx, b.cy - 8, st or "", FS)
            c.text(b.cx, b.cy + 8, nm, FS)
        else:
            fw = b.w - D
            c.rect(b.x1, b.y1 + D, fw, b.h - D, BLUE, BLACK, 1)
            c.polygon([(b.x1, b.y1 + D), (b.x1 + D, b.y1), (b.x2, b.y1), (b.x2 - D, b.y1 + D)], BLUE, BLACK, 1)
            c.polygon([(b.x2 - D, b.y1 + D), (b.x2, b.y1), (b.x2, b.y2 - D), (b.x2 - D, b.y2)], BLUE, BLACK, 1)
            fx = b.x1 + fw / 2
            if n.get("children"):
                if st:
                    c.text(fx, b.y1 + D + 11, st, FS)
                c.text(fx, b.y1 + D + (24 if st else 12), nm, FS, bold=True)
            else:
                if st:
                    c.text(fx, b.cy - 6, st, FS)
                c.text(fx, b.cy + (8 if st else 4) + D / 2, nm, FS, bold=True)
        for ch in n.get("children", []):
            draw(ch)

    for n in spec["nodes"]:
        draw(n)

    for nid,b in boxes.items(): b.container=bool(nodes[nid].get('children'))
    links=spec.get('links',[])
    routes=route_all(boxes,links)
    c._planned_edges=[(l['from'],l['to'],pts) for l,pts in zip(links,routes)]
    for l,pts in zip(links,routes):
        log_edge(c,l['from'],l['to'],pts)
        if l.get('type')=='dependency': finish_poly(c,pts,head='open',dash=(5,3))
        else: finish_poly(c,pts)
        if l.get('label'): edge_label(c,pts,O.tx(l['label']),FS)
