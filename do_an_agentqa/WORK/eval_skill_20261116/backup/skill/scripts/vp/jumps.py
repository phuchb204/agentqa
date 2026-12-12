"""VP gap-style line jumps at isolated crossings; geometry diagnostics stay intact.

https://www.visual-paradigm.com/support/documents/vpuserguide/1283/33/6322_settinglinej.html
"""
import math
from .quality import _cross
from .style import BLACK


def render_line_jumps(c,mode='gap'):
    if mode not in ('off','gap'): raise ValueError('line_jumps must be off or gap')
    c.line_jump_count=0
    if mode=='off': return
    edges=getattr(c,'edges',[]);shared=getattr(c,'shared_paths',{})
    seen=set()
    for i,(a,b,pts) in enumerate(edges):
        for x,y,other in edges[i+1:]:
            if shared.get((a,b)) and shared.get((a,b))==shared.get((x,y)):continue
            common=[p for p in (pts[0],pts[-1]) for q in (other[0],other[-1]) if math.dist(p,q)<1e-5] if {a,b}&{x,y} else []
            for p,q in zip(pts,pts[1:]):
                for r,s in zip(other,other[1:]):
                    hit=_cross(p,q,r,s)
                    if hit is None or any(math.dist(hit,end)<1e-5 for end in common):continue
                    key=(round(hit[0],4),round(hit[1],4))
                    if key in seen:continue
                    # Jumps are only for two interior segments, never markers or junctions.
                    if min(math.dist(hit,end) for end in (p,q,r,s))<7:continue
                    # The 4 px eraser must not touch any marker, even one on a
                    # third edge. Endpoint distance alone misses long diamonds.
                    if any(left-5<hit[0]<right+5 and top-5<hit[1]<bottom+5
                           for left,top,right,bottom in getattr(c,'marker_boxes',[])):continue
                    if any(left-6<hit[0]<right+6 and top-6<hit[1]<bottom+6 for left,top,right,bottom in list(getattr(c,'nodes',{}).values())+list(getattr(c,'note_boxes',{}).values())):continue
                    background=c.bg
                    for op in c.ops:
                        if op[0]=='rect':
                            _,xx,yy,w,h,fill=op[:6]
                            if fill!='none' and xx<hit[0]<xx+w and yy<hit[1]<yy+h:background=fill
                    # Preserve the horizontal connector; gap the vertical connector.
                    u,v=(p,q) if abs(p[1]-q[1])<1e-6 else (r,s)
                    length=math.dist(u,v)
                    if length<1e-6:continue
                    dx,dy=(v[0]-u[0])/length,(v[1]-u[1])/length
                    stroke,weight,dash=BLACK,1,None
                    for op in c.ops:
                        if op[0]!='poly':continue
                        for aa,bb in zip(op[1],op[1][1:]):
                            cross=(bb[0]-aa[0])*(hit[1]-aa[1])-(bb[1]-aa[1])*(hit[0]-aa[0])
                            aligned=abs((bb[0]-aa[0])*dy-(bb[1]-aa[1])*dx)<1e-5
                            if abs(cross)<1e-5 and aligned and min(aa[0],bb[0])-1e-5<=hit[0]<=max(aa[0],bb[0])+1e-5 and min(aa[1],bb[1])-1e-5<=hit[1]<=max(aa[1],bb[1])+1e-5:
                                stroke,weight,dash=op[2:5]
                    c.ellipse(hit[0],hit[1],4,4,background,background,0)
                    c.polyline([(hit[0]-dx*6,hit[1]-dy*6),(hit[0]+dx*6,hit[1]+dy*6)],stroke,weight,dash)
                    c.line_jump_count+=1;seen.add(key)
