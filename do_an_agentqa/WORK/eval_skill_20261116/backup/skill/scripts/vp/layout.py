"""Automatic layout: layered (Sugiyama-lite) placement + hierarchical containers.

All functions work with node *centres* and (w, h) sizes in VP pixels.
"""
import math
from collections import defaultdict
import shutil
import subprocess
import shlex

import sys
sys.setrecursionlimit(10000)


def graphviz_layered(sizes,edges,direction='TB',gap_layer=80,gap_node=60):
    """Optional local placement engine; rendering and connector routing stay VP-native."""
    executable=shutil.which('dot')
    if not executable: raise ValueError('layout_engine=graphviz requires the local dot executable; use native otherwise')
    ids={name:'n%d'%i for i,name in enumerate(sizes)}
    lines=['digraph G {', 'graph [rankdir=%s,nodesep=%.5f,ranksep=%.5f];'%(direction,gap_node/72,gap_layer/72),
           'node [shape=box,label="",fixedsize=true];']
    for name,(w,h) in sizes.items(): lines.append('%s [width=%.6f,height=%.6f];'%(ids[name],w/72,h/72))
    for a,b in edges:
        if a in ids and b in ids and a!=b: lines.append('%s -> %s;'%(ids[a],ids[b]))
    lines.append('}')
    process=subprocess.run([executable,'-Tplain'],input='\n'.join(lines),capture_output=True,text=True,encoding='utf-8',timeout=20)
    if process.returncode: raise ValueError('Graphviz placement failed: '+process.stderr.strip())
    positions={};width=height=0
    for line in process.stdout.splitlines():
        fields=shlex.split(line)
        if fields[0]=='graph': width,height=float(fields[2])*72,float(fields[3])*72
        elif fields[0]=='node': positions[fields[1]]=(float(fields[2])*72,height-float(fields[3])*72)
    if len(positions)!=len(sizes): raise ValueError('Graphviz did not return every node')
    return {name:positions[code] for name,code in ids.items()},(width,height)


def _components(ids, edges):
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        if a in parent and b in parent:
            parent[find(a)] = find(b)
    groups = defaultdict(list)
    for i in ids:
        groups[find(i)].append(i)
    return [groups[k] for k in sorted(groups, key=lambda k: ids.index(groups[k][0]))]


