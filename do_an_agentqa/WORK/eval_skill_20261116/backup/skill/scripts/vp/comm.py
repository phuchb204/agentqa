"""Communication diagrams: one physical link per pair, individually placed messages."""
import math
import re
from .canvas import text_width
from .geom import Box
from .routing import route_all
from .labels import edge_label
from .style import BLACK, FS, actor, robustness, solid_arrow_glyph, log_edge


def _box(n,O):
    cx,cy=n['at']; kind=n.get('kind','boundary')
    if kind=='actor': return Box(cx,cy-2,30,56)
    return Box(cx-7 if kind=='boundary' else cx,cy,62 if kind=='boundary' else 40,36)


def render(spec,c,O):
    nodes={n['id']:n for n in spec['nodes']}
    c.node_count=len(nodes)
    boxes={i:_box(n,O) for i,n in nodes.items()}
    c.nodes={i:(b.x1,b.y1,b.x2,b.y2) for i,b in boxes.items()}
    routing_boxes=dict(boxes)
    for i,n in nodes.items():
        cx,cy=n['at'];kind=n.get('kind','boundary')
        label=Box(cx-(7 if kind=='boundary' else 0),cy+(40 if kind=='actor' else 33),text_width(O.nm(n['name']),FS)+6,FS+4)
        routing_boxes['@label:'+i]=label
        c.nodes['@label:'+i]=(label.x1,label.y1,label.x2,label.y2)
    groups={}
    for link in spec.get('links',[]):
        a,b=link['a'],link['b']; key=tuple(sorted((a,b)))
        if key not in groups: groups[key]={'from':a,'to':b,'messages':[]}
        group=groups[key]
        for m in link.get('messages',[]):
            item=dict(m)
            forward=m.get('dir','fwd')=='fwd'
            item['_forward']=forward if a==group['from'] else not forward
            group['messages'].append(item)
        for option in ('from_side','to_side','from_t','to_t','via','route'):
            if option in link and a==group['from']: group[option]=link[option]
    relations=list(groups.values())
    routes=route_all(routing_boxes,relations,default=spec.get('routing','orthogonal' if len(nodes)>4 else 'straight'))
    c._planned_edges=[(r['from'],r['to'],pts) for r,pts in zip(relations,routes)]
    for r,pts in zip(relations,routes):
        a,b=r['from'],r['to']
        c.polyline(pts,BLACK,1); log_edge(c,a,b,pts)
        def number(m):
            match=re.match(r'\s*(\d+)',m['text'])
            return int(match[1]) if match else 10**9
        messages=sorted(r['messages'],key=number)
        for index,m in enumerate(messages):
            fraction=m.get('t',(index+1)/(len(messages)+1))
            text=O.tx(m['text'])
            x,y=edge_label(c,pts,text,FS,t=fraction,margin_left=16)
            p,q=min(zip(pts,pts[1:]),key=lambda pq:abs((x-pq[0][0])*(pq[1][1]-pq[0][1])-(y-pq[0][1])*(pq[1][0]-pq[0][0]))/(math.dist(*pq) or 1))
            angle=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))+(0 if m['_forward'] else 180)
            solid_arrow_glyph(c,x-text_width(text,FS)/2-10,y,angle,size=8)
    for i,n in nodes.items():
        cx,cy=n['at']; kind=n.get('kind','boundary')
        if kind=='actor': actor(c,cx,cy,O.nm(n['name']))
        else: robustness(c,kind,cx,cy,O.nm(n['name']))
