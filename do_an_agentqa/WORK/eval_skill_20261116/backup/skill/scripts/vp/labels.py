"""Place connector captions using measured text, node and connector obstacles."""
import math
from .canvas import text_width
from .routing import segment_hits


def text_box(x,y,s,size=11,bold=False,italic=False,anchor='middle'):
    w=text_width(s,size,bold,italic)
    x0=x if anchor=='start' else x-w if anchor=='end' else x-w/2
    return (x0,y-size*.52,x0+w,y+size*.52)


def overlap(a,b,pad=2):
    return min(a[2],b[2])+pad>max(a[0],b[0]) and min(a[3],b[3])+pad>max(a[1],b[1])


def place(c,s,candidates,size=11,bold=False,italic=False,anchor='middle',owner=None,margin_left=0):
    """Choose the first collision-free candidate; report failure rather than hide text."""
    reserved=getattr(c,'label_boxes',[])
    lines=getattr(c,'_planned_edges',getattr(c,'edges',[]))
    best=None
    for x,y in candidates:
        box=text_box(x,y,s,size,bold,italic,anchor)
        box=(box[0]-margin_left,box[1],box[2],box[3])
        cost=0
        cost+=sum(10000 for nid,r in getattr(c,'nodes',{}).items() if nid!=owner and overlap(box,r))
        cost+=sum(10000 for r in reserved if overlap(box,r))
        cost+=sum(1000 for _,_,pts in lines for p,q in zip(pts,pts[1:]) if segment_hits(p,q,box))
        if best is None or cost<best[0]: best=(cost,x,y,box)
        if cost==0: break
    if best is None: raise ValueError('caption needs at least one candidate')
    cost,x,y,box=best
    c.text(x,y,s,size,bold,italic,anchor)
    if not hasattr(c,'label_boxes'): c.label_boxes=[]
    c.label_boxes.append(box)
    if cost:
        if not hasattr(c,'layout_issues'): c.layout_issues=[]
        c.layout_issues.append('LABEL: cannot place %r without a collision; increase the adjacent gap'%s)
    return x,y


def edge_label(c,pts,s,size=11,preferred_side=-1,t=None,margin_left=0):
    segments=sorted(zip(pts,pts[1:]),key=lambda pq:-math.dist(*pq))
    candidates=[]; w=text_width(s,size)
    for p,q in segments:
        length=math.dist(p,q)
        if length<8: continue
        dx,dy=(q[0]-p[0])/length,(q[1]-p[1])/length
        nx,ny=-dy,dx
        if ny>0 or (abs(ny)<1e-7 and nx>0): nx,ny=-nx,-ny
        distance=9+abs(nx)*w/2+abs(ny)*size*.55
        for side in (1,-1):
            for fraction in ([t,.5,.25,.75,.12,.88] if t is not None else [.5,.3,.7,.15,.85]):
                mx,my=p[0]+dx*length*fraction,p[1]+dy*length*fraction
                candidates.append((mx+nx*distance*side,my+ny*distance*side))
    return place(c,s,candidates or [(pts[0][0],pts[0][1]-18)],size,margin_left=margin_left)


def end_label(c,p,q,s,size=11,preferred_side=1):
    length=math.dist(p,q) or 1
    ux,uy=(q[0]-p[0])/length,(q[1]-p[1])/length
    nx,ny=-uy,ux
    if ny>0 or (abs(ny)<1e-7 and nx>0): nx,ny=-nx,-ny
    w=text_width(s,size)
    norm=8+abs(nx)*w/2+abs(ny)*size*.55
    candidates=[]
    for side in (preferred_side,-preferred_side):
        for along in (18,30,42,54):
            along+=abs(ux)*w/2
            candidates.append((p[0]+ux*along+nx*side*norm,p[1]+uy*along+ny*side*norm))
    return place(c,s,candidates,size)
