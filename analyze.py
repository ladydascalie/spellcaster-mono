#!/usr/bin/env python3
"""Per-glyph geometry report: normalise by x-height, then compare two fonts.

Reports for each glyph: ink bbox (x0 y0 x1 y1), stem width at mid-height,
contour count, point count. Everything in x-height units, so the two fonts
are directly comparable regardless of upem.

Usage: .venv/bin/python analyze.py FONT_A.ttf FONT_B.ttf [glyph ...]
"""
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.ttLib import TTFont

DEFAULT_GLYPHS = "a b d e g i l m n o p q r s t u f j 1 4 7 A E M O S W 0 $ @ & ( ) [ ] { } ~ ^ | _".split()


def outlines(font: TTFont, name: str):
    gs = font.getGlyphSet()
    pen = DecomposingRecordingPen(gs)
    gs[name].draw(pen)
    return pen.value


def stem_width(font: TTFont, name: str) -> float | None:
    """Horizontal ink run through the middle of the x-height band."""
    gs = font.getGlyphSet()
    pen = BoundsPen(gs)
    gs[name].draw(pen)
    if not pen.bounds:
        return None
    y = font["OS/2"].sxHeight / 2
    # sample the glyph as a raster of horizontal scanlines via contour maths
    from fontTools.pens.basePen import BasePen

    xs: list[tuple[float, float]] = []

    class Collector(BasePen):
        def _moveTo(self, pt):
            self.cur = pt
            self.first = pt

        def _lineTo(self, pt):
            if (self.cur[1] - y) * (pt[1] - y) <= 0 and self.cur[1] != pt[1]:
                t = (y - self.cur[1]) / (pt[1] - self.cur[1])
                xs.append((self.cur[0] + t * (pt[0] - self.cur[0]), 0))
            self.cur = pt

        def _curveToOne(self, p1, p2, p3):
            steps = 24
            prev = self.cur
            for i in range(1, steps + 1):
                t = i / steps
                x = ((1 - t) ** 3 * prev[0] + 3 * (1 - t) ** 2 * t * p1[0]
                     + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0])
                yy = ((1 - t) ** 3 * prev[1] + 3 * (1 - t) ** 2 * t * p1[1]
                      + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
                if (self.cur[1] - y) * (yy - y) <= 0 and self.cur[1] != yy:
                    tt = (y - self.cur[1]) / (yy - self.cur[1])
                    xs.append((self.cur[0] + tt * (x - self.cur[0]), 0))
                self.cur = (x, yy)

        def _closePath(self):
            pass

    Collector(gs).addComponent = None  # type: ignore[assignment]
    pen2 = Collector(gs)
    for op, args in outlines(font, name):
        getattr(pen2, op)(*args)
    xs.sort()
    if len(xs) < 2:
        return None
    # crossings come in pairs; the narrowest pair is the stem
    runs = [xs[i + 1][0] - xs[i][0] for i in range(0, len(xs) - 1, 2)]
    return min(runs) if runs else None


def report(path: str, glyphs: list[str]) -> dict:
    font = TTFont(path)
    upem = font["head"].unitsPerEm
    xh = font["OS/2"].sxHeight
    cmap = font.getBestCmap()
    rev = {}
    for cp, g in cmap.items():
        rev.setdefault(g, chr(cp))
    gs = font.getGlyphSet()
    out = {}
    for ch in glyphs:
        name = cmap.get(ord(ch))
        if not name or name not in gs:
            continue
        bp = BoundsPen(gs)
        gs[name].draw(bp)
        if not bp.bounds:
            continue
        x0, y0, x1, y1 = bp.bounds
        rec = DecomposingRecordingPen(gs)
        gs[name].draw(rec)
        npts = sum(len(a) if isinstance(a, tuple) else 0 for _, a in rec.value)
        out[ch] = {
            "w": (x1 - x0) / xh,
            "h": (y1 - y0) / xh,
            "y0": y0 / xh,
            "y1": y1 / xh,
            "cx": ((x0 + x1) / 2) / xh,
            "adv": gs[name].width / xh,
            "stem": (stem_width(font, name) or 0) / xh,
            "pts": npts,
        }
    return out


def main(argv: list[str]) -> None:
    a, b = argv[1], argv[2]
    glyphs = argv[3:] or DEFAULT_GLYPHS
    ra, rb = report(a, glyphs), report(b, glyphs)

    print(f"{'':3} {'adv':>11} {'ink w':>11} {'ink h':>11} {'stem':>11} {'pts':>9}")
    print(f"{'':3} {'A':>5} {'B':>5} {'A':>5} {'B':>5} {'A':>5} {'B':>5} {'A':>5} {'B':>5} {'A':>4} {'B':>4}")
    for ch in glyphs:
        if ch not in ra or ch not in rb:
            continue
        x, y = ra[ch], rb[ch]
        flag = ""
        if abs(x["adv"] - y["adv"]) > 0.02:
            flag += "W"
        if abs(x["stem"] - y["stem"]) > 0.01:
            flag += "S"
        if abs(x["w"] - y["w"]) > 0.04:
            flag += "w"
        if abs(x["h"] - y["h"]) > 0.03:
            flag += "h"
        if x["pts"] != y["pts"]:
            flag += "p"
        print(f"{ch:3} {x['adv']:5.3f} {y['adv']:5.3f} {x['w']:5.3f} {y['w']:5.3f} "
              f"{x['h']:5.3f} {y['h']:5.3f} {x['stem']:5.3f} {y['stem']:5.3f} "
              f"{x['pts']:4d} {y['pts']:4d}  {flag}")


if __name__ == "__main__":
    main(sys.argv)
