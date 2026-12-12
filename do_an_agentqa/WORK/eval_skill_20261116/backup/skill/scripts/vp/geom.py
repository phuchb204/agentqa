"""Geometry: shape registry, edge clipping, orthogonal routing."""
import math


class Box:
    """Axis-aligned node. kind: 'rect' | 'ellipse'. (cx,cy,w,h)."""

    def __init__(self, cx, cy, w, h, kind="rect"):
        self.cx, self.cy, self.w, self.h, self.kind = cx, cy, w, h, kind

    @property
    def x1(self): return self.cx - self.w / 2
    @property
    def x2(self): return self.cx + self.w / 2
    @property
    def y1(self): return self.cy - self.h / 2
    @property
    def y2(self): return self.cy + self.h / 2

    def edge_toward(self, tx, ty):
        """Point on this shape's outline in the direction of (tx,ty), measured from centre."""
        dx, dy = tx - self.cx, ty - self.cy
        if dx == 0 and dy == 0:
            return self.cx, self.cy
        if self.kind == "ellipse":
            rx, ry = self.w / 2, self.h / 2
            t = 1.0 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
            return self.cx + dx * t, self.cy + dy * t
        sx = (self.w / 2) / abs(dx) if dx else float("inf")
        sy = (self.h / 2) / abs(dy) if dy else float("inf")
        s = min(sx, sy)
        return self.cx + dx * s, self.cy + dy * s

    def side_point(self, side, t=0.5):
        if side not in ('left','right','top','bottom'):
            raise ValueError('unknown connector side: '+str(side))
        if not 0 <= t <= 1:
            raise ValueError("port position must be between 0 and 1")
        if self.kind == "ellipse":
            if side in ("left", "right"):
                y = self.y1 + self.h * t
                dx = self.w / 2 * math.sqrt(max(0, 1 - (2*t-1)**2))
                return (self.cx + (-dx if side == "left" else dx), y)
            x = self.x1 + self.w * t
            dy = self.h / 2 * math.sqrt(max(0, 1 - (2*t-1)**2))
            return (x, self.cy + (-dy if side == "top" else dy))
        if side == "left":   return (self.x1, self.y1 + self.h * t)
        if side == "right":  return (self.x2, self.y1 + self.h * t)
        if side == "top":    return (self.x1 + self.w * t, self.y1)
        return (self.x1 + self.w * t, self.y2)


def straight(a, b):
    """Centre-to-centre line clipped at both outlines."""
    p1 = a.edge_toward(b.cx, b.cy)
    p2 = b.edge_toward(a.cx, a.cy)
    return [p1, p2]


def _overlap(a1, a2, b1, b2):
    return min(a2, b2) - max(a1, b1)


