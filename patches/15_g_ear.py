"""Bring the g's ear down to its bowl, so the letter's height stops moving.

Fira draws the single-storey g with an ear that ramps up past the bowl: the
topmost part of the glyph is a sliver 0.068 xh above the bowl in Light, 0.081
in Regular, 0.125 in Bold, and only about 0.06 xh wide. At a terminal's 15pt
(em 20px, x-height 11px) that is a 0.9px tall, 0.7px wide splinter. Whether it
pixels at all depends on the rasterizer's phase, so the g's apparent height
changes with the size and the o, whose round top is at 1.021 xh, looks taller
than the g at some sizes and level at others.

Measured, in x-height units:

    o top                     1.021
    g bowl apex               1.018 (Light), 1.030 (Bold)
    g ear tip                 1.086 (Light), 1.155 (Bold)
    the reference g top            1.018, a solid flat shelf, no ear

the reference's g has no thin feature above the bowl: its top is the bowl apex, level
with the o, and the ear is a solid block whose top sits below that. So the ear
here goes flat at the bowl apex: the ramp's three leading points take the apex's
y, which turns the top edge into a solid shelf from the apex to the right side.
The g then reads at its full height at every size, and level with the o, which
is the relationship the reference has.

The larger fix in the same direction is hinting: the reference ships ttfautohint's
output (prep, cvt, gasp, 906 instructed glyphs), our builds carry no hinting at
all, so at small sizes we take whatever the renderer does. That is a build
change, not a patch.
"""

from ufoLib2.objects import Point

# how far the shelf may stay above the bowl apex, as a fraction of x-height
# units. Zero is the reference's relationship; anything under 0.1 xh is a coin flip
# at 15pt and not worth keeping.
RISE = 0.0


def outer(glyph) -> "Contour":
    return max(glyph.contours, key=lambda c: len(c.points))


def ear_run(contour, xh) -> tuple[int, float]:
    """Count the ear's leading off-curve points and return the bowl apex's y."""
    apex = next(i for i, p in enumerate(contour.points[1:], start=1) if p.type is not None)
    run = contour.points[:apex]
    if any(p.type is not None for p in run[1:]):
        raise ValueError("g: the ear run holds an on-curve point")
    if run[0].x < contour.points[apex].x:
        raise ValueError("g: the ear run does not sit right of the bowl apex")
    return apex, contour.points[apex].y + RISE * xh


def apply(fonts, designspace) -> None:
    for font in fonts:
        if "g" not in font:
            continue
        glyph = font["g"]
        xh = font.info.xHeight
        contour = outer(glyph)
        apex, y = ear_run(contour, xh)
        tip = contour.points[0].y
        for point in contour.points[:apex]:
            point.y = round(y)
        print(f"  {font.info.styleName}: g ear {tip / xh:.3f} -> {round(y) / xh:.3f} "
              f"(bowl apex {contour.points[apex].y / xh:.3f}), {apex} points levelled")
