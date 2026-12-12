"""Automatic placement: fills in `at` (and container `size`) for specs that omit coordinates.

Triggered per diagram when `spec["layout"] == "auto"` or any node lacks `at`.
Existing `at` values are ignored in auto mode (all nodes are re-placed together).
"""
import math
from collections import defaultdict, deque

from . import layout as L
from .canvas import text_width
from .style import FS


def _missing(items):
    return any("at" not in n for n in items)


def _walk(lst, key="children"):
    for n in lst:
        yield n
        for ch in n.get(key, []):
            yield from _walk([ch], key)
        for reg in n.get("regions", []):
            yield from _walk(reg, key)


def apply(spec, O):
    t = spec.get("type")
    fn = globals().get("_" + t)
    if not fn:
        return
    if spec.get("layout") == "auto" or fn.needs(spec):
        fn(spec, O)


def needs(f):
    def deco(fun):
        fun.needs = f
        return fun
    return deco


def _groups_of(tree):
    """id -> (parent id, region index) for every node of a hierarchical tree."""
    out = {}

    def walk(lst, key):
        for n in lst:
            out[n["id"]] = key
            gl = n.get("regions") or ([n["children"]] if n.get("children") else [])
            for k, g in enumerate(gl):
                walk(g, (n["id"], k))

    walk(tree, (None, 0))
    return out


def _free_line(a, b, pos, sizes, tb, group_of):
    """Cross coordinate of a straight a-b line that crosses no unrelated node, or None."""
    ax, cx, ws = (1, 0, 0) if tb else (0, 1, 1)
    hs = 1 - ws
    lo = max(pos[a][cx] - sizes[a][ws] / 2, pos[b][cx] - sizes[b][ws] / 2)
    hi = min(pos[a][cx] + sizes[a][ws] / 2, pos[b][cx] + sizes[b][ws] / 2)
    if hi - lo < 18:
        return None
    x = (lo + hi) / 2

    def anc(i):
        out, g = set(), group_of.get(i)
        while g and g[0] is not None:
            out.add(g[0])
            g = group_of.get(g[0])
        return out

    skip = {a, b} | anc(a) | anc(b)
    y1, y2 = sorted((pos[a][ax] + (sizes[a][hs] / 2 if pos[b][ax] > pos[a][ax] else -sizes[a][hs] / 2),
                     pos[b][ax] - (sizes[b][hs] / 2 if pos[b][ax] > pos[a][ax] else -sizes[b][hs] / 2)))
    for n, p in pos.items():
        if n in skip:
            continue
        if p[cx] - sizes[n][ws] / 2 + 2 < x < p[cx] + sizes[n][ws] / 2 - 2 and p[ax] + sizes[n][hs] / 2 > y1 and p[ax] - sizes[n][hs] / 2 < y2:
            return None
    return x


def _far(a, b, pos, sizes, tb):
    """Cross-axis coordinate just beyond every node whose extent overlaps the a-b span (gutter position)."""
    ax, cx, ws = (1, 0, 0) if tb else (0, 1, 1)
    hs = 1 - ws
    lo, hi = sorted((pos[a][ax], pos[b][ax]))
    far = max(pos[a][cx] + sizes[a][ws] / 2, pos[b][cx] + sizes[b][ws] / 2)
    for n, p in pos.items():
        if p[ax] + sizes[n][hs] / 2 >= lo and p[ax] - sizes[n][hs] / 2 <= hi:
            far = max(far, p[cx] + sizes[n][ws] / 2)
    return far


def _clear(a, b, pos, sizes, tb):
    """Detour distance (from the outer edge of a/b) that clears every node lying between a and b."""
    ax, cx, ws = (1, 0, 0) if tb else (0, 1, 1)
    hs = 1 - ws
    lo, hi = sorted((pos[a][ax], pos[b][ax]))
    base = max(pos[a][cx] + sizes[a][ws] / 2, pos[b][cx] + sizes[b][ws] / 2)
    far = base
    for n, p in pos.items():
        if p[ax] + sizes[n][hs] / 2 >= lo and p[ax] - sizes[n][hs] / 2 <= hi:
            far = max(far, p[cx] + sizes[n][ws] / 2)
    return max(36, far - base + 24)


