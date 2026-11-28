"""Small helper layer over ezdxf so the drawing scripts stay readable.

All drawings are in millimetres (INSUNITS = 4). Plans/elevations are modelled at 1:1 and
meant to be plotted at the scale written in the title block.
"""
import math
from typing import Iterable, Sequence, Tuple

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

Pt = Tuple[float, float]

# layer name: (ACI colour, linetype, lineweight in 1/100 mm)
LAYERS = {
    "A-WALL": (7, "Continuous", 35),
    "A-COLS": (8, "Continuous", 25),
    "A-ROOM": (9, "Continuous", 13),
    "A-GRID": (8, "CENTER", 13),
    "A-ANNO": (7, "Continuous", 13),
    "E-LPS-AIR": (1, "Continuous", 50),
    "E-LPS-DOWN": (6, "Continuous", 60),
    "E-LPS-HID": (6, "DASHED", 35),
    "E-LPS-SPHERE": (5, "PHANTOM", 25),
    "E-EARTH": (3, "Continuous", 60),
    "E-EARTH-HID": (3, "DASHED", 35),
    "E-BOND": (30, "Continuous", 35),
    "E-DIM": (4, "Continuous", 13),
    "E-TEXT": (7, "Continuous", 13),
    "E-HATCH": (8, "Continuous", 9),
    "G-FRAME": (7, "Continuous", 50),
}


def new_doc():
    doc = ezdxf.new("R2013", setup=True)
    doc.units = ezdxf.units.MM
    for name, (color, ltype, lw) in LAYERS.items():
        doc.layers.add(name, color=color, linetype=ltype, lineweight=lw)
    doc.header["$LTSCALE"] = 100.0
    return doc


