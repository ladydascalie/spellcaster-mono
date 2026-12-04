"""Redraw the grave and acute marks on the reference's construction.

The operator found the backtick too thin and not slanted enough at editor
sizes, and harder to read. Measured in x-height units:

    ours   shallow wedge, vertical end faces, stroke ~0.10
    ml     steeper wedge with horizontal end caps, stroke ~0.14-0.19

the reference's construction: the mark is a quad whose bottom and top edges are
horizontal cuts (the stroke's ends), leaning over its band. Bottom cap 0.149
wide, top cap 0.225, band 0.282 tall; the cap centres lean 0.472 and 0.337 of
the band height away from the mark's centre. The caps thicken with weight:
The reference Bold's are 1.35x its Regular's, tracking the stem.

This patch redraws every drawn wedge in the grave/acute family (acute,
gravecomb, acutecomb, grave.case, acute.case and the Polish locl variants),
each within its own vertical band and centred on its own ink centre, with cap
widths scaled by the master's stem width. grave needs no work: it is acute
mirrored through a component, so it follows automatically.
"""

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointInsidePen import PointInsidePen
from ufoLib2.objects import Contour, Point

CAP_BOTTOM = 0.149   # bottom cap width, x-height units at reference weight
CAP_TOP = 0.225
BAND_REF = 0.282     # the reference Regular's band height
LEAN_BOTTOM = 0.472  # bottom cap centre, fraction of band height
LEAN_TOP = 0.337     # top cap centre, fraction of band height
W_REF = 0.164        # reference stem width

# glyph name -> which way the mark leans (grave falls to the right)
TARGETS = {
    "acute": +1, "acutecomb": +1, "acute.case": +1,
    "acute.loclPLK": +1, "acute.case.loclPLK": +1,
    "gravecomb": -1,
}


def stem_width(font) -> float:
    """Width of i's stem at mid x-height, in x-height units."""
    glyph = font["i"]
    xh = font.info.xHeight
    bp = BoundsPen(None)
    glyph.draw(bp)
    x0, _, x1, _ = bp.bounds
    y = xh * 0.5
    runs, prev, x = [], None, x0 - 50
    while x < x1 + 50:
        pip = PointInsidePen(None, (x, y))
        glyph.draw(pip)
        if pip.getResult():
            if prev is None:
                prev = x
        else:
            if prev is not None:
                runs.append((prev, x))
                prev = None
        x += 1
    if not runs:
        return W_REF
    return (runs[len(runs) // 2][1] - runs[len(runs) // 2][0]) / xh


def wedge(font, glyph, lean) -> Contour:
    xh = font.info.xHeight
    bp = BoundsPen(None)
    glyph.draw(bp)
    x0, y0, x1, y1 = bp.bounds
    band = y1 - y0
    cx = (x0 + x1) / 2
    r = stem_width(font) / W_REF

    cap_bot = CAP_BOTTOM * r * xh / 2
    cap_top = CAP_TOP * r * xh / 2
    # acute (+1): the top cap sits right of centre, the bottom cap left of it;
    # grave (-1): mirrored
    lean_bot = -LEAN_BOTTOM * band * lean
    lean_top = LEAN_TOP * band * lean

    contour = Contour()
    contour.points = [
        Point(round(cx + lean_bot - cap_bot), round(y0), type="line"),
        Point(round(cx + lean_bot + cap_bot), round(y0), type="line"),
        Point(round(cx + lean_top + cap_top), round(y1), type="line"),
        Point(round(cx + lean_top - cap_top), round(y1), type="line"),
    ]
    return contour


def apply(fonts, designspace) -> None:
    for font in fonts:
        w = stem_width(font)
        done = []
        for name, lean in TARGETS.items():
            if name not in font:
                continue
            glyph = font[name]
            if glyph.components or len(glyph.contours) != 1:
                continue
            glyph.contours = [wedge(font, glyph, lean)]
            done.append(name)
        print(f"  {font.info.styleName}: stem {w:.3f} -> redrew {len(done)} accents")