def hint(edges, pos, sizes, group_of, direction="TB"):
    """Give connectors sides / port positions so auto-placed diagrams route cleanly:
    adjacent-layer edges leave/enter facing sides with spread ports, long or cross-container edges detour outside."""
    tb = direction == "TB"
    ax, cx = (1, 0) if tb else (0, 1)
    uf = {i: i for i in pos}

    def find(x):
        while uf[x] != x:
            uf[x] = uf[uf[x]]
            x = uf[x]
        return x

    for e in edges:
        a_, b_ = e.get("from"), e.get("to")
        if a_ in uf and b_ in uf and group_of.get(a_) == group_of.get(b_):
            uf[find(a_)] = find(b_)
    by_group = defaultdict(list)
    for i, g in group_of.items():
        if i in pos:
            by_group[(g, find(i))].append(i)
    layer = {}
    for g, ids in by_group.items():
        vals = sorted({round(pos[i][ax], 1) for i in ids})
        for i in ids:
            layer[i] = vals.index(round(pos[i][ax], 1))
    fwd, back = (("bottom", "top"), ("top", "bottom")) if tb else (("right", "left"), ("left", "right"))
    out_side = "right" if tb else "bottom"
    cs0 = 0 if tb else 1
    ports, dcount = defaultdict(list), defaultdict(int)
    gap_edges = defaultdict(list)
    for e in edges:
        a, b = e.get("from"), e.get("to")
        if a == b or a not in pos or b not in pos or e.get("from_side") or e.get("to_side") or e.get("via") or e.get("route") == "straight":
            continue
        e["_hinted"] = True
        if group_of.get(a) != group_of.get(b):
            k = dcount[out_side]; dcount[out_side] += 1
            d_ = pos[b][ax] - pos[a][ax]
            if abs(d_) < 1:
                e["from_side"] = e["to_side"] = out_side
                e["_detour"] = _clear(a, b, pos, sizes, tb) + 18 * k
            else:
                e["from_side"], e["to_side"] = fwd if d_ > 0 else back
                xs_ = _free_line(a, b, pos, sizes, tb, group_of)
                if xs_ is not None:
                    a1 = pos[a][cx] - sizes[a][cs0] / 2; b1 = pos[b][cx] - sizes[b][cs0] / 2
                    e["from_t"] = (xs_ - a1) / sizes[a][cs0]
                    e["to_t"] = (xs_ - b1) / sizes[b][cs0]
                else:
                    e["_gutter"] = _far(a, b, pos, sizes, tb) + 26 + 14 * k
            continue
        d = layer[b] - layer[a]
        if abs(d) == 1:
            sa, sb = fwd if d > 0 else back
            e["from_side"], e["to_side"] = sa, sb
            gap_edges[(group_of.get(a), min(layer[a], layer[b]))].append(e)
            ports[(a, sa)].append((e, "from_t", pos[b][cx]))
            ports[(b, sb)].append((e, "to_t", pos[a][cx]))
        elif abs(d) >= 2:
            k = dcount[(group_of.get(a), out_side)]; dcount[(group_of.get(a), out_side)] += 1
            e["from_side"], e["to_side"] = fwd if d > 0 else back
            e["_gutter"] = _far(a, b, pos, sizes, tb) + 26 + 14 * k
    for (node, side), lst in ports.items():
        n = len(lst)
        if n > 1:
            lst.sort(key=lambda t: t[2])
            for r, (e, key, _) in enumerate(lst):
                e[key] = 0.12 + 0.76 * (r + 1) / (n + 1)
                if key == "from_t":
                    e["_lside"] = -1 if e[key] < 0.5 else 1
    for key, lst in gap_edges.items():                       # stagger the middle runs of edges sharing a gap
        if len(lst) > 1:
            lst.sort(key=lambda e: pos[e["from"]][cx])
            for i, e in enumerate(lst):
                e["_mid"] = 0.2 + 0.6 * (i + 1) / (len(lst) + 1)
    cs = 0 if tb else 1
    for e in edges:
        a, b = e.get("from"), e.get("to")
        if e.get("from_side") and e.get("to_side") and "_detour" not in e and "_gutter" not in e and "from_t" not in e and "to_t" not in e and a in pos and b in pos:
            a1, a2 = pos[a][cx] - sizes[a][cs] / 2, pos[a][cx] + sizes[a][cs] / 2
            b1, b2 = pos[b][cx] - sizes[b][cs] / 2, pos[b][cx] + sizes[b][cs] / 2
            lo, hi = max(a1, b1), min(a2, b2)
            if hi - lo >= 18:
                x = (lo + hi) / 2
                e["from_t"] = (x - a1) / (a2 - a1)
                e["to_t"] = (x - b1) / (b2 - b1)


