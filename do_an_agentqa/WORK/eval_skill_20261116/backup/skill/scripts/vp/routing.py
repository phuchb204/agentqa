"""Deterministic obstacle-aware Manhattan routing, shared by box-based renderers.

Explicit sides/waypoints are constraints. Generated layout hints are preferences.
Node interiors are hard obstacles; crossings, coincident/nearby runs, bends and
length are costs. No external graph-layout runtime is required.
"""
from collections import defaultdict
from heapq import heappop, heappush
import math

from .geom import Box, straight, simplify, _facing
from .style import MARKER_SIZES

VECTORS = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}
PAD, STUB = 10, 28
EPS = 1e-6


def marker_guards(edge, points):
    """Soft exclusion zones: a crossing must not obscure a UML endpoint symbol."""
    kind=edge.get('type','assoc')
    markers=[]
    if kind in ('aggregation','composition'):
        markers.append((points[0],points[1],'diamond'))
    if kind in ('generalize','generalization','inherit','realization'):
        markers.append((points[-1],points[-2],'hollow'))
    elif kind in ('dependency','navigable','include','extend'):
        markers.append((points[-1],points[-2],'open'))
    guards=[]
    for tip,previous,marker in markers:
        length=math.dist(tip,previous)
        if length<EPS:continue
        ux,uy=(previous[0]-tip[0])/length,(previous[1]-tip[1])/length
        extent,half=MARKER_SIZES[marker]
        base=(tip[0]+ux*extent,tip[1]+uy*extent)
        guards.append((min(tip[0],base[0])-abs(uy)*half-6,
                       min(tip[1],base[1])-abs(ux)*half-6,
                       max(tip[0],base[0])+abs(uy)*half+6,
                       max(tip[1],base[1])+abs(ux)*half+6))
    return guards


def segment_hits(p, q, r):
    """Segment crosses open rectangle interior (boundary contact is allowed)."""
    x1,y1,x2,y2 = r
    dx,dy = q[0]-p[0], q[1]-p[1]
    lo,hi = 0.,1.
    for value,delta,mn,mx in ((p[0],dx,x1+EPS,x2-EPS),(p[1],dy,y1+EPS,y2-EPS)):
        if abs(delta)<EPS:
            if not mn<value<mx: return False
        else:
            a,b = sorted(((mn-value)/delta,(mx-value)/delta))
            lo,hi = max(lo,a),min(hi,b)
            if lo>hi: return False
    return hi>=lo


def hits_shape(p,q,box):
    if box.kind!='ellipse':return segment_hits(p,q,(box.x1,box.y1,box.x2,box.y2))
    x,y=(p[0]-box.cx)/(box.w/2),(p[1]-box.cy)/(box.h/2)
    dx,dy=(q[0]-p[0])/(box.w/2),(q[1]-p[1])/(box.h/2)
    squared=dx*dx+dy*dy
    t=max(0,min(1,-(x*dx+y*dy)/squared)) if squared else 0
    return (x+t*dx)**2+(y+t*dy)**2<1-1e-6


def interactions(p,q,r,s):
    """Cross/contact and shared/too-close length, including oblique UC associations."""
    if (abs(p[0]-q[0])>EPS and abs(p[1]-q[1])>EPS) or (abs(r[0]-s[0])>EPS and abs(r[1]-s[1])>EPS):
        u=(q[0]-p[0],q[1]-p[1]);v=(s[0]-r[0],s[1]-r[1]);w=(r[0]-p[0],r[1]-p[1])
        cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
        determinant=cross(u,v)
        if abs(determinant)>EPS:
            t,z=cross(w,v)/determinant,cross(w,u)/determinant
            return int(-EPS<=t<=1+EPS and -EPS<=z<=1+EPS),0
        length=math.hypot(*u)
        if length<EPS or abs(cross(u,w))>EPS:return 0,0
        project=lambda x:((x[0]-p[0])*u[0]+(x[1]-p[1])*u[1])/length
        lo,hi=sorted((project(r),project(s)))
        return 0,max(0,min(length,hi)-max(0,lo))
    ph,qh = abs(p[1]-q[1])<EPS, abs(r[1]-s[1])<EPS
    if ph != qh:
        h1,h2,v1,v2 = (p,q,r,s) if ph else (r,s,p,q)
        crossed = min(h1[0],h2[0])-EPS <= v1[0] <= max(h1[0],h2[0])+EPS and min(v1[1],v2[1])-EPS <= h1[1] <= max(v1[1],v2[1])+EPS
        return int(crossed),0
    axis=0 if ph else 1
    distance=abs(p[1-axis]-r[1-axis])
    shared=max(0,min(max(p[axis],q[axis]),max(r[axis],s[axis]))-max(min(p[axis],q[axis]),min(r[axis],s[axis])))
    if distance<EPS: return 0,shared
    return 0,shared*.12*(1-distance/10) if distance<10 else 0