def _layered_one(ids, sizes, edges, direction, gap_layer, gap_node):
    idset = set(ids)
    es = []
    for a, b in edges:
        if a in idset and b in idset and a != b and (a, b) not in es:
            es.append((a, b))
    out = defaultdict(list)
    for a, b in es:
        out[a].append(b)
    color, flipped = {}, set()

    def dfs(u):
        color[u] = 1
        for v in out[u]:
            if color.get(v) == 1:
                flipped.add((u, v))
            elif v not in color:
                dfs(v)
        color[u] = 2

    for i in ids:
        if i not in color:
            dfs(i)
    dag = []
    for a, b in es:
        e = (b, a) if (a, b) in flipped else (a, b)
        if e not in dag and (e[1], e[0]) not in dag:
            dag.append(e)
    preds, succs = defaultdict(list), defaultdict(list)
    for a, b in dag:
        preds[b].append(a)
        succs[a].append(b)
    layer = {}
    indeg = {i: len(preds[i]) for i in ids}
    queue = [i for i in ids if indeg[i] == 0]
    k = 0
    while k < len(queue):
        u = queue[k]; k += 1
        layer.setdefault(u, 0)
        for v in succs[u]:
            layer[v] = max(layer.get(v, 0), layer[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    for i in ids:
        layer.setdefault(i, 0)
    for u in ids:                               # pull sources next to their first successor
        if not preds[u] and succs[u]:
            layer[u] = min(layer[v] for v in succs[u]) - 1
    m = min(layer.values())
    for i in ids:
        layer[i] -= m
    L = max(layer.values()) + 1
    layers = [[i for i in ids if layer[i] == l] for l in range(L)]

    def norm(i, idx):
        return (idx[i] + 0.5) / max(1, len(layers[layer[i]]))

    def reindex():
        idx = {}
        for lay in layers:
            for n, i in enumerate(lay):
                idx[i] = n
        return idx

    for _ in range(8):
        idx = reindex()
        for l in range(1, L):
            layers[l].sort(key=lambda i: (sum(norm(p, idx) for p in preds[i]) / len(preds[i])) if preds[i] else norm(i, idx))
            idx = reindex()
        for l in range(L - 2, -1, -1):
            layers[l].sort(key=lambda i: (sum(norm(s, idx) for s in succs[i]) / len(succs[i])) if succs[i] else norm(i, idx))
            idx = reindex()

    tb = direction == "TB"
    cross = {i: (sizes[i][0] if tb else sizes[i][1]) for i in ids}
    along = {i: (sizes[i][1] if tb else sizes[i][0]) for i in ids}
    xs = {}
    for lay in layers:
        total = sum(cross[i] for i in lay) + gap_node * (len(lay) - 1)
        x = -total / 2
        for i in lay:
            xs[i] = x + cross[i] / 2
            x += cross[i] + gap_node

    def resolve(lay, desired):
        n = len(lay)
        f, b = [], [0] * n
        for q in range(n):
            x = desired[q]
            if q:
                x = max(x, f[-1] + (cross[lay[q - 1]] + cross[lay[q]]) / 2 + gap_node)
            f.append(x)
        for q in range(n - 1, -1, -1):
            x = desired[q]
            if q < n - 1:
                x = min(x, b[q + 1] - (cross[lay[q]] + cross[lay[q + 1]]) / 2 - gap_node)
            b[q] = x
        for q, i in enumerate(lay):
            xs[i] = (f[q] + b[q]) / 2

    for _ in range(10):
        for l in range(1, L):
            resolve(layers[l], [sum(xs[p] for p in preds[i]) / len(preds[i]) if preds[i] else xs[i] for i in layers[l]])
        for l in range(L - 2, -1, -1):
            resolve(layers[l], [sum(xs[s] for s in succs[i]) / len(succs[i]) if succs[i] else xs[i] for i in layers[l]])

    ys, y = {}, 0.0
    for l, lay in enumerate(layers):
        th = max(along[i] for i in lay)
        for i in lay:
            ys[i] = y + th / 2
        y += th + gap_layer
    pos = {i: ((xs[i], ys[i]) if tb else (ys[i], xs[i])) for i in ids}
    return pos


def _bbox(pos, sizes):
    x1 = min(pos[i][0] - sizes[i][0] / 2 for i in pos)
    y1 = min(pos[i][1] - sizes[i][1] / 2 for i in pos)
    x2 = max(pos[i][0] + sizes[i][0] / 2 for i in pos)
    y2 = max(pos[i][1] + sizes[i][1] / 2 for i in pos)
    return x1, y1, x2, y2


def layered(sizes, edges, direction="TB", gap_layer=80, gap_node=60, max_row=1500, comp_gap=90):
    """sizes {id:(w,h)}, edges [(a,b)] meaning a is ranked before b.
    Returns ({id:(cx,cy)}, (width,height)); top-left of the drawing is (0,0)."""
    ids = list(sizes)
    if not ids:
        return {}, (0, 0)
    placed, x, y, rowh = {}, 0.0, 0.0, 0.0
    maxx = 0.0
    for comp in _components(ids, edges):
        pos = _layered_one(comp, sizes, edges, direction, gap_layer, gap_node)
        bx1, by1, bx2, by2 = _bbox(pos, sizes)
        w, h = bx2 - bx1, by2 - by1
        if x > 0 and x + w > max_row:
            x, y, rowh = 0.0, y + rowh + comp_gap, 0.0
        for i, (cx, cy) in pos.items():
            placed[i] = (cx - bx1 + x, cy - by1 + y)
        x += w + comp_gap
        rowh = max(rowh, h)
        maxx = max(maxx, x - comp_gap)
    return placed, (maxx, y + rowh)


def hier(tree, edges, leaf_size, direction="TB", pad=24, title_h=28, gap_layer=60, gap_node=44, root_gap=(80, 60)):
    """Hierarchical layout. tree: list of node dicts (id, optional children / regions).
    Returns (pos {id:(cx,cy)} absolute, size {container_id:(w,h)}, regions {container_id:[y_sep,...]})."""
    nodes, parent = {}, {}

    def groups(n):
        if n.get("regions"):
            return n["regions"]
        return [n["children"]] if n.get("children") else []

    def walk(lst, par):
        for n in lst:
            nodes[n["id"]] = n
            parent[n["id"]] = par
            for g in groups(n):
                walk(g, n["id"])

    walk(tree, None)

    def chain(i):
        out = [i]
        while parent.get(out[-1]) is not None:
            out.append(parent[out[-1]])
        return out

    rel, csize, region_off = {}, {}, {}

    def lift(i, group_ids):
        for a in chain(i):
            if a in group_ids:
                return a
        return None

    def solve_group(members, gdir, gg_layer, gg_node, max_row):
        ids = [m["id"] for m in members]
        sizes = {}
        for m in members:
            sizes[m["id"]] = solve_container(m) if groups(m) else leaf_size(m)
        gset = set(ids)
        le = []
        for a, b in edges:
            la, lb = lift(a, gset), lift(b, gset)
            if la and lb and la != lb:
                le.append((la, lb))
        pos, (w, h) = layered(sizes, le, gdir, gg_layer, gg_node, max_row=max_row, comp_gap=root_gap[0] if max_row > 3000 else 50)
        return pos, sizes, (w, h)

    def solve_container(n):
        if n["id"] in csize:
            return csize[n["id"]]
        gl = groups(n)
        parts, tot_h, max_w = [], 0.0, 0.0
        for g in gl:
            pos, sizes, (w, h) = solve_group(g, direction, gap_layer * 0.8, gap_node * 0.8, 700)
            parts.append((pos, sizes, w, h))
            tot_h += h
            max_w = max(max_w, w)
        tot_h += (len(parts) - 1) * 18
        W, H = max_w + 2 * pad, tot_h + 2 * pad + title_h
        y0 = -H / 2 + pad + title_h
        seps = []
        for k, (pos, sizes, w, h) in enumerate(parts):
            for i, (cx, cy) in pos.items():
                rel[i] = (cx - w / 2, y0 + cy)
            if k < len(parts) - 1:
                seps.append(y0 + h + 9 - H / 2 + H / 2)   # placeholder, fixed below
            y0 += h + 18
        # separator y (relative to container centre)
        seps, yy = [], -H / 2 + pad + title_h
        for k, (pos, sizes, w, h) in enumerate(parts[:-1]):
            yy += h + 9
            seps.append(yy)
            yy += 9
        region_off[n["id"]] = seps
        csize[n["id"]] = (W, H)
        return W, H

    top_pos, top_sizes, (tw, th) = solve_group(tree, direction, gap_layer, gap_node, 1500)
    for n in tree:
        pass
    absolute = {}

    def place(i, c):
        absolute[i] = c
        n = nodes[i]
        for g in groups(n):
            for m in g:
                dx, dy = rel[m["id"]]
                place(m["id"], (c[0] + dx, c[1] + dy))

    for i, c in top_pos.items():
        place(i, c)
    regions = {i: [absolute[i][1] + s for s in seps] for i, seps in region_off.items()}
    return absolute, dict(csize), regions