# ------------------------------------------------------------------------------ class
@needs(lambda s: _missing(s.get("classes", [])))
def _class(spec, O):
    from .classd import measure
    sizes = {c["id"]: measure(c, O)[:2] for c in spec["classes"]}
    edges = []
    for r in spec.get("relations", []):
        t = r.get("type", "assoc")
        if t in ("generalize", "generalization", "inherit", "realization"):
            edges.append((r["to"], r["from"]))          # parent above child
        else:
            edges.append((r["from"], r["to"]))
    engine=L.graphviz_layered if spec.get('layout_engine')=='graphviz' else L.layered
    pos, _ = engine(sizes, edges, spec.get("direction", "TB"), spec.get('gap_layer',90), spec.get('gap_node',70))
    for c in spec["classes"]:
        c["at"] = list(pos[c["id"]])
    hint(spec.get("relations", []), pos, sizes, {i: None for i in sizes}, spec.get("direction", "TB"))


# ------------------------------------------------------------------------------ erd
@needs(lambda s: _missing(s.get("tables", [])) or any(r.get("type") == "many_to_many" and not r.get("via", {}).get("at") for r in s.get("relations", [])))
def _erd(spec, O):
    from .erd import measure, expand
    if any(r.get("type") == "many_to_many" for r in spec.get("relations", [])):
        expand(spec, O)
    sizes = {t["id"]: measure(t, O)[:2] for t in spec["tables"]}
    many = ("zero_many", "one_many")
    edges = []
    for r in spec.get("relations", []):
        fc, tc = r.get("from_card", "one"), r.get("to_card", "zero_many")
        if tc in many and fc not in many:
            edges.append((r["from"], r["to"]))
        elif fc in many and tc not in many:
            edges.append((r["to"], r["from"]))
        else:
            edges.append((r["from"], r["to"]))
    engine=L.graphviz_layered if spec.get('layout_engine')=='graphviz' else L.layered
    pos, _ = engine(sizes, edges, spec.get("direction", "TB"), spec.get('gap_layer',90), spec.get('gap_node',80))
    for t in spec["tables"]:
        t["at"] = list(pos[t["id"]])
    hint(spec.get("relations", []), pos, sizes, {i: None for i in sizes}, spec.get("direction", "TB"))


# ------------------------------------------------------------------------------ package
@needs(lambda s: _missing(list(_walk(s.get("packages", [])))))
def _package(spec, O):
    tree = spec["packages"]
    edges = [(r["from"], r["to"]) for r in spec.get("relations", [])]
    pos, csize, _ = L.hier(tree, edges, lambda n: tuple(n.get("size", (150, 70))), spec.get("direction", "TB"),
                           pad=24, title_h=34, gap_layer=70, gap_node=50)
    for n in _walk(tree):
        n["at"] = list(pos[n["id"]])
        if n["id"] in csize:
            n["size"] = list(csize[n["id"]])
        elif "size" not in n:
            n["size"] = [150, 70]
    sizes = {n["id"]: tuple(n["size"]) for n in _walk(tree)}
    hint(spec.get("relations", []), pos, sizes, _groups_of(tree), spec.get("direction", "TB"))


# ------------------------------------------------------------------------------ activity
def _act_leaf(n, O):
    from .activity import node_size
    k = n.get("kind", "action")
    if k == "initial":
        return (24, 44) if n.get("name") else (18, 18)
    if k == "final":
        return (40, 40) if n.get("name") else (18, 18)
    if k == "flow_final":
        return (18, 18)
    if k in ("decision", "merge"):
        return (30, 30)
    if k in ("fork", "join"):
        return tuple(n.get("size", (90, 6)))
    if k == "ref":
        return tuple(n.get("size", (150, 54)))
    return node_size(n, O)


def _set_act_pos(n, p):
    k = n.get("kind", "action")
    if k == "initial" and n.get("name"):
        n["at"] = [p[0], p[1] - 13]
    else:
        n["at"] = list(p)


