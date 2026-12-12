"""Package diagram (VP style): folder tab top-left, name centred at top of the body."""
from .routing import route_all
from .canvas import text_width
from .geom import Box, straight, ortho
from .style import BLUE, BLACK, FS_SMALL, finish_poly, log_edge

TAB_H = 18


def _draw(c, p, boxes, O, depth=0):
    cx, cy = p["at"]
    w, h = p.get("size", (140, 90))
    tab_w = p.get("tab_w", 62 if depth == 0 and p.get("children") else 36)
    x, y = cx - w / 2, cy - h / 2
    th = TAB_H if depth == 0 and p.get("children") else 14
    c.rect(x, y - th, tab_w, th, BLUE, BLACK, 1)
    c.rect(x, y, w, h, BLUE, BLACK, 1)
    c.text(cx, y + 10, O.tx(p["name"]), FS_SMALL)
    boxes[p["id"]] = Box(cx, cy, w, h)
    boxes[p["id"]].container=bool(p.get("children"))
    for ch in p.get("children", []):
        _draw(c, ch, boxes, O, depth + 1)


def render(spec, c, O):
    boxes = {}
    for p in spec["packages"]:
        _draw(c, p, boxes, O)
    leaf = {}
    def walk(lst):
        for q in lst:
            if q.get("children"):
                walk(q["children"])
            else:
                b = boxes[q["id"]]
                leaf[q["id"]] = (b.x1, b.y1, b.x2, b.y2)
    walk(spec["packages"])
    c.nodes = leaf
    relations=spec.get("relations",[])
    for r,pts in zip(relations,route_all(boxes,relations)):
        A, B = boxes[r["from"]], boxes[r["to"]]
        t = r.get("type", "assoc")
        kw = {"dependency": dict(head="open", dash=(5, 3))}.get(t, {})
        log_edge(c, r["from"], r["to"], pts)
        finish_poly(c, pts, **kw)
