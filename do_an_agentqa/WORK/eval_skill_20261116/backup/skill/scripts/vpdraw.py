#!/usr/bin/env python3
"""vpdraw.py - render a JSON diagram spec in Visual Paradigm style.

usage: python3 vpdraw.py spec.json out_basename [--png] [--svg] [--scale 2]
Writes out_basename.svg and/or out_basename.png (default: both; PNG needs Pillow).
"""
import argparse, importlib, json, os, sys, copy, shutil, math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vp.canvas import Canvas          # noqa: E402
from vp.style import Opts             # noqa: E402

TYPES = {
    "usecase": "vp.usecase", "class": "vp.classd", "activity": "vp.activity",
    "sequence": "vp.sequence", "communication": "vp.comm", "package": "vp.package", "erd": "vp.erd",
    "state": "vp.state", "deployment": "vp.deployment", "timing": "vp.timing",
}


def validate_ids(spec):
    keys={'usecase':('actors','usecases'),'class':('classes',),'erd':('tables',),
          'sequence':('participants',),'communication':('nodes',),'activity':('nodes',),
          'state':('states',),'package':('packages',),'deployment':('nodes',),'timing':('lifelines',)}
    ids=[]
    def walk(nodes):
        for node in nodes:
            identifier=node.get('id')
            if not isinstance(identifier,str) or not identifier:raise ValueError('Each diagram node needs a non-empty string id')
            ids.append(identifier);walk(node.get('children',[]))
            for region in node.get('regions',[]):walk(region)
    for key in keys.get(spec.get('type'),()):walk(spec.get(key,[]))
    duplicate=sorted({identifier for identifier in ids if ids.count(identifier)>1})
    if duplicate:raise ValueError('Duplicate node IDs would lose model elements: '+', '.join(duplicate))


def _build_once(spec):
    spec=copy.deepcopy(spec)
    validate_ids(spec)
    if spec.get('direction','TB') not in ('TB','LR'):raise ValueError('direction must be TB or LR')
    t = spec.get("type")
    if t not in TYPES:
        raise SystemExit("spec.type must be one of: " + ", ".join(sorted(TYPES)))
    mod = importlib.import_module(TYPES[t])
    O = Opts(spec)
    from vp import autolayout
    from vp.notes import render_notes
    autolayout.apply(spec, O)
    validate_ids(spec)
    c = Canvas(margin=spec.get("margin", 20))
    mod.render(spec, c, O)
    render_notes(spec, c, O)
    c.shared_paths={}
    for key in ('relations','edges','links','transitions'):
        for edge in spec.get(key,[]):
            if edge.get('_shared_trunk'):
                c.shared_paths[(edge['from'],edge['to'])]=edge['_shared_trunk']
    c.orthogonal_edges=set()
    if t=='sequence' or (t=='communication' and spec.get('routing','orthogonal' if len(spec['nodes'])>4 else 'straight')=='orthogonal'):
        c.orthogonal_edges=set(range(len(getattr(c,'edges',[]))))
    elif t in ('class','erd','activity','state','package','deployment','usecase'):
        source=spec.get({'class':'relations','erd':'relations','activity':'edges','state':'transitions','package':'relations','deployment':'links','usecase':'relations'}[t],[])
        default='straight' if t=='usecase' else 'orthogonal'
        c.orthogonal_edges={i for i,e in enumerate(source) if e.get('route',default)=='orthogonal' or e.get('via') or e.get('from_side') or e.get('to_side')}
    from vp.jumps import render_line_jumps
    render_line_jumps(c,spec.get('line_jumps','gap' if t in ('class','erd','communication','usecase') else 'off'))
    c.resolved_spec=spec
    return c


def build(spec):
    """Build without mutating input; compare a bounded set of dense auto layouts."""
    engine=spec.get('layout_engine','auto')
    if engine not in ('auto','native','graphviz'):
        raise ValueError('layout_engine must be auto, native or graphviz')
    nodes=spec.get('classes',[]) if spec.get('type')=='class' else spec.get('tables',[]) if spec.get('type')=='erd' else []
    automatic=spec.get('layout')=='auto' or any('at' not in n for n in nodes)
    if engine!='auto' or not automatic or len(nodes)<10:
        c=_build_once(spec);c.layout_candidates=[]
        return c
    variants=[('native',spec.get('gap_layer',90),'short')]
    if shutil.which('dot'):
        gaps=[spec['gap_layer']] if 'gap_layer' in spec else [50.4,79.2,115.2]
        variants.extend(('graphviz',gap,order) for gap in gaps for order in ('short','long'))
    best=None;candidates=[];failures=[]
    from vp.quality import diagnostics
    for engine,gap,order in variants:
        trial=copy.deepcopy(spec)
        trial.update(layout_engine=engine,gap_layer=gap,routing_order=order)
        trial.setdefault('gap_node',54 if engine=='graphviz' else 80)
        try: c=_build_once(trial)
        except ValueError as error:
            failures.append(str(error));continue
        review=diagnostics(c)
        hard=[w for w in lint(c) if not w.startswith(('CROSSING:','SHARED:'))]
        length=sum(math.dist(p,q) for _,_,pts in getattr(c,'edges',[]) for p,q in zip(pts,pts[1:]))
        x1,y1,x2,y2=c.bbox()
        score=(len(hard),review['metrics']['unintentional_overlap_pairs'],review['metrics']['crossing_pairs'],round(length/100),(x2-x1)*(y2-y1))
        candidates.append({'engine':engine,'gap_layer':gap,'routing_order':order,'score':score})
        if best is None or score<best[0]: best=(score,c)
        if score[:3]==(0,0,0): break
    if best is None: raise ValueError('; '.join(dict.fromkeys(failures)))
    c=best[1];c.layout_candidates=candidates
    return c