@needs(lambda s: _missing([n for n in _walk(s.get("nodes", [])) if n.get("kind") != "container"]))
def _activity(spec, O):
    tree = spec["nodes"]
    edges = [(e["from"], e["to"]) for e in spec.get("edges", [])]
    if spec.get("lanes"):
        return _activity_lanes(spec, O)
    pos, csize, _ = L.hier(tree, edges, lambda n: _act_leaf(n, O), spec.get("direction", "TB"),
                           pad=22, title_h=24, gap_layer=55, gap_node=40)
    for n in _walk(tree):
        if n.get("kind") == "container":
            n["at"] = list(pos[n["id"]])
            n["size"] = list(csize[n["id"]])
        else:
            _set_act_pos(n, pos[n["id"]])
    sizes = {n["id"]: (csize.get(n["id"]) or _act_leaf(n, O)) for n in _walk(tree)}
    hint(spec.get("edges", []), pos, sizes, _groups_of(tree), spec.get("direction", "TB"))


def _activity_lanes_h(spec, O):
    """Horizontal swimlanes: flow runs left -> right, each lane is a row."""
    nodes = [n for n in _walk(spec["nodes"]) if n.get("kind") != "container"]
    byid = {n["id"]: n for n in nodes}
    sizes = {n["id"]: _act_leaf(n, O) for n in nodes}
    edges = [(e["from"], e["to"]) for e in spec.get("edges", [])]
    pos, _ = L.layered(sizes, edges, "LR", 60, 30)
    cell = defaultdict(list)
    for i, n in byid.items():
        cell[(n.get("lane"), round(pos[i][0], 1))].append(i)
    lane_h = {}
    for ln in spec["lanes"]:
        need = [sum(sizes[i][1] for i in ids) + 30 * (len(ids) - 1)
                for (lane, _x), ids in cell.items() if lane == ln["id"]] or [60]
        lane_h[ln["id"]] = max(100, max(need) + 56)
    y, centers = 0, {}
    for ln in spec["lanes"]:
        ln["y"], ln["h"] = y, lane_h[ln["id"]]
        centers[ln["id"]] = y + lane_h[ln["id"]] / 2
        y += lane_h[ln["id"]]
    final = {}
    for (lane, xv), ids in cell.items():
        ids.sort(key=lambda i: pos[i][1])
        total = sum(sizes[i][1] for i in ids) + 30 * (len(ids) - 1)
        cur = centers.get(lane, 0) - total / 2
        for i in ids:
            final[i] = (pos[i][0], cur + sizes[i][1] / 2)
            cur += sizes[i][1] + 30
    for i, n in byid.items():
        _set_act_pos(n, final[i])
    hint(spec.get("edges", []), final, sizes, {i: None for i in sizes}, "LR")


def _activity_lanes(spec, O):
    if spec.get("lane_dir") == "horizontal":
        return _activity_lanes_h(spec, O)
    nodes = [n for n in _walk(spec["nodes"]) if n.get("kind") != "container"]
    byid = {n["id"]: n for n in nodes}
    sizes = {n["id"]: _act_leaf(n, O) for n in nodes}
    edges = [(e["from"], e["to"]) for e in spec.get("edges", [])]
    pos, _ = L.layered(sizes, edges, "TB", 50, 30)
    cell = defaultdict(list)
    for i, n in byid.items():
        cell[(n.get("lane"), round(pos[i][1], 1))].append(i)
    lane_w = {}
    for ln in spec["lanes"]:
        need = [sum(sizes[i][0] for i in ids) + 36 * (len(ids) - 1)
                for (lane, _y), ids in cell.items() if lane == ln["id"]] or [120]
        lane_w[ln["id"]] = max(180, max(need) + 70)
    x, centers = 0, {}
    for ln in spec["lanes"]:
        ln["x"], ln["w"] = x, lane_w[ln["id"]]
        centers[ln["id"]] = x + lane_w[ln["id"]] / 2
        x += lane_w[ln["id"]]
    final = {}
    for (lane, yv), ids in cell.items():
        ids.sort(key=lambda i: pos[i][0])
        total = sum(sizes[i][0] for i in ids) + 36 * (len(ids) - 1)
        cur = centers.get(lane, 0) - total / 2
        for i in ids:
            final[i] = (cur + sizes[i][0] / 2, pos[i][1])
            cur += sizes[i][0] + 36
    for i, n in byid.items():
        _set_act_pos(n, final[i])
    hint(spec.get("edges", []), final, sizes, {i: None for i in sizes}, "TB")


