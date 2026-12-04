"""Pull the width outliers into line.

After the global stretch, mean ink matches the reference but six glyphs still sit out
of band. Measured in x-height units:

    w  1.098  vs the reference 0.936   too wide
    g  0.949  vs 0.840            too wide
    s  0.831  vs 0.758            too wide
    x  0.949  vs 0.891            too wide
    l  0.861  vs 0.967            too narrow
    r  0.825  vs 0.918            too narrow

Scaling these whole glyphs would fix the width and then thin or fatten their
stems, because a stem is a vertical stroke and horizontal scaling changes exactly
that. So the movement is applied with a falloff: points at the glyph's outer
extremes move most, points near the centre do not move at all. The arms, tails
and hooks change; the stems keep their weight.

    x' = centre + dx * (1 - amount * (|dx| / maxdx)^2)

Each glyph names the sides it moves. w, s and x are squeezed from both sides,
which steepens their diagonals. g is squeezed from the right only, which pulls
in the descender hook without touching the bowl. l and r are extended, which
lengthens a serif and an arm.
"""

from ufoLib2.objects import Point

SQUEEZE = {
    # glyph: (amount, sides)   positive narrows, negative widens
    "w": (0.15, "both"),
    "s": (0.09, "both"),
    "x": (0.07, "both"),
    "g": (0.22, "right"),
    "l": (-0.14, "both"),
    "r": (-0.13, "both"),
}


def apply(fonts, designspace) -> None:
    for font in fonts:
        for name, (amount, sides) in SQUEEZE.items():
            if name not in font:
                continue
            glyph = font[name]
            centre = glyph.width / 2
            span = max((abs(p.x - centre) for c in glyph.contours for p in c.points),
                       default=0)
            if not span:
                continue
            for contour in glyph.contours:
                for point in contour.points:
                    dx = point.x - centre
                    if sides == "left" and dx > 0:
                        continue
                    if sides == "right" and dx < 0:
                        continue
                    t = abs(dx) / span
                    point.x = centre + dx * (1 - amount * t * t)
            print(f"  {name}: squeezed {amount:+.2f} from {sides}")