def _seg_rect(p, q, r, shrink=3):
    """Liang-Barsky: does segment p-q cross rectangle r (shrunk)?"""
    x1, y1, x2, y2 = r[0] + shrink, r[1] + shrink, r[2] - shrink, r[3] - shrink
    if x2 <= x1 or y2 <= y1:
        return False
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x1), (dx, x2 - p[0]), (-dy, p[1] - y1), (dy, y2 - p[1])):
        if pp == 0:
            if qq < 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def _seg_ellipse(p, q, r, shrink=4):
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    rx, ry = (r[2] - r[0]) / 2 - shrink, (r[3] - r[1]) / 2 - shrink
    if rx <= 0 or ry <= 0:
        return False
    n = max(2, int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 3))
    for k in range(n + 1):
        x = p[0] + (q[0] - p[0]) * k / n
        y = p[1] + (q[1] - p[1]) * k / n
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1:
            return True
    return False


def lint(c):
    """Layout problems worth fixing: overlapping nodes, connectors through unrelated nodes, notes on nodes."""
    nodes = getattr(c, "nodes", {})
    kinds = getattr(c, "node_kind", {})
    ids = list(nodes)
    warns = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = nodes[ids[i]], nodes[ids[j]]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 2 and oy > 2:
                warns.append("OVERLAP: %s and %s overlap by %dx%d px - move one of them" % (ids[i], ids[j], ox, oy))
    for (a, b, pts) in getattr(c, "edges", []):
        for nid, r in nodes.items():
            if nid in (a, b):
                continue
            hit = False
            for k in range(len(pts) - 1):
                f = _seg_ellipse if kinds.get(nid) == "ellipse" else _seg_rect
                if f(pts[k], pts[k + 1], r):
                    hit = True
                    break
            if hit:
                warns.append("EDGE: connector %s -> %s runs through node %s - move nodes or use from_side/to_side/via" % (a, b, nid))
    for nb_id, nb in getattr(c, "note_boxes", {}).items():
        for nid, r in nodes.items():
            ox = min(nb[2], r[2]) - max(nb[0], r[0])
            oy = min(nb[3], r[3]) - max(nb[1], r[1])
            if ox > 2 and oy > 2:
                warns.append("NOTE: note %s overlaps node %s" % (nb_id, nid))
    from vp.quality import diagnostics
    review=diagnostics(c)
    return warns+review['errors']+review['warnings']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out", help="output path without extension")
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--svg", action="store_true")
    ap.add_argument("--scale", type=float, default=2)
    ap.add_argument('--strict',action='store_true',help='return nonzero for hard layout errors')
    ap.add_argument('--quality-json',help='write measured errors, advisories and counts')
    ap.add_argument('--resolved-spec',help='save the selected positions for reproducible editing')
    ap.add_argument('--relayout',action='store_true',help='explicitly discard old positioning/routing constraints')
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    if a.relayout: spec=relayout(spec)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)),exist_ok=True)
    c = build(spec)
    issues=lint(c)
    for w in issues:
        print("WARNING:", w, file=sys.stderr)
    from vp.quality import diagnostics
    review=diagnostics(c)
    review['layout_candidates']=getattr(c,'layout_candidates',[])
    review['line_jump_count']=getattr(c,'line_jump_count',0)
    review['errors']=[w for w in issues if not w.startswith(('CROSSING:','SHARED:'))]
    if a.quality_json:
        with open(a.quality_json,'w',encoding='utf-8') as f: json.dump(review,f,ensure_ascii=False,indent=2)
    if a.resolved_spec:
        resolved=clean_resolved(c.resolved_spec)
        resolved['layout']='manual'
        with open(a.resolved_spec,'w',encoding='utf-8') as f: json.dump(resolved,f,ensure_ascii=False,indent=2)
    both = not (a.png or a.svg)
    if a.svg or both:
        with open(a.out + ".svg", "w", encoding="utf-8") as f:
            f.write(c.to_svg())
        print("wrote", a.out + ".svg")
    if a.png or both:
        try:
            c.to_png(a.out + ".png", scale=a.scale)
            print("wrote", a.out + ".png")
        except ImportError:
            print("Pillow not installed: skipped PNG (pip install pillow)", file=sys.stderr)
    if a.strict and review['errors']: return 2
    return 0


def clean_resolved(value):
    if isinstance(value,dict):
        hinted=('from_side','to_side','from_t','to_t') if value.get('_hinted') else ()
        return {k:clean_resolved(v) for k,v in value.items() if not k.startswith('_') and k not in hinted}
    if isinstance(value,(list,tuple)): return [clean_resolved(v) for v in value]
    return value


def relayout(spec):
    """Explicit caller request: discard geometry only, preserving every semantic field."""
    spec=copy.deepcopy(spec);spec['layout']='auto'
    def walk(nodes):
        for n in nodes:
            n.pop('at',None)
            if n.get('children') or n.get('regions'): n.pop('size',None)
            walk(n.get('children',[]))
            for region in n.get('regions',[]): walk(region)
    for key in ('classes','tables','nodes','states','packages','actors','usecases'): walk(spec.get(key,[]))
    for key in ('relations','links','edges','transitions'):
        for e in spec.get(key,[]):
            for field in ('route','from_side','to_side','from_t','to_t'): e.pop(field,None)
            if isinstance(e.get('via'),list): e.pop('via')
    if spec.get('system'):spec['system'].pop('box',None)
    for system in spec.get('systems',[]):system.pop('box',None)
    return spec


if __name__ == "__main__":
    sys.exit(main())