# ------------------------------------------------------------------------------ state
@needs(lambda s: _missing([n for n in _walk(s.get("states", [])) if not (n.get("children") or n.get("regions") or n.get("of"))]))
def _state(spec, O):
    from .state import leaf_size
    all_states = spec["states"]
    tree = [n for n in all_states if not n.get("of")]
    ep = {n["id"]: n["of"] for n in all_states if n.get("of")}
    lift = lambda i: ep.get(i, i)
    edges = [(lift(t["from"]), lift(t["to"])) for t in spec.get("transitions", []) if lift(t["from"]) != lift(t["to"])]
    pos, csize, _ = L.hier(tree, edges, lambda n: leaf_size(n, O), spec.get("direction", "TB"),
                           pad=24, title_h=30, gap_layer=70, gap_node=60)
    for n in _walk(tree):
        n["at"] = list(pos[n["id"]])
        if n["id"] in csize:
            n["size"] = list(csize[n["id"]])
    sizes = {n["id"]: (csize.get(n["id"]) or leaf_size(n, O)) for n in _walk(tree)}
    hint(spec.get("transitions", []), pos, sizes, _groups_of(tree), spec.get("direction", "TB"))


# ------------------------------------------------------------------------------ deployment
@needs(lambda s: _missing([n for n in _walk(s.get("nodes", [])) if not n.get("children")]))
def _deployment(spec, O):
    from .deployment import leaf_size
    tree = spec["nodes"]
    edges = [(l["from"], l["to"]) for l in spec.get("links", [])]
    pos, csize, _ = L.hier(tree, edges, lambda n: leaf_size(n, O), spec.get("direction", "TB"),
                           pad=26, title_h=48, gap_layer=100, gap_node=50)
    for n in _walk(tree):
        n["at"] = list(pos[n["id"]])
        if n["id"] in csize:
            n["size"] = list(csize[n["id"]])
    sizes = {n["id"]: (csize.get(n["id"]) or leaf_size(n, O)) for n in _walk(tree)}
    for l in spec.get("links", []):
        pass
    hint(spec.get("links", []), pos, sizes, _groups_of(tree), spec.get("direction", "TB"))
    for l in spec.get("links", []):
        if l.get("from_side") and not l.get("route"):
            l["route"] = "orthogonal"


# ------------------------------------------------------------------------------ communication
@needs(lambda s: _missing(s.get("nodes", [])))
def _communication(spec, O):
    nodes = spec["nodes"]
    sizes = {}
    for n in nodes:
        w = max(90, text_width(O.nm(n["name"]), FS) + 24)
        sizes[n["id"]] = (w, 90 if n.get("kind") == "actor" else 70)
    adj = defaultdict(list)
    for l in spec.get("links", []):
        if l["a"] != l["b"]:
            adj[l["a"]].append(l["b"]); adj[l["b"]].append(l["a"])
    start = next((n["id"] for n in nodes if n.get("kind") == "actor"), nodes[0]["id"])
    dist, dq = {start: 0}, deque([start])
    while dq:
        u = dq.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                dq.append(v)
    edges = []
    for l in spec.get("links", []):
        a, b = l["a"], l["b"]
        if a == b:
            continue
        da, db = dist.get(a, 99), dist.get(b, 99)
        if da == db:
            continue
        edges.append((a, b) if da < db else (b, a))
    pos, _ = L.layered(sizes, edges, "TB", 170, 190)
    for n in nodes:
        n["at"] = list(pos[n["id"]])


