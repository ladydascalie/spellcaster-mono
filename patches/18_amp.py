"""Bake Fira's traditional ampersand as the default.

Fira's default & is the geometric form: an open top like a reversed 3 with a
crossbar and a straight stem. The operator dislikes it. Fira also ships
ampersand.ss03, declared in the source as "Traditional ampersand": a closed
top loop with the diagonal crossing into the lower bowl, the construction the
reference face uses. Measured, x-height units:

    default   ink 1.009 wide
    ss03      ink 1.155 wide   0.206 wider than the reference's 0.949
    reference ink 0.949 wide

Baked as-is, ss03 would be the widest glyph in the font, well past l's 0.966.
So the bake carries a squeeze: each master's ss03 is scaled horizontally
about its own ink centre until the ink width returns to the old default's
1.009. A uniform scale, not the 06_squeeze falloff: tried both, and the
falloff compressed the near-edge diagonal to 0.127 xh against 0.168 centre
strokes, while the uniform scale thins every stroke by the same 12.6%
(stem 0.168 -> 0.147) and keeps the glyph coherent. The cost is a slightly
light & than the family's 0.164 stem; the gain is the shape the operator
asked for.

The ampersand_ampersand ligature is a composite of ampersand plus a right-half
part, so after the swap its left half follows the new shape. Fira's own
ss03 ligature variant carries a matching right half, so the default ligature
is replaced wholesale by ampersand_ampersand.liga.ss03 (whose left component
is the already-scaled ampersand.ss03), and its own contours are scaled about
their own centre by the same factor, so each half keeps its cell position and
reads like the single glyph beside it.

The ss03 feature becomes a no-op after this; it stays in the feature set.
"""

import copy

TARGET_W = 1.009   # the old default's ink width, x-height units


def contour_span(glyph) -> tuple[float, float]:
    xs = [p.x for c in glyph.contours for p in c.points]
    return min(xs), max(xs)


def scale_contours_x(contours, centre, k) -> None:
    for contour in contours:
        for point in contour.points:
            point.x = centre + (point.x - centre) * k


def apply(fonts, designspace) -> None:
    for font in fonts:
        xh = font.info.xHeight
        target_units = TARGET_W * xh

        ss = font["ampersand.ss03"]
        x0, x1 = contour_span(ss)
        width = x1 - x0
        centre = (x0 + x1) / 2
        k = target_units / width
        scale_contours_x(ss.contours, centre, k)

        # the default ampersand becomes the scaled traditional form
        font["ampersand"].contours = copy.deepcopy(ss.contours)

        # the default ligature becomes Fira's ss03 ligature, whose left
        # component is the scaled ampersand.ss03; its own contours (the right
        # half) scale about their own centre by the same factor
        liga = font["ampersand_ampersand.liga"]
        src = font["ampersand_ampersand.liga.ss03"]
        liga.contours = copy.deepcopy(src.contours)
        liga.components = [copy.deepcopy(c) for c in src.components]
        cx0, cx1 = contour_span(liga)
        ccentre = (cx0 + cx1) / 2
        scale_contours_x(liga.contours, ccentre, k)

        print(f"  {font.info.styleName}: & -> traditional (ss03), "
              f"x-scale {k:.3f} to {TARGET_W:.3f} xh")
