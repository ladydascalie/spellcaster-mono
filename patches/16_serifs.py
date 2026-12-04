"""Widen the i-family foot serif to the reference's, and cut its left overhang.

The serif is shared by i, idotless, i.salt_low and l.cv10 (the glyphs whose
contour carries the 10-point foot; everything else holding it is a component of
those four), so this is one contour edit, not four.

Measured in x-height units, the reference Light / Regular / Bold:

    band height    0.120 / 0.145 / 0.204   = 0.88 x the stem width
    left overhang  0.359 / 0.360 / 0.350   absolute, every weight
    right overhang 0.273 / 0.276 / 0.267   absolute, every weight
    foot width     0.764 / 0.800 / 0.847

Ours at Regular: band 0.126, overhangs 0.315 / 0.289. The band height already
tracks the stem, but the left overhang is 0.045 short and the right one 0.013
long, so the serif reads pulled right; that is where i's 0.033 xh ink-width gap
comes from (0.767 against their 0.800).

n, u and h have no foot serif in either font; their width gap is arch spacing
and is a separate decision. Only the i family is redrawn here.

The overhangs are absolute, not scaled by the stem: the reference holds them within
0.01 xh across Light, Regular and Bold. The band height scales with the stem,
the way 13_r scales the arm's face. The foot is clamped at the right so it
keeps a 0.10 xh sidebearing, because our Bold stem is wider than theirs.
"""

from ufoLib2.objects import Contour, Point

BAND = 0.88          # serif band height, x stem width
OVER_LEFT = 0.360    # left overhang, x-height units, absolute
OVER_RIGHT = 0.276   # right overhang, x-height units, absolute
MIN_BEARING = 0.10   # closest the foot may come to the next cell

NAMES = ("i", "idotless", "i.salt_low", "l.cv10")


def serif_of(glyph) -> Contour:
    """The 10-point all-line contour: Fira's whole i stem, serif included."""
    for contour in glyph.contours:
        pts = contour.points
        if len(pts) == 10 and all(p.type == "line" for p in pts):
            return contour
    raise ValueError("no 10-point serif contour found")


def redraw(glyph, font) -> None:
    serif = serif_of(glyph)
    pts = serif.points
    # Fira's i contour, walked: stem-top right, stem-top left, top-serif left
    # edge, stem left edge, stem left at the band, foot left corner, foot left
    # on the baseline, foot right on the baseline, foot right corner, stem
    # right at the band. So:
    #   * the band's y carries 4 points: stem left, foot-left top, foot-right
    #     top, stem right (sorted: foot corners outside, stem edges inside)
    #   * the baseline's y carries 2 points: the foot's corners
    ys = sorted({p.y for p in pts})
    if len(ys) != 4:
        raise ValueError(f"i: expected 4 y levels, got {len(ys)}")
    y0, band, serif_top, y_top = ys
    band_pts = sorted(p.x for p in pts if p.y == band)
    if len(band_pts) != 4:
        raise ValueError(f"i: expected 4 points at the band, got {len(band_pts)}")
    top_pts = sorted(p.x for p in pts if p.y == y_top)
    if len(top_pts) != 2:
        raise ValueError(f"i: expected 2 points at the top, got {len(top_pts)}")
    stem_left, stem_right = band_pts[1], band_pts[2]
    stem = stem_right - stem_left
    xh = font.info.xHeight
    foot_left = round(stem_left - OVER_LEFT * xh)
    foot_right = min(round(stem_right + OVER_RIGHT * xh),
                     round(glyph.width - MIN_BEARING * xh))
    new_band = round(BAND * stem)
    serif.points = [
        Point(x=top_pts[1], y=y_top, type="line"),
        Point(x=top_pts[0], y=y_top, type="line"),
        Point(x=top_pts[0], y=serif_top, type="line"),
        Point(x=round(stem_left), y=serif_top, type="line"),
        Point(x=round(stem_left), y=new_band, type="line"),
        Point(x=foot_left, y=0, type="line"),
        Point(x=foot_right, y=0, type="line"),
        Point(x=foot_right, y=new_band, type="line"),
        Point(x=round(stem_right), y=new_band, type="line"),
    ]

def apply(fonts, designspace) -> None:
    for font in fonts:
        done = []
        for name in NAMES:
            if name not in font:
                continue
            glyph = font[name]
            if glyph.components:
                continue
            redraw(glyph, font)
            done.append(name)
        print(f"  {font.info.styleName}: i-family serif redrawn ({', '.join(done)})")
