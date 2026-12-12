"""UML note (folded-corner rectangle) + dashed anchor line. Works in every diagram type via spec['notes']."""
from .canvas import wrap_text, text_width
from .geom import Box
from .style import BLACK, FS, NOTE_FILL


def render_notes(spec, c, O):
    nodes = getattr(c, "nodes", {})
    kinds = getattr(c, "node_kind", {})
    for n in spec.get("notes", []):
        lines = wrap_text(O.tx(n["text"]), n.get("wrap", 150), FS)
        w = n.get("size", [0, 0])[0] or max(text_width(l, FS) for l in lines) + 20
        h = n.get("size", [0, 0])[1] or 14 * len(lines) + 16
        cx, cy = n["at"]
        x, y = cx - w / 2, cy - h / 2
        f = 12
        # anchor first (drawn under the note)
        tgt = n.get("attach")
        if tgt:
            if tgt not in nodes:
                import sys
                print("WARNING: note %s attaches to unknown node '%s'" % (n.get("id", "?"), tgt), file=sys.stderr)
            else:
                x1, y1, x2, y2 = nodes[tgt]
                tb = Box((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1, "ellipse" if kinds.get(tgt) == "ellipse" else "rect")
                nb = Box(cx, cy, w, h, "rect")
                p = nb.edge_toward(tb.cx, tb.cy)
                q = tb.edge_toward(nb.cx, nb.cy)
                c.line(p[0], p[1], q[0], q[1], BLACK, 1, (5, 3))
        c.polygon([(x, y), (x + w - f, y), (x + w, y + f), (x + w, y + h), (x, y + h)], NOTE_FILL, BLACK, 1)
        c.polyline([(x + w - f, y), (x + w - f, y + f), (x + w, y + f)], BLACK, 1)
        for i, ln in enumerate(lines):
            c.text(x + 7, y + 12 + 14 * i, ln, FS, anchor="start")
        if not hasattr(c, "note_boxes"):
            c.note_boxes = {}
        c.note_boxes[n.get("id", "note%d" % len(c.note_boxes))] = (x, y, x + w, y + h)
