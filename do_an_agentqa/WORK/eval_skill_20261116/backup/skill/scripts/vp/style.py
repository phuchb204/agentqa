"""Style tokens measured from real Visual Paradigm output + shared drawing helpers."""
import math
import unicodedata

BLUE = "#7ACFF5"      # UML shapes (use case, class, activity, package, robustness icons)
ORANGE = "#F5B67A"    # database / ERD tables
SEP = "#FFFFAE"       # pale-yellow row separators inside ERD tables
BLACK = "#000000"
WHITE = "#FFFFFF"
RED = "#C00000"       # the "U" (unique) badge in ERD
NOTE_FILL = "#FFFFCC" # UNVERIFIED: VP note colour (pale yellow) - change here if your VP differs

FS = 11               # default font size (VP UML diagrams are ~11px at 100%)
FS_SMALL = 10.5       # guard labels, package names
MARKER_SIZES = {'open': (10,4.5), 'filled': (12,5), 'hollow': (13,6.5),
                'diamond': (20,5.5), 'diamond_filled': (20,5.5)}


class Opts:
    """Naming options: ascii folding and per-student suffix (e.g. '678')."""

    def __init__(self, spec):
        o = spec.get("options", {}) if isinstance(spec, dict) else {}
        self.ascii = bool(o.get("ascii", False))
        self.suffix = str(o.get("suffix", ""))
        self.stereo = o.get("stereotype_style", "ascii")  # ascii => <<Include>>, guillemet => «include»

    def fold(self, s):
        if not self.ascii:
            return s
        s = s.replace("đ", "d").replace("Đ", "D")
        return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

    def nm(self, s):
        """Name of a node (actor/use case/class/table/participant): fold + suffix."""
        return self.fold(s) + self.suffix

    def tx(self, s):
        """Plain text (messages, guards, notes): fold only."""
        return self.fold(s)

    def stereotype(self, kind, cap=True):
        """cap=True => <<Include>> (as seen in the source documents); cap=False => <<interface>>."""
        if self.stereo == "ascii":
            return "<<%s>>" % (kind.capitalize() if cap else kind)
        return "\u00ab%s\u00bb" % kind.lower()


# ---------------------------------------------------------------- arrow heads
def _unit(frm, tip):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def finish_poly(c, pts, head=None, tail=None, dash=None, sw=1):
    """Draw polyline `pts` with optional end markers.

    head/tail kinds: open (V arrow), filled (solid triangle), hollow (generalization triangle),
    diamond, diamond_filled. Returns nothing; shortens the line so it meets the marker base.
    """
    pts = [tuple(p) for p in pts]
    if len(pts) < 2:
        return
    marks = []

    def prep(end_idx, prev_idx, kind):
        tip, prv = pts[end_idx], pts[prev_idx]
        ux, uy = _unit(prv, tip)
        nx, ny = -uy, ux
        if kind == "open":
            L, h = MARKER_SIZES[kind]
            marks.append(("poly", [(tip[0] - ux * L + nx * h, tip[1] - uy * L + ny * h), tip,
                                   (tip[0] - ux * L - nx * h, tip[1] - uy * L - ny * h)], None))
        elif kind in ("filled", "hollow"):
            L, h = MARKER_SIZES[kind]
            b = (tip[0] - ux * L, tip[1] - uy * L)
            marks.append(("tri", [tip, (b[0] + nx * h, b[1] + ny * h), (b[0] - nx * h, b[1] - ny * h)],
                          BLACK if kind == "filled" else WHITE))
            pts[end_idx] = b
        elif kind in ("diamond", "diamond_filled"):
            L, h = MARKER_SIZES[kind]
            m = (tip[0] - ux * L / 2, tip[1] - uy * L / 2)
            far = (tip[0] - ux * L, tip[1] - uy * L)
            marks.append(("tri", [tip, (m[0] + nx * h, m[1] + ny * h), far, (m[0] - nx * h, m[1] - ny * h)],
                          BLACK if kind == "diamond_filled" else WHITE))
            pts[end_idx] = far

    if head:
        prep(len(pts) - 1, len(pts) - 2, head)
    if tail:
        prep(0, 1, tail)
    c.polyline(pts, BLACK, sw, dash)
    for kind, mp, fill in marks:
        # Semantic markers must never be erased by crossing-gap overlays.
        # Keep their full extent, not just the connector endpoint: diamonds
        # extend 20 px beyond it and can otherwise be punched through midway.
        if not hasattr(c, "marker_boxes"):
            c.marker_boxes = []
        c.marker_boxes.append((min(p[0] for p in mp), min(p[1] for p in mp),
                               max(p[0] for p in mp), max(p[1] for p in mp)))
        if kind == "poly":
            c.polyline(mp, BLACK, sw)
        else:
            c.polygon(mp, fill, BLACK, sw)