# ------------------------------------------------------------------------------ use case (detail)
def _uc_detail(spec, O, ucs, acts, rels, usz, asz):
    """Detail diagram like the VP originals: actors left; the main use case in the middle; its <<include>>d use
    cases directly above it; <<extend>> use cases to its right; a generalized (parent) use case left of its child."""
    uc_ids = set(usz)
    a_ids = set(asz)
    inc, ext, gen, linked = defaultdict(list), defaultdict(list), {}, defaultdict(list)
    included, extending = set(), set()
    for r in rels:
        t, a, b = r.get("type", "assoc"), r["from"], r["to"]
        if t == "include":
            inc[a].append(b); included.add(b)
        elif t == "extend":
            ext[b].append(a); extending.add(a)
        elif t in ("generalize", "generalization") and a in uc_ids and b in uc_ids:
            gen[a] = b
        elif a in a_ids and b in uc_ids:
            linked[a].append(b)
        elif b in a_ids and a in uc_ids:
            linked[b].append(a)
    gen_parents = set(gen.values())
    grid = {}

    def up_rows(u, seen=()):
        n = 0
        for i_ in inc[u]:
            if i_ not in seen:
                n = max(n, 1 + up_rows(i_, seen + (u,)))
        return n

    def put(u, col, row):
        if u not in grid:
            grid[u] = (col, row)

    def fill(u):
        col, row = grid[u]
        k = 0
        for i_ in inc[u]:
            if i_ in grid:
                continue
            put(i_, col, row - 1 - k)
            k += 1
            fill(i_)
        if u in gen and gen[u] not in grid:
            put(gen[u], col - 1, row)
            fill(gen[u])
        for k, e in enumerate(ext[u]):
            if e not in grid:
                put(e, col + 1, row + k)
                fill(e)

    mains = [u["id"] for u in ucs if u["id"] not in included and u["id"] not in extending and u["id"] not in gen_parents]
    nxt = 0
    for m in mains:
        r0 = nxt + up_rows(m)
        put(m, 2, r0)
        fill(m)
        nxt = max(r for _, r in grid.values()) + 1
    for u in ucs:                                                # anything left over
        if u["id"] not in grid:
            put(u["id"], 2, nxt)
            fill(u["id"])
            nxt = max(r for _, r in grid.values()) + 1
    mn_r = min(r for _, r in grid.values())
    mn_c = min(c_ for c_, _ in grid.values())
    cols = sorted({c_ for c_, _ in grid.values()})
    rows = sorted({r for _, r in grid.values()})
    colw = {c_: max(usz[u][0] for u, (cc, _) in grid.items() if cc == c_) + 120 for c_ in cols}
    rowh = {r: max(usz[u][1] for u, (_, rr) in grid.items() if rr == r) + 64 for r in rows}
    x0, xs_ = 230, {}
    cur = x0
    for c_ in cols:
        xs_[c_] = cur + colw[c_] / 2 - 60
        cur += colw[c_]
    ys_, cur = {}, 70
    for r in rows:
        ys_[r] = cur + rowh[r] / 2 - 32
        cur += rowh[r]
    for u in ucs:
        cc, rr = grid[u["id"]]
        u["at"] = [xs_[cc], ys_[rr]]
    # actors: left column, level with the use cases they touch; parents above children
    amean = {}
    for a in acts:
        ys = [ys_[grid[u][1]] for u in linked[a["id"]] if u in grid]
        amean[a["id"]] = sum(ys) / len(ys) if ys else None
    gens = [(r["from"], r["to"]) for r in rels
            if r.get("type") in ("generalize", "generalization") and r["from"] in a_ids and r["to"] in a_ids]
    for a in acts:
        if amean[a["id"]] is None:
            rel = [amean[p_] for c_, p_ in gens if c_ == a["id"] and amean[p_] is not None] + \
                  [amean[c_] for c_, p_ in gens if p_ == a["id"] and amean[c_] is not None]
            amean[a["id"]] = sum(rel) / len(rel) if rel else 110
    for c_, p_ in gens:
        if amean[p_] > amean[c_] - 110:
            amean[p_] = amean[c_] - 110
    last = -1e9
    for a in sorted(acts, key=lambda q: amean[q["id"]]):
        y = max(amean[a["id"]], last + 110)
        a["at"] = [90, y] if a.get("kind") != "system" else [110, y]
        last = y
    for r in rels:
        if r.get("type") in ("generalize", "generalization") and r["from"] in a_ids and r["to"] in a_ids:
            r.setdefault("route", "orthogonal")