class Router:
    def __init__(self, boxes):
        self.boxes=boxes
        self.obstacles={k:(b.x1-PAD,b.y1-PAD,b.x2+PAD,b.y2+PAD) for k,b in boxes.items() if not getattr(b,'container',False)}
        self.segments=[]
        self.guards=[]
        self.deep_search=False
        self._penalties={}
        self._visibility={}
        self.xs=set(); self.ys=set()
        for b in boxes.values():
            self.xs.update((b.x1-28,b.x2+28))
            self.ys.update((b.y1-28,b.y2+28))
        # Mid-gutters are shared coordinates, not per-edge arbitrary percentages.
        for coords in (self.xs,self.ys):
            ordered=sorted(coords)
            coords.update((x+y)/2 for x,y in zip(ordered,ordered[1:]) if y-x>=24)

    def _penalty(self,p,q):
        key=tuple(sorted((p,q)))
        if key in self._penalties: return self._penalties[key]
        value=0
        for r,s in self.segments:
            crossing,shared=interactions(p,q,r,s)
            value+=crossing*1800+shared*70
        value+=8000*sum(segment_hits(p,q,guard) for guard in self.guards)
        self._penalties[key]=value
        return value

    def _score(self,points):
        return sum(math.dist(p,q)+self._penalty(p,q) for p,q in zip(points,points[1:]))+32*max(0,len(points)-2)

    def route_score(self,points,edge):
        # Check both ways: a new edge can hit an old marker, or place its own
        # marker across an old edge. Mid-path scores do not create markers.
        return self._score(points)+8000*sum(segment_hits(p,q,guard)
            for guard in marker_guards(edge,points) for p,q in self.segments)

    def _clear(self,points,obstacles):
        return all(not segment_hits(p,q,r) for p,q in zip(points,points[1:]) for r in obstacles)

    def _path(self,start,end,extra=()):
        obstacles=list(self.obstacles.values())+list(extra)
        sx,sy=start; tx,ty=end
        candidates=[]
        if abs(sx-tx)<EPS or abs(sy-ty)<EPS: candidates.append([start,end])
        candidates.extend(([start,(sx,ty),end],[start,(tx,sy),end]))
        for x in sorted(self.xs|{(sx+tx)/2}):
            candidates.append([start,(x,sy),(x,ty),end])
        for y in sorted(self.ys|{(sy+ty)/2}):
            candidates.append([start,(sx,y),(tx,y),end])
        best=None
        for candidate in candidates:
            candidate=simplify(candidate)
            if self._clear(candidate,obstacles):
                score=self._score(candidate)
                if best is None or score<best[0]: best=score,candidate
        if best is not None and (not self.deep_search or best[0]<abs(sx-tx)+abs(sy-ty)+400):
            return best[1]
        # Visibility-grid A*: fallback for paths requiring several turns.
        xs=sorted(self.xs|{sx,tx}); ys=sorted(self.ys|{sy,ty})
        origin=(xs.index(sx),ys.index(sy),0)
        target=(xs.index(tx),ys.index(ty))
        queue=[(0,0,origin)]; costs={origin:0}; prev={}; serial=0
        clear_cache=self._visibility
        final=None
        while queue:
            estimate,cost,state=heappop(queue)
            if best is not None and estimate>=best[0]: break
            if cost>costs[state]+EPS: continue
            ix,iy,direction=state
            if (ix,iy)==target:
                final=state; break
            p=(xs[ix],ys[iy])
            for dx,dy,axis in ((1,0,1),(-1,0,1),(0,1,2),(0,-1,2)):
                jx,jy=ix+dx,iy+dy
                if not (0<=jx<len(xs) and 0<=jy<len(ys)): continue
                q=(xs[jx],ys[jy]); key=tuple(sorted((p,q)))
                if key not in clear_cache: clear_cache[key]=self._clear([p,q],obstacles)
                if not clear_cache[key]: continue
                nxt=(jx,jy,axis)
                new=cost+math.dist(p,q)+self._penalty(p,q)+(32 if direction and direction!=axis else 0)
                if new+EPS<costs.get(nxt,float('inf')):
                    costs[nxt]=new; prev[nxt]=state; serial+=1
                    heuristic=abs(q[0]-tx)+abs(q[1]-ty)
                    heappush(queue,(new+heuristic,new,nxt))
        if final is None and best is not None: return best[1]
        if final is None:
            raise ValueError("No free orthogonal route; move overlapping nodes or invalid via points")
        points=[]
        while True:
            points.append((xs[final[0]],ys[final[1]]))
            if final==origin: break
            final=prev[final]
        return simplify(reversed(points))

    def route(self,a,b,fs,ts,ft=.5,tt=.5,via=None):
        A,B=self.boxes[a],self.boxes[b]
        p,q=A.side_point(fs,ft),B.side_point(ts,tt)
        uv,vv=VECTORS[fs],VECTORS[ts]
        if (abs(p[0]-q[0])<EPS or abs(p[1]-q[1])<EPS) and (q[0]-p[0])*uv[0]+(q[1]-p[1])*uv[1]>0 and (p[0]-q[0])*vv[0]+(p[1]-q[1])*vv[1]>0:
            if self._clear([p,q],[r for nid,r in self.obstacles.items() if nid not in (a,b)]):
                return [p,q]
        def stub(point,vector,node):
            for length in (STUB,18,12):
                tip=(point[0]+vector[0]*length,point[1]+vector[1]*length)
                if all(not segment_hits(point,tip,r) for nid,r in self.obstacles.items() if nid!=node):
                    return tip
            return None
        start=stub(p,uv,a);end=stub(q,vv,b)
        if start is None or end is None: return None
        # Exit stubs must not pass through a different box.
        for nid,r in self.obstacles.items():
            if nid!=a and segment_hits(p,start,r): return None
            if nid!=b and segment_hits(q,end,r): return None
        points=[p,start]
        checkpoints=[tuple(v) for v in (via or [])]+[end]
        try:
            for checkpoint in checkpoints:
                if math.dist(points[-1],checkpoint)>EPS:
                    points.extend(self._path(points[-1],checkpoint)[1:])
        except ValueError:
            return None
        points.append(q)
        points=simplify(points,keep_turnbacks=bool(via))
        return points if len(points)>1 else None