class Sheet:
    """Wraps modelspace with a drawing scale: 1 model unit = 1 mm, `th` = text height in model units."""

    def __init__(self, doc, th: float):
        self.doc = doc
        self.msp = doc.modelspace()
        self.th = th

    # ---- primitives --------------------------------------------------------
    def line(self, p1: Pt, p2: Pt, layer="A-ANNO", **kw):
        return self.msp.add_line(p1, p2, dxfattribs={"layer": layer, **kw})

    def poly(self, pts: Sequence[Pt], layer="A-ANNO", close=False, width=0, **kw):
        pl = self.msp.add_lwpolyline(list(pts), close=close, dxfattribs={"layer": layer, **kw})
        if width:
            pl.dxf.const_width = width
        return pl

    def rect(self, p1: Pt, p2: Pt, layer="A-ANNO", **kw):
        (x1, y1), (x2, y2) = p1, p2
        return self.poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer, close=True, **kw)

    def circle(self, c: Pt, r: float, layer="A-ANNO", **kw):
        return self.msp.add_circle(c, r, dxfattribs={"layer": layer, **kw})

    def arc(self, c: Pt, r: float, a0: float, a1: float, layer="A-ANNO", **kw):
        return self.msp.add_arc(c, r, a0, a1, dxfattribs={"layer": layer, **kw})

    def dot(self, c: Pt, r: float, layer="A-ANNO"):
        """Solid filled circle."""
        h = self.msp.add_hatch(color=0, dxfattribs={"layer": layer})
        h.set_solid_fill()
        h.paths.add_polyline_path(
            [(c[0] + r * math.cos(a * math.pi / 12), c[1] + r * math.sin(a * math.pi / 12)) for a in range(24)],
            is_closed=True)
        return h

    def hatch_poly(self, pts: Sequence[Pt], pattern="ANSI31", scale=1.0, layer="E-HATCH", angle=0):
        h = self.msp.add_hatch(color=256, dxfattribs={"layer": layer})
        h.set_pattern_fill(pattern, scale=scale, angle=angle)
        h.paths.add_polyline_path(list(pts), is_closed=True)
        return h

    def text(self, s: str, pos: Pt, h=None, layer="E-TEXT", align=TA.MIDDLE_CENTER, rot=0):
        t = self.msp.add_text(s, height=h or self.th, rotation=rot, dxfattribs={"layer": layer})
        t.set_placement(pos, align=align)
        return t

    def mtext_lines(self, lines: Iterable[str], pos: Pt, h=None, layer="E-TEXT", gap=1.6):
        """Left-aligned stack of single-line texts (robust across viewers)."""
        h = h or self.th
        x, y = pos
        for i, s in enumerate(lines):
            self.text(s, (x, y - i * h * gap), h, layer, TA.TOP_LEFT)

    # ---- annotation --------------------------------------------------------
    def leader(self, tip: Pt, text_pos: Pt, s: str, layer="E-TEXT", align=TA.MIDDLE_LEFT):
        self.line(tip, text_pos, "E-DIM")
        self.text(s, (text_pos[0] + (self.th * 0.4 if align == TA.MIDDLE_LEFT else -self.th * 0.4), text_pos[1]),
                  layer=layer, align=align)

    def tick(self, p: Pt, size=None):
        s = size or self.th * 0.5
        self.line((p[0] - s, p[1] - s), (p[0] + s, p[1] + s), "E-DIM")

    def dim_h(self, x1, x2, y, label, ext_from=None, off=None):
        """Horizontal dimension between x1 and x2 drawn at height y."""
        e = ext_from if ext_from is not None else y - self.th * 2
        self.line((x1, e), (x1, y + self.th * 0.6), "E-DIM")
        self.line((x2, e), (x2, y + self.th * 0.6), "E-DIM")
        self.line((x1 - self.th, y), (x2 + self.th, y), "E-DIM")
        self.tick((x1, y)); self.tick((x2, y))
        self.text(label, ((x1 + x2) / 2, y + self.th * 0.9), layer="E-DIM")

    def dim_v(self, y1, y2, x, label, ext_from=None):
        e = ext_from if ext_from is not None else x + self.th * 2
        self.line((e, y1), (x - self.th * 0.6, y1), "E-DIM")
        self.line((e, y2), (x - self.th * 0.6, y2), "E-DIM")
        self.line((x, y1 - self.th), (x, y2 + self.th), "E-DIM")
        self.tick((x, y1)); self.tick((x, y2))
        self.text(label, (x - self.th * 0.9, (y1 + y2) / 2), layer="E-DIM", rot=90)

    def grid_bubble(self, c: Pt, label: str):
        r = self.th * 1.4
        self.circle(c, r, "A-GRID")
        self.text(label, c, self.th, "A-GRID")

    def tag(self, c: Pt, label: str, layer="E-LPS-DOWN"):
        """Numbered tag: circle with text."""
        r = self.th * 1.9
        self.circle(c, r, layer)
        self.text(label, c, self.th * 0.95, layer)

    # ---- drawing sheet -----------------------------------------------------
    def frame(self, bbox: Tuple[float, float, float, float], title: str, number: str, scale: str,
              notes: Sequence[str] = (), margin=None, project="EARTHING & LIGHTNING PROTECTION DESIGN - STILT + G+10 RESIDENTIAL BUILDING"):
        x0, y0, x1, y1 = bbox
        m = margin or self.th * 12
        tb_h = self.th * 14
        fx0, fy0, fx1, fy1 = x0 - m, y0 - m - tb_h, x1 + m, y1 + m
        self.rect((fx0 - m * 0.2, fy0 - m * 0.2), (fx1 + m * 0.2, fy1 + m * 0.2), "G-FRAME")
        self.rect((fx0, fy0), (fx1, fy1), "G-FRAME")
        # title block
        self.line((fx0, fy0 + tb_h), (fx1, fy0 + tb_h), "G-FRAME")
        w = fx1 - fx0
        cols = [fx0 + w * 0.55, fx0 + w * 0.72, fx0 + w * 0.86]
        for cx in cols:
            self.line((cx, fy0), (cx, fy0 + tb_h), "G-FRAME")
        h = self.th
        self.text(project, (fx0 + h, fy0 + tb_h - h * 2), h * 1.1, align=TA.MIDDLE_LEFT)
        self.text(title.upper(), (fx0 + h, fy0 + tb_h / 2 - h * 0.5), h * 1.8, align=TA.MIDDLE_LEFT)
        self.text("DRAWING NO.", (cols[0] + h, fy0 + tb_h - h * 2), h * 0.9, align=TA.MIDDLE_LEFT)
        self.text(number, (cols[0] + h, fy0 + tb_h / 2 - h), h * 1.6, align=TA.MIDDLE_LEFT)
        self.text("SCALE", (cols[1] + h, fy0 + tb_h - h * 2), h * 0.9, align=TA.MIDDLE_LEFT)
        self.text(scale, (cols[1] + h, fy0 + tb_h / 2 - h), h * 1.3, align=TA.MIDDLE_LEFT)
        self.text("UNITS: mm", (cols[2] + h, fy0 + tb_h - h * 2), h * 0.9, align=TA.MIDDLE_LEFT)
        self.text("DESIGNED BY:", (cols[2] + h, fy0 + tb_h / 2 - h * 0.2), h * 0.9, align=TA.MIDDLE_LEFT)
        self.text("[YOUR NAME]", (cols[2] + h, fy0 + tb_h / 2 - h * 2.2), h * 1.1, align=TA.MIDDLE_LEFT)
        if notes:
            self.text("NOTES:", (fx0 + h * 2, fy0 + tb_h + h * (len(notes) * 1.6 + 2)), h * 1.1, align=TA.MIDDLE_LEFT)
            for i, n in enumerate(notes):
                self.text(f"{i + 1}. {n}", (fx0 + h * 2, fy0 + tb_h + h * (len(notes) * 1.6 + 2 - 1.6 * (i + 1))),
                          h, align=TA.MIDDLE_LEFT)
        return (fx0, fy0, fx1, fy1)


def clip_segment_outside_rects(p1: Pt, p2: Pt, rects: Sequence[Tuple[float, float, float, float]]):
    """Axis-aligned segment p1-p2 minus the interiors of the given rects -> list of segments."""
    segs = [(p1, p2)]
    for (rx0, ry0, rx1, ry1) in rects:
        out = []
        for a, b in segs:
            if abs(a[1] - b[1]) < 1e-9:      # horizontal
                y = a[1]
                x0, x1 = sorted((a[0], b[0]))
                if ry0 < y < ry1 and x1 > rx0 and x0 < rx1:
                    if x0 < rx0:
                        out.append(((x0, y), (rx0, y)))
                    if x1 > rx1:
                        out.append(((rx1, y), (x1, y)))
                else:
                    out.append((a, b))
            else:                              # vertical
                x = a[0]
                y0, y1 = sorted((a[1], b[1]))
                if rx0 < x < rx1 and y1 > ry0 and y0 < ry1:
                    if y0 < ry0:
                        out.append(((x, y0), (x, ry0)))
                    if y1 > ry1:
                        out.append(((x, ry1), (x, y1)))
                else:
                    out.append((a, b))
        segs = out
    return segs