# ------------------------------------------------------------------------------ use case
def _uc_grouped_overview(spec,O,ucs,acts,rels,usz,asz,system):
    """Keep each actor's functional group together instead of filling columns blindly."""
    uids=set(usz); aids=set(asz)
    linked=defaultdict(list)
    for r in rels:
        a,b=r['from'],r['to']
        if a in aids and b in uids: linked[a].append(b)
        if b in aids and a in uids: linked[b].append(a)
    parents={r['to'] for r in rels if r.get('type') in ('generalize','generalization') and r['from'] in aids and r['to'] in aids}
    owner={}
    for a in sorted(acts,key=lambda n:-len(linked[n['id']])):
        for uid in linked[a['id']]: owner.setdefault(uid,a['id'])
    for _ in range(len(ucs)):
        for r in rels:
            a,b=r['from'],r['to']
            if a in uids and b in uids:
                if a in owner and b not in owner: owner[b]=owner[a]
                if b in owner and a not in owner: owner[a]=owner[b]
    groups=defaultdict(list)
    for u in ucs: groups[owner.get(u['id'])].append(u)
    global_ids=[p for p in parents if p in groups and len(groups[p])<=2 and next((a.get('side') for a in acts if a['id']==p),None) in (None,'top')]
    columns=system.get('cols') or (2 if len(ucs)>10 and len(groups)>1 else 1)
    width=max(usz[u['id']][0] for u in ucs)
    pitch=max(78,max(h for w,h in usz.values())+30)
    col_pitch=width+170
    left=240; top=140 if global_ids else 90
    heights=[top+sum(len(groups[g]) for g in global_ids)*pitch]*columns
    group_col={}; positions={}
    global_row=0
    for gid in sorted(global_ids):
        for u in groups[gid]:
            positions[u['id']]=(left+width/2+(columns-1)*col_pitch/2,top+global_row*pitch)
            global_row+=1
    for gid,members in groups.items():
        if gid in global_ids: continue
        actor=next((n for n in acts if n['id']==gid),{})
        explicit=actor.get('side')
        col=0 if explicit=='left' else columns-1 if explicit=='right' else min(range(columns),key=lambda k:(heights[k],k))
        group_col[gid]=col
        for i,u in enumerate(members): positions[u['id']]=(left+width/2+col*col_pitch,heights[col]+i*pitch)
        heights[col]+=len(members)*pitch+36
    for u in ucs: u['at']=list(positions[u['id']])
    right=left+width+(columns-1)*col_pitch
    last={}
    for a in acts:
        aid=a['id']
        if aid in global_ids:
            a['at']=[(left+right)/2,top-160]
            continue
        touched=linked[aid]
        col=group_col.get(aid)
        if col is None and touched:
            col=min(range(columns),key=lambda k:abs(sum(positions[u][0] for u in touched)/len(touched)-(left+width/2+k*col_pitch)))
        col=col or 0
        side=a.get('side') or ('left' if col==0 else 'right')
        if side=='top':
            a['at']=[left+width/2+col*col_pitch,top-160]
            continue
        ys=[positions[u][1] for u in touched]
        y=sum(ys)/len(ys) if ys else top
        y=max(y,last.get(side,-1e6)+115);last[side]=y
        a['at']=[left-140 if side=='left' else right+140,y]
    for r in rels:
        r.setdefault('route','orthogonal')
    # Boundary follows the actual nodes; automatic title padding is retained.
    system.pop('box',None)


