"""Sequence diagram (VP style): robustness icons on top, dashed lifelines, blue activation bars.

message kinds: call (default, solid + filled head) | return (dashed + open head) | async (solid + open head)
               | self (auto when from==to) | create (dashed, header of target drops to this row)
               | destroy (call + X on the target lifeline) | ref (frame 'ref' over participants)
fragments (indices = 1-based position in the messages list):
  {"op":"alt|opt|loop|par|break|critical|neg","from":3,"to":7,
   "operands":[{"guard":"[found]","start":3},{"guard":"[else]","start":6}]}
"""
from collections import defaultdict
from .canvas import text_width, wrap_text
from .style import BLUE, BLACK, WHITE, FS, actor, robustness, finish_poly, log_edge

BAR_W = 12
ICON_LEFT = {"boundary": 17, "entity": 19, "control": 17}


def _icon(c, k, x, cy, nm):
    """Draw a participant header whose icon centre line is cy. Returns bottom y of header (incl. label)."""
    lines=nm.split('\n')
    if k == "actor":
        actor(c, x, cy + 9)
        for i,line in enumerate(lines): c.text(x,cy+49+13*i,line,FS)
        return cy+58+13*(len(lines)-1)
    if k in ("boundary", "entity", "control"):
        robustness(c, k, x + (14 if k == "boundary" else 0), cy, None)
        for i,line in enumerate(lines): c.text(x+(7 if k=='boundary' else 0),cy+33+13*i,line,FS)
        return cy+42+13*(len(lines)-1)
    w=max(80,max(text_width(line,FS) for line in lines)+20)
    height=32+13*(len(lines)-1)
    c.rect(x-w/2,cy-14,w,height,BLUE,BLACK,1)
    for i,line in enumerate(lines): c.text(x,cy+2+13*i,line,FS)
    return cy-14+height


def _left_of_icon(k, x, nm):
    if k == "boundary":
        return x - 17
    if k in ("entity", "control"):
        return x - 20
    if k == "actor":
        return x - 16
    return x - max(80, text_width(nm, FS) + 20) / 2


