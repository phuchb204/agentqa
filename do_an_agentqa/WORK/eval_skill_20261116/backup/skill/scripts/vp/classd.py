"""Class diagram (VP style): blue boxes, bold centred name, '-attr : Type' rows.

kinds: class (default) | abstract (italic name) | interface (<<interface>>) | enum (<<enumeration>>)
Row prefixes in attrs/ops: '*' = italic (abstract member), '_' = underlined (static member).
"""
from .canvas import text_width
from .geom import Box
from .style import BLUE, BLACK, FS, finish_poly, end_labels, utext, log_edge
from .routing import route_all
from .labels import edge_label

HEAD_H, STEREO_H, ROW_H, PAD_B = 18, 13, 13.5, 14


def _stereo(cl, O):
    st = cl.get("stereotype")
    k = cl.get("kind", "class")
    if not st and k == "interface":
        st = "interface"
    if not st and k == "enum":
        st = "enumeration"
    return O.stereotype(st, False) if st else None


def _row(s, O):
    s = O.tx(s)
    ital = underline = False
    while s[:1] in ("*", "_"):
        if s[0] == "*":
            ital = True
        else:
            underline = True
        s = s[1:]
    return s, ital, underline


def measure(cl, O):
    name = O.nm(cl["name"])
    attrs = cl.get("attrs", cl.get("literals", []))
    ops = cl.get("ops", [])
    st = _stereo(cl, O)
    head_h = HEAD_H + (STEREO_H if st else 0)
    w = max(text_width(name, FS, True) + 24, 90)
    if st:
        w = max(w, text_width(st, FS) + 24)
    for r in attrs + ops:
        w = max(w, text_width(_row(r, O)[0], FS) + 10)
    attr_h = len(attrs) * ROW_H + 4
    ops_h = (len(ops) * ROW_H + 4) if ops else 0
    h = head_h + attr_h + ops_h + (0 if ops else PAD_B)
    if cl.get("size"):
        w, h = max(w,cl['size'][0]),max(h,cl['size'][1])
    return w, max(h, head_h + 22), attr_h, head_h


def render(spec, c, O):
    boxes = {}
    for cl in spec["classes"]:
        cx, cy = cl["at"]
        w, h, attr_h, head_h = measure(cl, O)
        boxes[cl["id"]] = Box(cx, cy, w, h)
        cl["_m"] = (attr_h, head_h)
    c.nodes = {k_: (b.x1, b.y1, b.x2, b.y2) for k_, b in boxes.items()}

    relations=spec.get("relations", [])
    routes=route_all(boxes,relations,order=spec.get('routing_order','short'))
    c._planned_edges=[(r['from'],r['to'],pts) for r,pts in zip(relations,routes)]
    for r,pts in zip(relations,routes):
        t = r.get("type", "assoc")
        log_edge(c, r["from"], r["to"], pts)
        kw = {}
        if t in ("generalize", "generalization", "inherit"):
            kw = dict(head="hollow")
        elif t == "realization":
            kw = dict(head="hollow", dash=(5, 3))
        elif t == "aggregation":                       # from = whole (diamond end)
            kw = dict(tail="diamond")
        elif t == "composition":
            kw = dict(tail="diamond_filled")
        elif t == "dependency":
            kw = dict(head="open", dash=(5, 3))
        elif t in ("assoc_class", "association_class"):
            kw = dict(dash=(5, 3))
        elif t == "navigable":
            kw = dict(head="open")
        finish_poly(c, pts, **kw)
        if r.get("label"):
            edge_label(c,pts,O.tx(r['label']),FS)
        end_labels(c, pts[0], pts[1], r.get("from_mult"), r.get("from_role"))
        end_labels(c, pts[-1], pts[-2], r.get("to_mult"), r.get("to_role"))

    for cl in spec["classes"]:
        b = boxes[cl["id"]]
        attr_h, head_h = cl["_m"]
        k = cl.get("kind", "class")
        c.rect(b.x1, b.y1, b.w, b.h, BLUE, BLACK, 1)
        st = _stereo(cl, O)
        ny = b.y1 + head_h / 2 + (STEREO_H / 2 if st else 0) - (0 if not st else 1)
        if st:
            c.text(b.cx, b.y1 + 9, st, FS)
        c.text(b.cx, ny, O.nm(cl["name"]), FS, bold=True, italic=(k == "abstract" or bool(cl.get("abstract"))))
        c.line(b.x1, b.y1 + head_h, b.x2, b.y1 + head_h, BLACK, 1)
        y = b.y1 + head_h + 2 + ROW_H / 2
        for a in cl.get("attrs", cl.get("literals", [])):
            s, it, ul = _row(a, O)
            utext(c, b.x1 + 3, y, s, FS, italic=it, underline=ul)
            y += ROW_H
        if cl.get("ops"):
            ly = b.y1 + head_h + attr_h
            c.line(b.x1, ly, b.x2, ly, BLACK, 1)
            y = ly + 2 + ROW_H / 2
            for o in cl["ops"]:
                s, it, ul = _row(o, O)
                utext(c, b.x1 + 3, y, s, FS, italic=it, underline=ul)
                y += ROW_H