def align_facing_ports(boxes,edges,choices,ports):
    """Use physical coordinates, rather than equal fractions of unequal boxes.

    Only adjust free ports on an exclusive facing interface. Branching fans,
    explicit waypoints/ports and curved outlines retain their allocated ports.
    Bidirectional chains share tracks across consecutive interfaces.
    """
    opposite={'top':'bottom','bottom':'top','left':'right','right':'left'}
    groups=defaultdict(list)
    for i,e in enumerate(edges):
        fs,ts,ft,tt,straight_mode=choices[i]
        if e['from']==e['to'] or straight_mode or fs!=opposite[ts]:continue
        if e.get('via') or (not e.get('_hinted') and any(k in e for k in ('from_t','to_t'))):continue
        if any(boxes[e[k]].kind!='rect' for k in ('from','to')):continue
        key=tuple(sorted(((e['from'],fs),(e['to'],ts))))
        groups[key].append(i)
    groups={key:ids for key,ids in groups.items()
            if all({p[0] for p in ports[endpoint]}==set(ids) for endpoint in key)}
    pending=set(groups)
    while pending:
        key=min(pending);pending.remove(key);cluster=[key]
        axis=0 if key[0][1] in ('top','bottom') else 1
        count=len(groups[key])
        if count>1:
            nodes={node for node,side in key}
            changed=True
            while changed:
                changed=False
                for other in sorted(pending):
                    other_axis=0 if other[0][1] in ('top','bottom') else 1
                    if other_axis==axis and len(groups[other])==count and nodes&{n for n,s in other}:
                        cluster.append(other);pending.remove(other)
                        nodes.update(n for n,s in other);changed=True
        def span(keys):
            bs=[boxes[n] for k in keys for n,s in k]
            return (max(b.x1 if axis==0 else b.y1 for b in bs),
                    min(b.x2 if axis==0 else b.y2 for b in bs))
        lo,hi=span(cluster)
        batches=[cluster] if hi-lo>=max(8,count*16) else [[k] for k in cluster]
        for batch in batches:
            lo,hi=span(batch)
            if hi-lo<max(8,count*16):continue
            for k in batch:
                # Forward travel takes the first track, return travel the next.
                def direction(i):
                    a,b=boxes[edges[i]['from']],boxes[edges[i]['to']]
                    return (0 if (b.cy>a.cy if axis==0 else b.cx>a.cx) else 1,i)
                for rank,i in enumerate(sorted(groups[k],key=direction)):
                    coord=lo+(hi-lo)*(.14+.72*(rank+.5)/count)
                    for field,slot in (('from',2),('to',3)):
                        b=boxes[edges[i][field]]
                        choices[i][slot]=(coord-(b.x1 if axis==0 else b.y1))/(b.w if axis==0 else b.h)


