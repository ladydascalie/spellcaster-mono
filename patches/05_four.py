"""Close the counter of the four.

Fira's four has an open apex: the diagonal runs up steeply and stops short of
the stem, so the triangular counter is open at the top. The reference closes it, and
the reason is the diagonal's angle, not the stem:

    diagonal slope    Fira 2.36    the reference 1.41
    inner edge ends   Fira y 0.98 cap, short of the stem
                      the reference exactly on the stem's left edge at 0.83 cap

At Fira's angle the inner edge leaves the top of the glyph before it reaches the
stem, so no stem height can close it. The diagonal is flattened until its inner
edge meets the stem's left edge, and the counter becomes a triangle resting on
the bar, as in the reference.

The bar, the stem, the diagonal's stroke thickness and the advance are Fira's.
Only the angle changes, plus the flat top that joins the diagonal to the stem.
"""

from ufoLib2.objects import Contour, Point

APEX_OF_CAP = 0.86  # where the diagonal's inner edge meets the stem, fraction of cap


def rect(x0, y0, x1, y1) -> Contour:
    contour = Contour()
    contour.points = [Point(x0, y0, type="line"), Point(x0, y1, type="line"),
                      Point(x1, y1, type="line"), Point(x1, y0, type="line")]
    return contour


def polygon(points) -> Contour:
    contour = Contour()
    contour.points = [Point(x, y, type="line") for x, y in points]
    return contour


def apply(fonts, designspace) -> None:
    for font in fonts:
        if "four" not in font:
            continue
        glyph = font["four"]
        bar, stem = glyph.contours[0], glyph.contours[1]
        a, b, c, d, e, f, _g = [p for p in bar.points]  # A..G, see docstring

        bar_x0, bar_x1 = b.x, e.x
        bar_y0, bar_y1 = c.y, e.y
        stem_x0, stem_x1 = stem.points[2].x, stem.points[0].x
        cap = font.info.capHeight
        apex = round(cap * APEX_OF_CAP)

        slope = (apex - bar_y1) / (stem_x0 - f.x)
        top_x = b.x + (cap - b.y) / slope

        glyph.contours = [
            polygon([(stem_x1, bar_y1), (bar_x1, bar_y1), (bar_x1, bar_y0),
                     (stem_x1, bar_y0), (stem_x1, 0), (stem_x0, 0),
                     (stem_x0, bar_y0), (bar_x0, bar_y0), (b.x, b.y),
                     (round(top_x), cap), (stem_x1, cap)]),
            # wound against the outer contour, so this punches a hole.
            # the bottom edge sits ON the bar's top edge: a vertex at bar_y0
            # would carve a wedge out of the bar itself.
            polygon([(stem_x0, apex), (f.x, bar_y1), (stem_x0, bar_y1)]),
        ]
        print(f"  four: diagonal slope {slope:.2f} (was "
              f"{(a.y - b.y) / (a.x - b.x):.2f}), counter closed at y={apex}")
