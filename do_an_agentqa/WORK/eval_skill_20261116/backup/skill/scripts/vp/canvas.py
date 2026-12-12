"""Tiny drawing canvas with two backends: SVG (text) and PNG (Pillow).

All coordinates are in "VP pixels" (Visual Paradigm at 100% zoom). Text y is the
vertical *center* of the text line. Only primitives that VP diagrams need.
"""
import math
import os
import re
from xml.sax.saxutils import escape

FONT_FAMILY = "Arial, Helvetica, 'Liberation Sans', 'DejaVu Sans', sans-serif"

_FONT_CANDIDATES = {
    (False, False): ["LiberationSans-Regular.ttf", "Arial.ttf", "arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf"],
    (True, False): ["LiberationSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    (False, True): ["LiberationSans-Italic.ttf", "Arial Italic.ttf", "ariali.ttf", "DejaVuSans-Oblique.ttf"],
    (True, True): ["LiberationSans-BoldItalic.ttf", "Arial Bold Italic.ttf", "arialbi.ttf", "DejaVuSans-BoldOblique.ttf"],
}
_FONT_DIRS = [
    "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/truetype/liberation2",
    "/usr/share/fonts/liberation", "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF",
    "/Library/Fonts", "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts",
    os.path.expanduser("~/.fonts"), os.path.expanduser("~/Library/Fonts"),
]
_font_cache = {}


def _font_path(bold, italic):
    for name in _FONT_CANDIDATES[(bool(bold), bool(italic))]:
        for d in _FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return None


def _font(size, bold=False, italic=False):
    key = (round(size * 4), bool(bold), bool(italic))
    if key in _font_cache:
        return _font_cache[key]
    f = None
    try:
        from PIL import ImageFont
        p = _font_path(bold, italic)
        if p:
            f = ImageFont.truetype(p, size)
    except Exception:
        f = None
    _font_cache[key] = f
    return f


def text_width(s, size=12, bold=False, italic=False):
    f = _font(size * 4, bold, italic)  # measure large for precision
    if f is not None:
        try:
            return f.getlength(s) / 4.0
        except Exception:
            pass
    return len(s) * size * (0.58 if bold else 0.55)


def wrap_text(s, max_w, size=12, bold=False):
    """Greedy word wrap by measured width. Explicit \n respected."""
    lines = []
    for para in str(s).split("\n"):
        words = []
        for word in para.split(" "):
            if text_width(word,size,bold)<=max_w:
                words.append(word)
                continue
            # Keep the identifier unchanged; line breaks are presentation only.
            pieces=re.split(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[._/])',word)
            chunk=''
            for piece in pieces:
                if chunk and text_width(chunk+piece,size,bold)>max_w:
                    words.append(chunk); chunk=''
                if text_width(piece,size,bold)>max_w:
                    for char in piece:
                        if chunk and text_width(chunk+char,size,bold)>max_w:
                            words.append(chunk); chunk=''
                        chunk+=char
                else:
                    chunk+=piece
            if chunk: words.append(chunk)
        cur = ""
        for w in words:
            # Word tokens retain whether they were split from one identifier.
            t = (cur + " " + w).strip()
            if cur and text_width(t, size, bold) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
    return lines


class Canvas:
    def __init__(self, bg="#FFFFFF", margin=20):
        self.ops = []
        self.bg = bg
        self.margin = margin

    # ---- primitives -------------------------------------------------
    def rect(self, x, y, w, h, fill="none", stroke="#000000", sw=1, rx=0, dash=None):
        self.ops.append(("rect", x, y, w, h, fill, stroke, sw, rx, dash))

    def ellipse(self, cx, cy, rx, ry, fill="none", stroke="#000000", sw=1):
        self.ops.append(("ellipse", cx, cy, rx, ry, fill, stroke, sw))

    def line(self, x1, y1, x2, y2, stroke="#000000", sw=1, dash=None):
        self.ops.append(("poly", [(x1, y1), (x2, y2)], stroke, sw, dash))

    def polyline(self, pts, stroke="#000000", sw=1, dash=None):
        self.ops.append(("poly", [tuple(p) for p in pts], stroke, sw, dash))

    def polygon(self, pts, fill="#FFFFFF", stroke="#000000", sw=1):
        self.ops.append(("polygon", [tuple(p) for p in pts], fill, stroke, sw))

    def text(self, x, y, s, size=12, bold=False, italic=False, anchor="middle", color="#000000"):
        if s is None or s == "":
            return
        self.ops.append(("text", x, y, str(s), size, bold, italic, anchor, color))

    def rtext(self, x, y, s, size=12, bold=False, italic=False, color="#000000"):
        """Text rotated 90 degrees counter-clockwise, centred on (x, y) (horizontal swimlane headers)."""
        if s:
            self.ops.append(("rtext", x, y, str(s), size, bold, italic, color))

    # ---- extents ------------------------------------------------------
    def bbox(self):
        xs, ys = [], []
        for op in self.ops:
            k = op[0]
            if k == "rect":
                _, x, y, w, h = op[:5]
                xs += [x, x + w]; ys += [y, y + h]
            elif k == "ellipse":
                _, cx, cy, rx, ry = op[:5]
                xs += [cx - rx, cx + rx]; ys += [cy - ry, cy + ry]
            elif k in ("poly", "polygon"):
                for (px, py) in op[1]:
                    xs.append(px); ys.append(py)
            elif k == "rtext":
                _, x, y, s, size, bold, italic, _c = op
                w = text_width(s, size, bold, italic)
                xs += [x - size * 0.6, x + size * 0.6]; ys += [y - w / 2, y + w / 2]
            elif k == "text":
                _, x, y, s, size, bold, italic, anchor, _c = op
                w = text_width(s, size, bold, italic)
                x0 = x - w / 2 if anchor == "middle" else (x if anchor == "start" else x - w)
                xs += [x0, x0 + w]; ys += [y - size * 0.6, y + size * 0.6]
        if not xs:
            return 0, 0, 100, 100
        return min(xs), min(ys), max(xs), max(ys)

    def _frame(self):
        x0, y0, x1, y1 = self.bbox()
        m = self.margin
        ox, oy = x0 - m, y0 - m
        return ox, oy, (x1 - x0) + 2 * m, (y1 - y0) + 2 * m

    # ---- SVG ------------------------------------------------------------
    def to_svg(self):
        ox, oy, W, H = self._frame()
        out = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%.1f %.1f %.1f %.1f" '
            'font-family="%s" font-size="12">' % (math.ceil(W), math.ceil(H), ox, oy, W, H, FONT_FAMILY),
            '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (ox, oy, W, H, self.bg),
        ]
        for op in self.ops:
            k = op[0]
            if k == "rect":
                _, x, y, w, h, fill, stroke, sw, rx, dash = op
                out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f"%s fill="%s" stroke="%s" stroke-width="%s"%s/>' % (
                    x, y, w, h, (' rx="%s"' % rx) if rx else "", fill, stroke, sw,
                    (' stroke-dasharray="%s"' % " ".join(map(str, dash))) if dash else ""))
            elif k == "ellipse":
                _, cx, cy, rx, ry, fill, stroke, sw = op
                out.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s" stroke="%s" stroke-width="%s"/>' % (cx, cy, rx, ry, fill, stroke, sw))
            elif k == "poly":
                _, pts, stroke, sw, dash = op
                out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s/>' % (
                    " ".join("%.2f,%.2f" % p for p in pts), stroke, sw,
                    (' stroke-dasharray="%s"' % " ".join(map(str, dash))) if dash else ""))
            elif k == "polygon":
                _, pts, fill, stroke, sw = op
                out.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (
                    " ".join("%.2f,%.2f" % p for p in pts), fill, stroke, sw))
            elif k == "rtext":
                _, x, y, s, size, bold, italic, color = op
                out.append('<text transform="rotate(-90 %.2f %.2f)" x="%.2f" y="%.2f" font-size="%s"%s%s text-anchor="middle" dominant-baseline="central" fill="%s">%s</text>' % (
                    x, y, x, y, size, ' font-weight="bold"' if bold else "", ' font-style="italic"' if italic else "", color, escape(s)))
            elif k == "text":
                _, x, y, s, size, bold, italic, anchor, color = op
                out.append('<text x="%.2f" y="%.2f" font-size="%s"%s%s text-anchor="%s" dominant-baseline="central" fill="%s">%s</text>' % (
                    x, y, size, ' font-weight="bold"' if bold else "", ' font-style="italic"' if italic else "",
                    anchor, color, escape(s)))
        out.append("</svg>")
        return "\n".join(out)

    # ---- PNG (Pillow) -------------------------------------------------------
    def to_png(self, path, scale=2, ss=2):
        from PIL import Image, ImageDraw
        ox, oy, W, H = self._frame()
        k = scale * ss
        img = Image.new("RGB", (max(1, int(W * k)), max(1, int(H * k))), self.bg)
        d = ImageDraw.Draw(img)

        def T(p):
            return ((p[0] - ox) * k, (p[1] - oy) * k)

        def lw(sw):
            return max(1, int(round(sw * k)))

        def dashed(pts, color, sw, dash):
            a, b = dash[0] * k, dash[1] * k
            pen, left = True, a
            for i in range(len(pts) - 1):
                (x1, y1), (x2, y2) = T(pts[i]), T(pts[i + 1])
                seg = math.hypot(x2 - x1, y2 - y1)
                if seg == 0:
                    continue
                ux, uy = (x2 - x1) / seg, (y2 - y1) / seg
                pos = 0.0
                while pos < seg:
                    step = min(left, seg - pos)
                    if pen:
                        d.line([(x1 + ux * pos, y1 + uy * pos), (x1 + ux * (pos + step), y1 + uy * (pos + step))], fill=color, width=lw(sw))
                    pos += step
                    left -= step
                    if left <= 1e-6:
                        pen = not pen
                        left = a if pen else b

        for op in self.ops:
            kind = op[0]
            if kind == "rect":
                _, x, y, w, h, fill, stroke, sw, rx, dash = op
                x0, y0 = T((x, y)); x1, y1 = T((x + w, y + h))
                f = None if fill == "none" else fill
                if dash:
                    if f:
                        d.rectangle([x0, y0, x1, y1], fill=f)
                    dashed([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], stroke, sw, dash)
                elif rx:
                    d.rounded_rectangle([x0, y0, x1, y1], radius=rx * k, fill=f, outline=stroke, width=lw(sw))
                else:
                    d.rectangle([x0, y0, x1, y1], fill=f, outline=stroke, width=lw(sw))
            elif kind == "ellipse":
                _, cx, cy, rx, ry, fill, stroke, sw = op
                x0, y0 = T((cx - rx, cy - ry)); x1, y1 = T((cx + rx, cy + ry))
                d.ellipse([x0, y0, x1, y1], fill=None if fill == "none" else fill, outline=stroke, width=lw(sw))
            elif kind == "poly":
                _, pts, stroke, sw, dash = op
                if dash:
                    dashed(pts, stroke, sw, dash)
                else:
                    tp = [T(p) for p in pts]
                    d.line(tp, fill=stroke, width=lw(sw), joint="curve")
            elif kind == "polygon":
                _, pts, fill, stroke, sw = op
                tp = [T(p) for p in pts]
                d.polygon(tp, fill=None if fill == "none" else fill)
                d.line(tp + [tp[0]], fill=stroke, width=lw(sw), joint="curve")
            elif kind == "rtext":
                _, x, y, s, size, bold, italic, color = op
                f = _font(size * k, bold, italic)
                if f is not None:
                    bb = f.getbbox(s)
                    tw, th = int(bb[2] - bb[0]) + 4, int(bb[3] - bb[1]) + 8
                    tmp = Image.new("RGBA", (tw, th), (255, 255, 255, 0))
                    ImageDraw.Draw(tmp).text((2 - bb[0], 4 - bb[1]), s, fill=color, font=f)
                    tmp = tmp.rotate(90, expand=True)
                    px, py = T((x, y))
                    img.paste(tmp, (int(px - tmp.width / 2), int(py - tmp.height / 2)), tmp)
            elif kind == "text":
                _, x, y, s, size, bold, italic, anchor, color = op
                f = _font(size * k, bold, italic)
                px, py = T((x, y))
                a = {"middle": "mm", "start": "lm", "end": "rm"}[anchor]
                if f is None:
                    d.text((px, py), s, fill=color, anchor=a)
                else:
                    d.text((px, py), s, fill=color, font=f, anchor=a)
        if ss > 1:
            img = img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)
        img.save(path)
        return path