def solid_arrow_glyph(c, x, y, direction, size=12):
    """Free-standing black triangle used beside communication-diagram links.
    direction: right,left,up,down."""
    L, h = size, size * 0.45
    if direction == "right":
        pts = [(x + L / 2, y), (x - L / 2, y - h), (x - L / 2, y + h)]
    elif direction == "left":
        pts = [(x - L / 2, y), (x + L / 2, y - h), (x + L / 2, y + h)]
    elif direction == "up":
        pts = [(x, y - L / 2), (x - h, y + L / 2), (x + h, y + L / 2)]
    elif direction == "down":
        pts = [(x, y + L / 2), (x - h, y - L / 2), (x + h, y - L / 2)]
    else:  # arbitrary angle given in degrees
        a = math.radians(direction)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        pts = [(x + ux * L / 2, y + uy * L / 2),
               (x - ux * L / 2 + nx * h, y - uy * L / 2 + ny * h),
               (x - ux * L / 2 - nx * h, y - uy * L / 2 - ny * h)]
    c.polygon(pts, BLACK, BLACK, 1)


# ---------------------------------------------------------------- icons
ACTOR_W, ACTOR_H = 30, 77   # bbox of figure + label (label centre at cy+40)


def actor(c, cx, cy, label=None, label_size=FS):
    """Stick figure centred at (cx,cy); blue head r=7.5; label centred under it."""
    hy = cy - 22
    c.ellipse(cx, hy, 7.5, 7.5, BLUE, BLACK, 1)
    c.line(cx, hy + 7.5, cx, cy + 7, BLACK, 1)
    c.line(cx - 14, cy - 9, cx + 14, cy - 9, BLACK, 1)
    c.line(cx, cy + 7, cx - 11, cy + 27, BLACK, 1)
    c.line(cx, cy + 7, cx + 11, cy + 27, BLACK, 1)
    if label:
        c.text(cx, cy + 40, label, label_size)


def boundary_icon(c, cx, cy, r=15):
    """Robustness 'boundary': vertical bar + stub + circle. (cx,cy) = circle centre."""
    bx = cx - r - 14
    c.line(bx, cy - r, bx, cy + r, BLACK, 1)
    c.line(bx, cy, cx - r, cy, BLACK, 1)
    c.ellipse(cx, cy, r, r, BLUE, BLACK, 1)
    return (bx, cx + r)  # x-extent


def entity_icon(c, cx, cy, r=15):
    """Robustness 'entity': circle sitting on a horizontal line."""
    c.ellipse(cx, cy, r, r, BLUE, BLACK, 1)
    c.line(cx - r - 3, cy + r, cx + r + 3, cy + r, BLACK, 1)
    return (cx - r - 3, cx + r + 3)


def control_icon(c, cx, cy, r=15):
    """Robustness 'control': circle with a small arrow head on top."""
    c.ellipse(cx, cy, r, r, BLUE, BLACK, 1)
    top = cy - r
    c.polyline([(cx - 3, top - 5), (cx + 3, top), (cx - 3, top + 5)], BLACK, 1)
    return (cx - r, cx + r)


ICON_BOX = {  # approximate half extents (w/2, top, bottom) for anchoring links
    "boundary": (30, 17, 17), "entity": (19, 17, 17), "control": (17, 22, 17),
}


def robustness(c, kind, cx, cy, label=None):
    if kind == "boundary":
        x0, x1 = boundary_icon(c, cx, cy)
    elif kind == "entity":
        x0, x1 = entity_icon(c, cx, cy)
    else:
        x0, x1 = control_icon(c, cx, cy)
    if label:
        c.text((x0 + x1) / 2, cy + 33, label, FS)
    return x0, x1


# ---------------------------------------------------------------- misc helpers
from .canvas import text_width as _tw


def utext(c, x, y, s, size=FS, bold=False, italic=False, anchor="start", underline=False):
    c.text(x, y, s, size, bold, italic, anchor)
    if underline:
        w = _tw(s, size, bold, italic)
        x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
        c.line(x0, y + size * 0.62, x0 + w, y + size * 0.62, BLACK, 1)


def end_labels(c, p, q, mult=None, role=None, size=FS):
    """Multiplicity (one side of the line) and role name (other side) near end point p.
    q = next point along the connector (gives the direction)."""
    from .labels import end_label
    if mult is not None and str(mult):
        end_label(c,p,q,str(mult),size,1)
    if role is not None and str(role):
        end_label(c,p,q,str(role),size,-1)


def log_edge(c, a, b, pts):
    """Record a connector so the linter can detect lines running through unrelated nodes."""
    if not hasattr(c, "edges"):
        c.edges = []
    c.edges.append((a, b, [tuple(p) for p in pts]))
