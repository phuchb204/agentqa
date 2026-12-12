"""ERD (VP database style): orange rounded tables, key/column icons, red U badge, dashed crow's-foot links."""
import math
from .canvas import text_width
from .geom import Box
from .style import ORANGE, SEP, BLACK, WHITE, RED, log_edge
from .routing import route_all

FS_E = 11
HEAD_H, ROW_H, PAD_B, ICON_W, STEREO_H = 17, 17, 14, 26, 12


def measure(t, O):
    cols = t["columns"]
    name_w = max(text_width(O.fold(c["name"]), FS_E, bool(c.get("pk"))) for c in cols)
    type_w = max(text_width(c.get("type", ""), FS_E, bool(c.get("pk"))) for c in cols)
    w = ICON_W + name_w + 18 + type_w + 30
    w = max(w, text_width(O.nm(t["name"]), FS_E) + 24)
    pk = [c for c in cols if c.get("pk")]
    rest = [c for c in cols if not c.get("pk")]
    head = HEAD_H + (STEREO_H if t.get("kind") == "view" else 0)
    h = head + 2 + (len(pk) + len(rest)) * ROW_H + PAD_B
    return w, h, name_w, pk, rest


def _icon_key(c, x, y):
    c.ellipse(x + 5, y - 3, 3.3, 3.3, "#F2C500", "#8A6D00", 1)
    c.line(x + 5, y, x + 5, y + 8, "#8A6D00", 2)
    c.line(x + 5, y + 8, x + 8, y + 8, "#8A6D00", 1.5)
    c.line(x + 5, y + 4, x + 7.5, y + 4, "#8A6D00", 1.5)


def _icon_col(c, x, y):
    c.rect(x + 1, y - 6, 10, 12, "#FFFFFF", "#2B6CB0", 1)
    c.rect(x + 1, y - 6, 10, 3.5, "#3B8BD4", "#2B6CB0", 1)
    c.line(x + 4, y, x + 8, y, "#2B6CB0", 1)
    c.line(x + 4, y + 3, x + 8, y + 3, "#2B6CB0", 1)


def _icon_fk(c, x, y):
    c.rect(x + 4, y - 3, 8, 10, "#FFFFFF", "#2B6CB0", 1)
    c.rect(x + 4, y - 3, 8, 3, "#3B8BD4", "#2B6CB0", 1)
    c.polyline([(x + 9, y - 4), (x + 3, y - 4), (x + 1, y - 1)], "#2E8B2E", 2)
    c.polygon([(x - 1, y - 2.5), (x + 4, y - 2.5), (x + 1, y + 2)], "#2E8B2E", "#2E8B2E", 1)