def route_all(boxes,edges,default="orthogonal",order='short'):
    """Return one polyline per relation, preserving input ordering and constraints."""
    router=Router(boxes)
    choices=[]; ports=defaultdict(list)
    for i,e in enumerate(edges):
        a,b=e['from'],e['to']; A,B=boxes[a],boxes[b]
        hinted=e.get('_hinted',False)
        straight_mode=e.get('route',default)=='straight' and not e.get('via') and not e.get('from_side') and not e.get('to_side')
        if straight_mode and 'route' not in e:
            p,q=straight(A,B)
            if any(hits_shape(p,q,box) for nid,box in boxes.items() if nid not in (a,b) and not getattr(box,'container',False)):
                straight_mode=False
        fs=e.get('from_side') if not hinted else None
        ts=e.get('to_side') if not hinted else None
        if not fs: fs=_facing(A,B)
        if not ts: ts=_facing(B,A)
        if not hinted and e.get('via'):
            fs=e.get('from_side') or _facing(A,Box(*e['via'][0],0,0))
            ts=e.get('to_side') or _facing(B,Box(*e['via'][-1],0,0))
        choices.append([fs,ts,.5,.5,straight_mode])
        if not straight_mode:
            ports[(a,fs)].append((i,2,B.cy if fs in ('left','right') else B.cx))
            ports[(b,ts)].append((i,3,A.cy if ts in ('left','right') else A.cx))
    for (node,side),lst in ports.items():
        lst.sort(key=lambda item:(item[2],item[0]))
        for rank,(i,k,_) in enumerate(lst):
            e=edges[i]; key='from_t' if k==2 else 'to_t'
            if key in e and not e.get('_hinted'):
                choices[i][k]=e[key]
            elif len(lst)>1:
                choices[i][k]=.14+.72*(rank+.5)/len(lst)
    align_facing_ports(boxes,edges,choices,ports)
    result=[None]*len(edges)
    families=defaultdict(list)
    for i,e in enumerate(edges):
        manual=any(k in e for k in ('via','from_side','to_side','from_t','to_t')) and not e.get('_hinted')
        labelled=any(e.get(k) is not None for k in ('from_mult','to_mult','from_role','to_role','label'))
        if e.get('type') in ('generalize','generalization','inherit','realization') and not manual and not labelled and e.get('route')!='straight':
            families[(e['to'],'realization' if e.get('type')=='realization' else 'generalization')].append(i)
    for (parent,family_type),indices in families.items():
        if len(indices)<2: continue
        P=boxes[parent]; children=[boxes[edges[i]['from']] for i in indices]
        actors=getattr(P,'actor',False) and all(getattr(b,'actor',False) for b in children)
        column=max(b.cx for b in children+[P])-min(b.cx for b in children+[P])<max(b.w for b in children+[P])*.5
        if not actors and not column and min(b.y1 for b in children)-P.y2<65: continue
        y=P.y1-24 if actors else (P.y2+min(b.y1 for b in children))/2
        left=min(b.x1 for b in children+[P])-32
        right=max(b.x2 for b in children+[P])+32
        trunk=[]
        for i in indices:
            child=edges[i]['from']; B=boxes[child]
            if actors:
                side='left' if B.cx<P.cx else 'right';x=left if side=='left' else right
                p=B.side_point(side,.25)
                pts=simplify([p,(x,p[1]),(x,y),(P.cx,y),P.side_point('top')])
            elif column:
                p=B.side_point('right');q=P.side_point('right')
                pts=simplify([p,(right,p[1]),(right,q[1]),q])
            else:
                pts=simplify([B.side_point('top'),(B.cx,y),(P.cx,y),P.side_point('bottom')])
            obstacles=[r for nid,r in router.obstacles.items() if nid not in (child,parent)]
            if not router._clear(pts,obstacles): break
            trunk.append((i,pts))
        if len(trunk)==len(indices):
            for i,pts in trunk:
                result[i]=pts;edges[i]['_shared_trunk']=parent+':'+family_type
                router.segments.extend(zip(pts,pts[1:]))
                router.guards.extend(marker_guards(edges[i],pts))
                router._penalties.clear()
    # Route the local relations first so long edges can navigate around them.
    order_sign=-1 if order=='long' else 1
    ordered=sorted(range(len(edges)),key=lambda i:(not bool(edges[i].get('via') or choices[i][4]),order_sign*math.dist((boxes[edges[i]['from']].cx,boxes[edges[i]['from']].cy),(boxes[edges[i]['to']].cx,boxes[edges[i]['to']].cy)),i))
    for i in ordered:
        if result[i] is not None: continue
        e=edges[i]; a,b=e['from'],e['to']; fs,ts,ft,tt,is_straight=choices[i]
        score=lambda pts:router.route_score(pts,e)
        if a==b:
            pinned=not e.get('_hinted')
            from_sides=[e['from_side']] if pinned and e.get('from_side') else list(VECTORS)
            loops=[router.route(a,b,side,e.get('to_side',side),e.get('from_t',.2),e.get('to_t',.8),e.get('via')) for side in from_sides]
            loops=[p for p in loops if p is not None]
            if not loops: raise ValueError('No free self-loop for '+str(a))
            points=min(loops,key=score)
        elif is_straight:
            points=straight(boxes[a],boxes[b])
        else:
            points=router.route(a,b,fs,ts,ft,tt,e.get('via'))
            direct=math.dist((boxes[a].cx,boxes[a].cy),(boxes[b].cx,boxes[b].cy))
            if points is None or score(points)>direct*1.5+160:
                # A non-pinned side may be blocked by a neighbouring node.
                candidates=[]
                for f in (list(VECTORS) if not e.get('from_side') or e.get('_hinted') else [fs]):
                    for t in (list(VECTORS) if not e.get('to_side') or e.get('_hinted') else [ts]):
                        p=router.route(a,b,f,t,ft,tt,e.get('via'))
                        if p: candidates.append((p,f,t))
                if points: candidates.append((points,fs,ts))
                if not candidates:
                    raise ValueError("Cannot route %s -> %s with its pinned sides/via; move nodes or fix the constraints"%(a,b))
                points,fs,ts=min(candidates,key=lambda candidate:score(candidate[0]))
            if points and score(points)>direct*1.5+400:
                router.deep_search=True
                alternative=router.route(a,b,fs,ts,ft,tt,e.get('via'))
                router.deep_search=False
                if alternative and score(alternative)<score(points): points=alternative
        result[i]=points
        router.segments.extend(zip(points,points[1:]))
        router.guards.extend(marker_guards(e,points))
        router._penalties.clear()
    # Rip up congested early routes once later routes are known. Greedy routing
    # alone cannot improve a short edge that traps a much longer edge later.
    for _ in range(2):
        changed=False
        for i in ordered:
            e=edges[i];a,b=e['from'],e['to']
            if e.get('_shared_trunk') or choices[i][4] or a==b: continue
            router.segments=[segment for j,pts in enumerate(result) if j!=i for segment in zip(pts,pts[1:])]
            router.guards=[guard for j,pts in enumerate(result) if j!=i for guard in marker_guards(edges[j],pts)]
            router._penalties.clear()
            score=lambda pts:router.route_score(pts,e)
            old=result[i];old_score=score(old)
            length=sum(math.dist(p,q) for p,q in zip(old,old[1:]))
            if old_score-length-32*max(0,len(old)-2)<400: continue
            fs,ts,ft,tt,_=choices[i]
            from_sides=[fs] if e.get('from_side') and not e.get('_hinted') else list(VECTORS)
            to_sides=[ts] if e.get('to_side') and not e.get('_hinted') else list(VECTORS)
            best=(old_score,old,None,None,ft,tt)
            offsets=[(ft,tt)]
            if not any(k in e for k in ('from_t','to_t','via')) or e.get('_hinted'):
                offsets.extend(((.25,.25),(.75,.75)))
            for f in from_sides:
                for t in to_sides:
                    for fport,tport in offsets:
                        pts=router.route(a,b,f,t,fport,tport,e.get('via'))
                        if pts is not None:
                            candidate_score=score(pts)
                            if candidate_score<best[0]-EPS: best=(candidate_score,pts,f,t,fport,tport)
            if best[0]<old_score-EPS:
                result[i]=best[1];changed=True
        if not changed: break
    return result
