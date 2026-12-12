"""Measured diagnostics independent of renderer placement heuristics."""
import math
from .labels import text_box
from .routing import segment_hits


def _cross(p,q,r,s):
    u=(q[0]-p[0],q[1]-p[1]);v=(s[0]-r[0],s[1]-r[1]);w=(r[0]-p[0],r[1]-p[1])
    determinant=u[0]*v[1]-u[1]*v[0]
    if abs(determinant)<1e-7: return None
    t=(w[0]*v[1]-w[1]*v[0])/determinant
    z=(w[0]*u[1]-w[1]*u[0])/determinant
    return (p[0]+t*u[0],p[1]+t*u[1]) if -1e-6<=t<=1+1e-6 and -1e-6<=z<=1+1e-6 else None


def _shared(p,q,r,s):
    u=(q[0]-p[0],q[1]-p[1]);v=(s[0]-r[0],s[1]-r[1]);w=(r[0]-p[0],r[1]-p[1])
    length=math.hypot(*u)
    if length<1e-7 or abs(u[0]*v[1]-u[1]*v[0])>1e-5 or abs(u[0]*w[1]-u[1]*w[0])>1e-5: return 0
    project=lambda x:((x[0]-p[0])*u[0]+(x[1]-p[1])*u[1])/length
    lo,hi=sorted((project(r),project(s)))
    return max(0,min(length,hi)-max(0,lo))


def diagnostics(c):
    errors=list(getattr(c,'layout_issues',[])); warnings=[]
    texts=[]
    for op in c.ops:
        if op[0]=='text':
            _,x,y,s,size,bold,italic,anchor,_=op
            texts.append((s,text_box(x,y,s,size,bold,italic,anchor)))
    collisions=0
    for i,(s,a) in enumerate(texts):
        for t,b in texts[i+1:]:
            if min(a[2],b[2])-max(a[0],b[0])>2 and min(a[3],b[3])-max(a[1],b[1])>2:
                collisions+=1;errors.append('TEXT: %r overlaps %r'%(s,t))
    edges=getattr(c,'edges',[]);crossings=0;overlaps=0
    for i,(a,b,pts) in enumerate(edges):
        for p,q in zip(pts,pts[1:]):
            if math.dist(p,q)<1e-6:errors.append('ZERO: degenerate connector segment %s -> %s'%(a,b))
            elif i in getattr(c,'orthogonal_edges',set()) and abs(p[0]-q[0])>1e-6 and abs(p[1]-q[1])>1e-6:
                errors.append('DIAGONAL: orthogonal connector %s -> %s has a diagonal segment'%(a,b))
    shared=getattr(c,'shared_paths',{})
    for i,(a,b,pts) in enumerate(edges):
        for x,y,other in edges[i+1:]:
            intentional=shared.get((a,b)) is not None and shared.get((a,b))==shared.get((x,y))
            common=[p for p in (pts[0],pts[-1]) for q in (other[0],other[-1]) if math.dist(p,q)<1e-5] if {a,b}&{x,y} else []
            hits=[hit for p,q in zip(pts,pts[1:]) for r,s in zip(other,other[1:]) if (hit:=_cross(p,q,r,s)) is not None and not any(math.dist(hit,c)<1e-5 for c in common)]
            if hits and not intentional:
                crossings+=1;warnings.append('CROSSING: %s -> %s crosses %s -> %s'%(a,b,x,y))
            if not intentional and any(_shared(p,q,r,s)>=6 for p,q in zip(pts,pts[1:]) for r,s in zip(other,other[1:])):
                overlaps+=1;warnings.append('SHARED: independent connectors %s -> %s and %s -> %s overlap'%(a,b,x,y))
    bends=0;straight_count=0
    for a,b,pts in edges:
        turns=0
        for p,q,r in zip(pts,pts[1:],pts[2:]):
            u=(q[0]-p[0],q[1]-p[1]);v=(r[0]-q[0],r[1]-q[1])
            turns+=int(abs(u[0]*v[1]-u[1]*v[0])>1e-6 or u[0]*v[0]+u[1]*v[1]<-1e-6)
        bends+=turns;straight_count+=int(len(pts)>=2 and turns==0)
    return {'errors':list(dict.fromkeys(errors)),'warnings':warnings,
            'metrics':{'nodes':getattr(c,'node_count',len(getattr(c,'nodes',{}))),'connectors':len(edges),'texts':len(texts),
                       'text_collisions':collisions,'crossing_pairs':crossings,'unintentional_overlap_pairs':overlaps,
                       'bends':bends,'straight_connectors':straight_count}}