def render(spec, c, O):
    parts = spec["participants"]
    names = {p["id"]: O.nm(p["name"]) for p in parts}
    gap=max(130,float(spec.get('gap') or 170))
    header_lines={pid:wrap_text(name,gap-30,FS) for pid,name in names.items()}
    header_names={pid:'\n'.join(lines) for pid,lines in header_lines.items()}
    extra_header=13*(max(map(len,header_lines.values()))-1)
    x0 = spec.get("x0", 70)
    hy = 40
    xs = {p["id"]: x0 + i * gap for i, p in enumerate(parts)}
    kinds = {p["id"]: p.get("kind", "object") for p in parts}
    msgs = spec["messages"]
    frags = spec.get("fragments", [])

    before, after = defaultdict(float), defaultdict(float)
    for f in frags:
        before[f["from"]] += 28
        after[f["to"]] += 18
        for op in f.get("operands", [])[1:]:
            before[op["start"]] += 22

    # ---- rows ----------------------------------------------------------------------------
    y = hy + 78 + extra_header
    rows, num = [], 0
    numbered = spec.get("numbered", True)
    for idx, m in enumerate(msgs, 1):
        y += before[idx]
        kind = m.get("kind") or ("self" if m.get("from") == m.get("to") else "call")
        if kind == "ref":
            rows.append(dict(m=m, kind=kind, y=y + 34, lines=[], idx=idx))
            y += 96 + after[idx]
            continue
        num += 1
        txt = O.tx(m["text"]) if m.get("text") else ""
        if kind == "create":
            txt = (txt + " " if txt else "") + O.stereotype("create", False)
        if numbered:
            txt = "%d: %s" % (num, txt)
        lines = wrap_text(txt, gap - 24, FS) if kind != "self" else [txt]
        y += 13 * (len(lines) - 1)
        rows.append(dict(m=m, kind=kind, y=y, lines=lines, idx=idx))
        y += (62 if kind == "self" else 54) + after[idx]
    bottom = y + 6

    created = {r["m"]["to"]: r for r in rows if r["kind"] == "create"}
    destroyed = {}
    for r in rows:
        if r["kind"] == "destroy":
            destroyed[r["m"]["to"]] = r["y"]

    # ---- activation spans ------------------------------------------------------------------
    spans = {}
    for p in parts:
        pid = p["id"]
        mode = p.get("activation", "full" if kinds[pid] == "actor" else "auto")
        if mode == "none":
            continue
        ys = [r["y"] for r in rows if r["kind"] != "ref" and r["kind"] != "create" and pid in (r["m"]["from"], r["m"]["to"])]
        if not ys:
            continue
        end = destroyed.get(pid, bottom)
        if mode == "full" and pid not in created:
            spans[pid] = (hy + 70, end)
        else:
            last = max(ys)
            selfend = any(r["kind"] == "self" and r["m"]["from"] == pid and r["y"] == last for r in rows)
            spans[pid] = (min(ys) - 10, min(end, last + (22 if selfend else 10)))

    # ---- headers + lifelines ------------------------------------------------------------------
    c.nodes = {}
    for p in parts:
        pid, x, k = p["id"], xs[p["id"]], kinds[p["id"]]
        if pid in created:
            cy = created[pid]["y"]
            hb = _icon(c, k, x, cy, header_names[pid])
            ystart = hb + 2
        else:
            hb = _icon(c, k, x, hy + 5 if k != "object" else hy + 4, header_names[pid])
            ystart = max(hb + 8, hy + 62 + extra_header)
        c.nodes[pid] = (x - gap/2 + 8, (cy if pid in created else hy) - 30, x + gap/2 - 8, hb)
        c.line(x, ystart, x, destroyed.get(pid, bottom), BLACK, 1, (6, 4))
        if pid in destroyed:
            d = destroyed[pid]
            c.line(x - 8, d - 8, x + 8, d + 8, BLACK, 1.5)
            c.line(x - 8, d + 8, x + 8, d - 8, BLACK, 1.5)

    for pid, (a, b) in spans.items():
        c.rect(xs[pid] - BAR_W / 2, a, BAR_W, b - a, BLUE, BLACK, 1)

    # ---- fragments (frames) ------------------------------------------------------------------------
    def row_of(i):
        return rows[i - 1]

    def frag_parts(f):
        if f.get("participants"):
            ids = f["participants"]
        else:
            ids = set()
            for i in range(f["from"], f["to"] + 1):
                m = msgs[i - 1]
                if m.get("kind") == "ref":
                    ids.update(m.get("over", []))
                else:
                    ids.update([m["from"], m["to"]])
        return [xs[i] for i in ids]

    depth = {}
    for a in range(len(frags)):
        depth[a] = sum(1 for b in range(len(frags)) if b != a and frags[b]["from"] <= frags[a]["from"]
                       and frags[b]["to"] >= frags[a]["to"] and (frags[b]["from"], frags[b]["to"]) != (frags[a]["from"], frags[a]["to"]))
    for a, f in enumerate(frags):
        px = frag_parts(f)
        L = min(px) - 48 + 12 * depth[a]
        R = max(px) + 48 - 12 * depth[a]
        rf, rt = row_of(f["from"]), row_of(f["to"])
        nl = len(rf["lines"])
        T = rf["y"] - 42 - 13 * max(0, nl - 1) + 6 * depth[a]
        B = rt["y"] + (34 if rt["kind"] == "self" else 22) - 6 * depth[a]
        c.rect(L, T, R - L, B - T, "none", BLACK, 1)
        tw = text_width(f["op"], FS) + 16
        c.polygon([(L, T), (L + tw, T), (L + tw, T + 9), (L + tw - 8, T + 18), (L, T + 18)], WHITE, BLACK, 1)
        c.text(L + (tw - 4) / 2, T + 9, f["op"], FS, bold=True)
        ops = f.get("operands", [])
        if ops and ops[0].get("guard"):
            c.text(L + tw + 8, T + 9, O.tx(ops[0]["guard"]), FS, anchor="start")
        for op in ops[1:]:
            r = row_of(op["start"])
            sy = r["y"] - 38 - 13 * max(0, len(r["lines"]) - 1)
            c.line(L, sy, R, sy, BLACK, 1, (6, 4))
            if op.get("guard"):
                c.text(L + 8, sy + 10, O.tx(op["guard"]), FS, anchor="start")

    # ---- ref frames ---------------------------------------------------------------------------------------
    for r in rows:
        if r["kind"] != "ref":
            continue
        px = [xs[i] for i in r["m"]["over"]]
        L, R = min(px) - 40, max(px) + 40
        T, B = r["y"] - 24, r["y"] + 24
        c.rect(L, T, R - L, B - T, WHITE, BLACK, 1)
        c.polygon([(L, T), (L + 34, T), (L + 34, T + 9), (L + 26, T + 18), (L, T + 18)], WHITE, BLACK, 1)
        c.text(L + 15, T + 9, "ref", FS, bold=True)
        c.text((L + R) / 2, (T + B) / 2 + 6, O.tx(r["m"].get("text", "")), FS)

    # ---- messages ----------------------------------------------------------------------------------------------
    for r in rows:
        m, k, yy, lines = r["m"], r["kind"], r["y"], r["lines"]
        if k == "ref":
            continue
        fx, tx_ = xs[m["from"]], xs[m["to"]]
        if k == "self":
            x = fx + BAR_W / 2
            finish_poly(c, [(x, yy - 8), (x + 30, yy - 8), (x + 30, yy + 10), (x, yy + 10)], head="filled")
            log_edge(c,m['from'],m['to'],[(x,yy-8),(x+30,yy-8),(x+30,yy+10),(x,yy+10)])
            for j,line in enumerate(wrap_text(lines[0],max(gap*2-40,180),FS)):
                c.text(x+38,yy+1+13*j,line,FS,anchor='start')
            continue
        d = 1 if tx_ > fx else -1
        sx = fx + d * (BAR_W / 2 if m["from"] in spans else 0)
        if k == "create":
            ex = _left_of_icon(kinds[m["to"]], tx_, names[m["to"]]) if d > 0 else tx_ + 20
        else:
            ex = tx_ - d * (BAR_W / 2 if m["to"] in spans else 0)
        if k in ("return", "create"):
            finish_poly(c, [(sx, yy), (ex, yy)], head="open", dash=(6, 4))
        elif k == "async":
            finish_poly(c, [(sx, yy), (ex, yy)], head="open")
        else:
            finish_poly(c, [(sx, yy), (ex, yy)], head="filled")
        log_edge(c,m['from'],m['to'],[(sx,yy),(ex,yy)])
        cx = (sx + ex) / 2
        for i, ln in enumerate(lines):
            c.text(cx, yy - 10 - 13 * (len(lines) - 1 - i), ln, FS)