def ortho(a, b, from_side=None, to_side=None, from_t=0.5, to_t=0.5, via=None, min_overlap=18, detour=40, gutter=None, mid=0.5):
    """Orthogonal (right-angle) route between two rect boxes, VP style.

    Auto mode: straight vertical/horizontal when the boxes overlap on an axis, else an L shape.
    Explicit sides give H-V-H / V-H-V / L routes. `via` = list of extra points (forced polyline)."""
    if via:
        fs = from_side or _facing(a, Box(*via[0], 0, 0))
        ts = to_side or _facing(b, Box(*via[-1], 0, 0))
        p1, p2 = a.side_point(fs, from_t), b.side_point(ts, to_t)
        points = [p1] + [tuple(v) for v in via] + [p2]
        out = [p1]
        for i, q in enumerate(points[1:]):
            p = out[-1]
            if abs(p[0]-q[0]) > 1e-7 and abs(p[1]-q[1]) > 1e-7:
                # First/last legs must leave/enter perpendicular to the requested side.
                horizontal = fs in ("left", "right") if i == 0 else ts in ("top", "bottom") if i == len(points)-2 else True
                out.append((q[0], p[1]) if horizontal else (p[0], q[1]))
            if q != out[-1]:
                out.append(q)
        return simplify(out,keep_turnbacks=True)
    if from_side or to_side:
        fs = from_side or _facing(a, b)
        ts = to_side or _facing(b, a)
        p1, p2 = a.side_point(fs, from_t), b.side_point(ts, to_t)
        horiz = lambda s: s in ("left", "right")
        if gutter is not None and fs != ts:                  # long edge: leave via the gap, run along a free gutter
            if not horiz(fs):
                y1 = p1[1] + (20 if fs == "bottom" else -20)
                y2 = p2[1] + (-20 if ts == "top" else 20)
                return [p1, (p1[0], y1), (gutter, y1), (gutter, y2), (p2[0], y2), p2]
            x1 = p1[0] + (20 if fs == "right" else -20)
            x2 = p2[0] + (-20 if ts == "left" else 20)
            return [p1, (x1, p1[1]), (x1, gutter), (x2, gutter), (x2, p2[1]), p2]
        if horiz(fs) and horiz(ts):
            if fs == ts:                                   # same side: detour outside
                mx = (max(p1[0], p2[0]) + detour) if fs == "right" else (min(p1[0], p2[0]) - detour)
                return [p1, (mx, p1[1]), (mx, p2[1]), p2]
            if abs(p1[1] - p2[1]) < 1:
                return [p1, p2]
            mx = p1[0] + (p2[0] - p1[0]) * mid
            return [p1, (mx, p1[1]), (mx, p2[1]), p2]
        if not horiz(fs) and not horiz(ts):
            if fs == ts:
                my = (max(p1[1], p2[1]) + detour) if fs == "bottom" else (min(p1[1], p2[1]) - detour)
                return [p1, (p1[0], my), (p2[0], my), p2]
            if abs(p1[0] - p2[0]) < 1:
                return [p1, p2]
            my = p1[1] + (p2[1] - p1[1]) * mid
            return [p1, (p1[0], my), (p2[0], my), p2]
        if horiz(fs):
            return [p1, (p2[0], p1[1]), p2]
        return [p1, (p1[0], p2[1]), p2]
    ox = _overlap(a.x1, a.x2, b.x1, b.x2)
    oy = _overlap(a.y1, a.y2, b.y1, b.y2)
    min_overlap = min(min_overlap, 0.8 * min(a.w, b.w, a.h, b.h) if min(a.w, b.w, a.h, b.h) < 25 else min_overlap)
    if ox >= min_overlap:
        x = (max(a.x1, b.x1) + min(a.x2, b.x2)) / 2
        if a.cy < b.cy:
            return [(x, a.y2), (x, b.y1)]
        return [(x, a.y1), (x, b.y2)]
    if oy >= min_overlap:
        y = (max(a.y1, b.y1) + min(a.y2, b.y2)) / 2
        if a.cx < b.cx:
            return [(a.x2, y), (b.x1, y)]
        return [(a.x1, y), (b.x2, y)]
    # L shape: leave A horizontally, enter B vertically
    p1 = (a.x2 if b.cx > a.cx else a.x1, a.cy)
    corner = (b.cx, a.cy)
    p2 = (b.cx, b.y1 if b.cy > a.cy else b.y2)
    return [p1, corner, p2]


def _facing(a, b):
    # Wide containers and long class boxes can overlap an axis even when their
    # centres are far apart. Prefer the actually facing boundaries in that case.
    if min(a.x2,b.x2)>=max(a.x1,b.x1):
        if b.y1>=a.y2:return 'bottom'
        if b.y2<=a.y1:return 'top'
    if min(a.y2,b.y2)>=max(a.y1,b.y1):
        if b.x1>=a.x2:return 'right'
        if b.x2<=a.x1:return 'left'
    dx, dy = b.cx - a.cx, b.cy - a.cy
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "bottom" if dy > 0 else "top"


def longest_segment(pts):
    best, bi = -1, 0
    for i in range(len(pts) - 1):
        L = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if L > best:
            best, bi = L, i
    return bi, pts[bi], pts[bi + 1]


def midpoint(p, q):
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)


def simplify(points,keep_turnbacks=False):
    """Remove redundant vertices; explicit waypoint routes can retain turnbacks."""
    out = []
    for p in points:
        p = tuple(p)
        if out and math.dist(out[-1], p) < 1e-7:
            continue
        while len(out) >= 2:
            a, b = out[-2:]
            u, v = (b[0]-a[0], b[1]-a[1]), (p[0]-b[0], p[1]-b[1])
            if abs(u[0]*v[1]-u[1]*v[0]) > 1e-7 or (keep_turnbacks and u[0]*v[0]+u[1]*v[1] < 0):
                break
            out.pop()
        if not out or math.dist(out[-1],p)>1e-7:
            out.append(p)
    return out