def _marker(c, p, q, card):
    """Cardinality marker at point p (on a table edge); q = next point along the line."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L           # points away from the table
    nx, ny = -uy, ux

    def at(d, s=0):
        return (p[0] + ux * d + nx * s, p[1] + uy * d + ny * s)

    def bar(d):
        a, b = at(d, -5), at(d, 5)
        c.line(a[0], a[1], b[0], b[1], BLACK, 1)

    def foot():
        tip = at(10)
        for s in (-6, 0, 6):
            e = at(0, s)
            c.line(tip[0], tip[1], e[0], e[1], BLACK, 1)

    def circle(d):
        m = at(d)
        c.ellipse(m[0], m[1], 3.6, 3.6, WHITE, BLACK, 1)

    if card in (None, "none"):
        return
    if card == "one":
        bar(8)
    elif card == "one_only":
        bar(7); bar(11)
    elif card == "zero_one":
        bar(8); circle(14)
    elif card == "one_many":
        foot(); bar(14)
    elif card == "zero_many":
        foot(); circle(14.5)


def expand(spec, O):
    """Expand many_to_many relations into a junction table with two identifying relations."""
    rels, extra_tables = [], []
    tb = {t["id"]: t for t in spec["tables"]}
    for r in spec.get("relations", []):
        if r.get("type") != "many_to_many":
            rels.append(r)
            continue
        via = r.get("via", {})
        jid = via.get("id") or ("j_%s_%s" % (r["from"], r["to"]))
        cols = []
        for side in (r["from"], r["to"]):
            T = tb[side]
            pk = next((c_ for c_ in T["columns"] if c_.get("pk")), T["columns"][0])
            cols.append({"name": O.nm(T["name"]) + pk["name"], "type": pk.get("type", "integer(10)"), "pk": True, "fk": True})
        cols += via.get("columns", [])
        jt = {"id": jid, "name": via.get("name") or (tb[r["from"]]["name"] + "_" + tb[r["to"]]["name"]), "columns": cols}
        if via.get("at"):
            jt["at"] = via["at"]
        extra_tables.append(jt)
        for side in (r["from"], r["to"]):
            rels.append({"from": side, "to": jid, "from_card": "one", "to_card": "zero_many", "identifying": True})
    spec["tables"] = spec["tables"] + extra_tables
    spec["relations"] = rels


def render(spec, c, O):
    if any(r.get("type") == "many_to_many" for r in spec.get("relations", [])):
        expand(spec, O)
    boxes = {}
    for t in spec["tables"]:
        cx, cy = t["at"]
        w, h, name_w, pk, rest = measure(t, O)
        boxes[t["id"]] = Box(cx, cy, w, h)
        t["_m"] = (w, h, name_w, pk, rest)

    c.nodes = {k_: (b.x1, b.y1, b.x2, b.y2) for k_, b in boxes.items()}
    relations=spec.get("relations", [])
    routes=route_all(boxes,relations,order=spec.get('routing_order','short'))
    for r,pts in zip(relations,routes):
        log_edge(c, r["from"], r["to"], pts)
        c.polyline(pts, BLACK, 1, None if r.get("identifying") else (4, 3))
        _marker(c, pts[0], pts[1], r.get("from_card", "one"))
        _marker(c, pts[-1], pts[-2], r.get("to_card", "zero_many"))

    for t in spec["tables"]:
        b = boxes[t["id"]]
        w, h, name_w, pk, rest = t["_m"]
        c.rect(b.x1, b.y1, w, h, ORANGE, BLACK, 1, rx=9)
        head = HEAD_H + (STEREO_H if t.get("kind") == "view" else 0)
        if t.get("kind") == "view":
            c.text(b.cx, b.y1 + 7, O.stereotype("view", False), FS_E)
            c.text(b.cx, b.y1 + 7 + 12, O.nm(t["name"]), FS_E, bold=True)
        else:
            c.text(b.cx, b.y1 + HEAD_H / 2 + 0.5, O.nm(t["name"]), FS_E)
        y = b.y1 + head
        c.line(b.x1, y, b.x2, y, BLACK, 1.2)
        name_x = b.x1 + ICON_W
        type_x = name_x + name_w + 18
        rows = [(r_, True) for r_ in pk] + [(r_, False) for r_ in rest]
        for i, (col, is_pk) in enumerate(rows):
            ry = y + 2 + i * ROW_H + ROW_H / 2
            if i > 0:
                c.line(b.x1 + 1, ry - ROW_H / 2, b.x2 - 1, ry - ROW_H / 2, SEP, 1)
            italic = bool(col.get("fk"))
            if is_pk and t.get("kind") != "view":
                _icon_key(c, b.x1 + 6, ry)
            elif italic:
                _icon_fk(c, b.x1 + 6, ry)
            else:
                _icon_col(c, b.x1 + 6, ry)
            c.text(name_x, ry, O.fold(col["name"]), FS_E, bold=is_pk, italic=italic, anchor="start")
            c.text(type_x, ry, col.get("type", ""), FS_E, bold=is_pk, italic=italic, anchor="start")
            if col.get("unique") or (is_pk and t.get("kind") != "view"):
                c.text(b.x2 - 14, ry, "U", 13, bold=True, color=RED)
