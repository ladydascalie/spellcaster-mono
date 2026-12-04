"""Redraw 1 on the reference's construction: a wide foot, a short flag.

Fira's 1 carries a long flag whose tip hangs 0.05 xh past the foot serif and
ends in a chisel cut, and its foot serif is no wider than i's. The reference's flag
stops exactly over the serif's left edge, cut vertically, and its foot is wider
than the letter's: 1's serif overhangs the stem by 0.354 / 0.318 xh, where i's
overhangs by 0.30 / 0.28.

Measured in x-height units, the reference Light / Regular / Bold:

    stem top           1.273 / 1.273 / 1.273   capped, every weight
    serif band         0.125 / 0.153 / 0.211   = 0.89 x the stem width
    serif overhang     0.359 / 0.354 / 0.348   left, absolute at every weight
                       0.320 / 0.318 / 0.314   right
    flag tip cut       0.171 / 0.214 / 0.309   = 1.25 x the stem width
    tip top            1.064 / 1.069 / 1.053   0.205 below the stem's top
    under-edge at stem 1.140 / 1.109 / 1.024   tip bottom + 0.26
    top edge inset     1.14 x stem width, left of the stem's right edge

The flag's tip sits on the serif's left edge, so the serif and the flag share
one vertical line: that is what makes the flag read short. Our serif is pulled
out to the reference's overhangs, which widens 1 past i the way theirs is wider.

The right overhang is clamped so the foot keeps a sidebearing: our Bold stem is
0.299 xh against the reference Bold's 0.240, so the unclamped foot would reach 0.028
xh from the next cell while every other bold glyph keeps about 0.1.
"""

from ufoLib2.objects import Contour, Point

SERIF_BAND = 0.89     # serif height, x stem width
OVER_LEFT = 0.354     # serif overhang left of the stem, x-height units
OVER_RIGHT = 0.318    # serif overhang right of the stem
MIN_BEARING = 0.10    # closest the foot may come to the next cell
STEM_TOP = 1.273      # stem top, x-height units
TIP_TOP = 0.205       # tip top, below the stem's top
TIP_CUT = 1.25        # tip cut height, x stem width
UNDER_DROP = 0.26     # under-edge rise from the tip's bottom to the stem
TOP_INSET = 1.14      # top edge inset, x stem width from the stem's right edge


def measure(glyph) -> dict:
    serif = min(glyph.contours, key=lambda c: len(c.points))
    xs = [p.x for p in serif.points]
    ys = [p.y for p in serif.points]
    band = max(ys)
    stem = [c for c in glyph.contours if c is not serif]
    if len(stem) != 1:
        raise ValueError(f"one: expected one flag contour, got {len(stem)}")
    # the flag contour's two lowest points hold the stem's edges
    floor = min(p.y for p in stem[0].points)
    edges = sorted(p.x for p in stem[0].points if p.y == floor)
    if len(edges) != 2:
        raise ValueError(f"one: expected 2 stem points on the contour floor, got {len(edges)}")
    return {
        "stem_left": edges[0], "stem_right": edges[1],
        "serif_left": min(xs), "serif_right": max(xs),
    }


def foot(m, xh, width) -> Contour:
    left = m["stem_left"] - OVER_LEFT * xh
    right = min(m["stem_right"] + OVER_RIGHT * xh, width - MIN_BEARING * xh)
    top = (m["stem_right"] - m["stem_left"]) * SERIF_BAND
    contour = Contour()
    contour.points = [
        Point(round(right), round(top), type="line"),
        Point(round(left), round(top), type="line"),
        Point(round(left), 0, type="line"),
        Point(round(right), 0, type="line"),
    ]
    return contour


def flag(m, xh, width) -> Contour:
    stem = m["stem_right"] - m["stem_left"]
    left = m["stem_left"] - OVER_LEFT * xh
    top = STEM_TOP * xh
    tip_top = top - TIP_TOP * xh
    tip_bottom = tip_top - TIP_CUT * stem
    contour = Contour()
    contour.points = [
        Point(round(m["stem_right"]), round(top), type="line"),
        Point(round(m["stem_right"] - TOP_INSET * stem), round(top), type="line"),
        Point(round(left), round(tip_top), type="line"),
        Point(round(left), round(tip_bottom), type="line"),
        Point(round(m["stem_left"]), round(tip_bottom + UNDER_DROP * xh), type="line"),
        Point(round(m["stem_left"]), 0, type="line"),
        Point(round(m["stem_right"]), 0, type="line"),
    ]
    return contour


def apply(fonts, designspace) -> None:
    for font in fonts:
        if "one" not in font:
            continue
        glyph = font["one"]
        xh = font.info.xHeight
        m = measure(glyph)
        glyph.contours = [foot(m, xh, glyph.width), flag(m, xh, glyph.width)]
        ink = (min(p.x for c in glyph.contours for p in c.points),
               max(p.x for c in glyph.contours for p in c.points))
        print(f"  {font.info.styleName}: 1 -> foot {ink[0]/xh:.3f}..{ink[1]/xh:.3f}, "
              f"stem top {STEM_TOP:.3f}, tip cut "
              f"{TIP_CUT * (m['stem_right'] - m['stem_left']) / xh:.3f}")