@needs(lambda s: _missing(s.get("usecases", [])) or _missing(s.get("actors", [])))
def _usecase(spec, O):
    from .usecase import fit_ellipse, actor_size
    ucs, acts, rels = spec.get("usecases", []), spec.get("actors", []), spec.get("relations", [])
    usz = {u["id"]: fit_ellipse(O.nm(u["name"]), u.get("extension_points"), u.get("size"))[:2] for u in ucs}
    asz = {a["id"]: actor_size(a, O) for a in acts}
    uc_ids, a_ids = set(usz), set(asz)
    systems = list(spec.get("systems", []))
    if spec.get("system") is not None:
        s0 = spec["system"]; s0.setdefault("id", "_sys"); systems.append(s0)
    for s in systems:
        s.pop("box", None)

    if not systems:                                              # detail diagram: no boundary
        return _uc_detail(spec, O, ucs, acts, rels, usz, asz)

    if len(systems)==1 and len(ucs)>6:
        return _uc_grouped_overview(spec,O,ucs,acts,rels,usz,asz,systems[0])

    # ---- overview with system boundary(ies) -------------------------------------------------------------
    linked = defaultdict(list)                                    # actor -> use cases
    children = defaultdict(list)                                  # uc -> included/extending uc
    for r in rels:
        a, b, t = r["from"], r["to"], r.get("type", "assoc")
        if t in ("include", "extend"):
            children[a].append(b)
            children[b].append(a)
        elif a in a_ids and b in uc_ids:
            linked[a].append(b)
        elif b in a_ids and a in uc_ids:
            linked[b].append(a)

    def order_for(members):
        order, ms = [], set(members)

        def add(u):
            if u in ms and u not in order:
                order.append(u)
                for ch in children[u]:
                    add(ch)

        for a in acts:
            for u in linked[a["id"]]:
                add(u)
        for u in members:
            add(u)
        return order

    groups = []
    for s in systems:
        sid = s["id"]
        mem = [u["id"] for u in ucs if u.get("system", systems[0]["id"] if len(systems) == 1 else None) == sid]
        if len(systems) == 1:
            mem = [u["id"] for u in ucs]
        groups.append((s, order_for(mem)))
    maxw = max(w for w, h in usz.values()) if usz else 100
    pitch = max(62, max(h for w, h in usz.values()) + 16) if usz else 62
    x_cursor, ucy = 230, {}
    all_x1, all_x2 = 1e9, -1e9
    for s, order in groups:
        n = len(order)
        cols = s.get("cols") or (1 if n <= 12 else 2)
        per = max(1, math.ceil(n / cols))
        for idx, u in enumerate(order):
            col, row = idx // per, idx % per
            cx = x_cursor + 30 + maxw / 2 + col * (maxw + 50)
            cy = 110 + row * pitch
            uu = next(q for q in ucs if q["id"] == u)
            uu["at"] = [cx, cy]
            ucy[u] = cy
        width = 60 + cols * maxw + (cols - 1) * 50
        all_x1, all_x2 = min(all_x1, x_cursor), max(all_x2, x_cursor + width)
        x_cursor += width + 50
    byid_a = {a["id"]: a for a in acts}
    byid_uc = {u["id"]: u for u in ucs}
    amean = {}
    for a in acts:
        ys = [ucy[u] for u in linked[a["id"]] if u in ucy]
        amean[a["id"]] = sum(ys) / len(ys) if ys else None
    # connected components of actors through generalization stay on the same side
    comp = {a["id"]: a["id"] for a in acts}

    def find(x):
        while comp[x] != x:
            comp[x] = comp[comp[x]]
            x = comp[x]
        return x

    gens = [(r["from"], r["to"]) for r in rels
            if r.get("type") in ("generalize", "generalization") and r["from"] in a_ids and r["to"] in a_ids]
    for c_, p_ in gens:
        comp[find(c_)] = find(p_)
    members = defaultdict(list)
    for a in acts:
        members[find(a["id"])].append(a["id"])
    side = {}
    order_c = sorted(members, key=lambda k: -sum(len(linked[m]) for m in members[k]))
    ux = [u["at"][0] for u in ucs]
    centre = (min(ux) + max(ux)) / 2 if ux else 0
    flip = 0
    for k in order_c:
        explicit = next((byid_a[m].get("side") for m in members[k] if byid_a[m].get("side")), None)
        xs_ = [byid_uc[u]["at"][0] for m in members[k] for u in linked[m]]
        if explicit:
            sd = explicit
        elif xs_ and abs(sum(xs_) / len(xs_) - centre) > 40:
            sd = "left" if sum(xs_) / len(xs_) < centre else "right"
        else:
            sd = "left" if flip % 2 == 0 else "right"
            flip += 1
        for m in members[k]:
            side[m] = byid_a[m].get("side") or sd
    for r in rels:
        if r.get("type") in ("generalize", "generalization") and r["from"] in a_ids and r["to"] in a_ids:
            r.setdefault("route", "orthogonal")
    for a in acts:
        if amean[a["id"]] is None:
            kids = [amean[m] for m in members[find(a["id"])] if amean[m] is not None]
            amean[a["id"]] = (sum(kids) / len(kids)) if kids else 110
    for c_, p_ in gens:                                           # parent actor sits above its children
        if side[c_] == side[p_] and amean[p_] > amean[c_] - 105:
            amean[p_] = amean[c_] - 105
    depth = {a["id"]: 0 for a in acts}
    for _ in range(len(acts)):
        for c_, p_ in gens:
            depth[c_] = max(depth[c_], depth[p_] + 1)
    maxd = {}
    for a in acts:
        k = find(a["id"])
        maxd[k] = max(maxd.get(k, 0), depth[a["id"]])
    for sd in ("left", "right", "top"):
        group = sorted([a for a in acts if side[a["id"]] == sd], key=lambda q: amean[q["id"]])
        if sd == "top":
            for k, a in enumerate(group):
                a["at"] = [(all_x1 + all_x2) / 2 + k * 160, 20]
            continue
        last = -1e9
        for a in group:
            y = max(amean[a["id"]], last + 105)
            off = 130 * (maxd[find(a["id"])] - depth[a["id"]])
            x = (all_x1 - 120 - off) if sd == "left" else (all_x2 + 120 + off)
            a["at"] = [x, y]
            last = y
    for r in rels:                                               # route child -> parent around the outside
        if r.get("type") in ("generalize", "generalization") and r["from"] in a_ids and r["to"] in a_ids \
                and not r.get("from_side") and not r.get("to_side") and side[r["from"]] in ("left", "right"):
            r["from_side"] = side[r["from"]]
            r["to_side"] = "bottom"
