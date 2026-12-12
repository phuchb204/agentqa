"""Đánh giá cùng 43 mô hình trước/sau, không sửa nguồn hoặc báo cáo chính."""
from pathlib import Path
import copy,hashlib,json,math,sys,time

ROOT=Path(__file__).resolve().parent
MODE=sys.argv[1]
SKILL=ROOT/'backup/skill' if MODE=='before' else Path(r'C:\Users\HoangPhuc\.config\opencode\skills\vp-uml-diagrams')
sys.path.insert(0,str(SKILL/'scripts'))
from vpdraw import build,lint,clean_resolved
from vp.quality import diagnostics

def semantics(x):
    geometry={'at','size','box','layout','layout_engine','routing_order','routing_simplify','gap','gap_layer','gap_node','cols','padding','margin','line_jumps',
              'via','route','from_side','to_side','from_t','to_t','x','y','w','h','side'}
    if isinstance(x,dict):return {k:semantics(v) for k,v in x.items() if k not in geometry and not k.startswith('_') and not (k=='id' and v=='_sys')}
    if isinstance(x,(tuple,list)):return [semantics(v) for v in x]
    return x

def prepare(name,s):
    s=copy.deepcopy(s)
    if name=='h3_1_usecase':
        # Old hand-pinned actor ports refer to label bounding boxes. Preserve
        # node placement and model; let the new physical anchors choose routes.
        for r in s['relations']:
            for k in ('via','route','from_side','to_side','from_t','to_t'):r.pop(k,None)
        actors={a['id']:a for a in s['actors']};ucs={u['id']:u for u in s['usecases']}
        for aid,uid in (('m','u2'),('b','u5')):actors[aid]['at'][1]=ucs[uid]['at'][1]+9
        for r in s['relations']:
            if r.get('type') in ('generalize','generalization'):
                a,b=actors[r['from']],actors[r['to']];x=min(a['at'][0],b['at'][0])-55
                r.update(from_side='left',to_side='left',via=[[x,a['at'][1]-9],[x,b['at'][1]-9]])
    return s

out=ROOT/MODE;out.mkdir(exist_ok=True)
rows={}
paths=sorted((ROOT/'backup/spec').glob('*.json'))
for p in paths:
    start=time.perf_counter();source=json.loads(p.read_text(encoding='utf-8'))
    spec=prepare(p.stem,source) if MODE=='after' else source
    try:
        c=build(spec);row=diagnostics(c)
        row['errors']=[x for x in lint(c) if not x.startswith(('CROSSING:','SHARED:'))]
        row['metrics']['turnbacks']=sum((q[0]-p[0])*(r[0]-q[0])+(q[1]-p[1])*(r[1]-q[1])<-1e-6
            and abs((q[0]-p[0])*(r[1]-q[1])-(q[1]-p[1])*(r[0]-q[0]))<1e-6
            for a,b,ps in c.edges for p,q,r in zip(ps,ps[1:],ps[2:]))
        row['line_jumps']=c.line_jump_count
        row['semantic_equal']=semantics(source)==semantics(c.resolved_spec)
        row['source_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
        row['edges']=c.edges
        if MODE=='after':
            saved=clean_resolved(c.resolved_spec);saved['layout']='manual'
            row['roundtrip_equal']=build(saved).to_svg()==c.to_svg()
            (out/(p.stem+'.layout.json')).write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding='utf-8')
            (out/(p.stem+'.json')).write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
            (out/(p.stem+'.svg')).write_text(c.to_svg(),encoding='utf-8');c.to_png(str(out/(p.stem+'.png')))
        (out/(p.stem+'.quality.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf-8')
    except Exception as e:row={'exception':repr(e)}
    row['seconds']=round(time.perf_counter()-start,2);rows[p.stem]=row
    (ROOT/(MODE+'-metrics.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(MODE,p.stem,json.dumps({k:row.get(k) for k in ('metrics','errors','exception','semantic_equal','roundtrip_equal')},ensure_ascii=True),flush=True)
assert len(rows)==43
if MODE=='after':
    bad={n:r for n,r in rows.items() if r.get('exception') or r.get('errors') or not r.get('semantic_equal')}
    print('PROBLEMS',json.dumps(bad,ensure_ascii=True),flush=True)
    sys.exit(bool(bad))
