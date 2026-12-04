"""Give k the reference's junction, scaled by weight.

Fira's k arms converge on one point 21 units from the stem, so the counter
between arm and leg is a sharp V pointing at the stem. The reference's k instead
springs the arm and the leg from shelves at the stem, with the notch opening
rightward from a corner between them.

Measured on the reference Regular and Bold (x-height units, offsets from the stem's
right edge):

    stem          0.164        0.229
    arm/leg       0.19         0.267     = 1.165 x stem
    shelf band    0.145        0.202     = 0.88 x stem
    shelf length  0.18         0.122
    corner        (0.306,0.516)  (0.305,0.516)   fixed
    slopes        arm 0.76/0.79  0.71/0.77, leg 0.73/0.77  0.68/0.73

So the junction's proportions are functions of the master's own stem width:
the strokes thicken with the weight, the shelf band widens with it, the corner
stays put. The first cut of this patch used the Regular fractions at every
weight, and at Bold the thin diagonals drowned against the fat stem.

Everything is anchored at each master's own stem (position, width, top flag),
so the drawing follows the weight and interpolation stays valid. The two
contours Fira used become one merged contour of 13 points.
"""

from ufoLib2.objects import Contour, Point

CORNER_X = 0.306     # notch corner, right of the stem's right edge
CORNER_Y = 0.516     # notch corner height
THICKNESS = 1.165    # arm and leg thickness, x stem width
BAND = 0.88          # shelf band height, x stem width
SHELF_BASE = 0.18    # shelf length at stem width 0.164
SHELF_SLOPE = 0.892  # shelf length shrink per unit of stem growth
W_REG = 0.164        # the reference Regular's stem width, the reference point


def apply(fonts, designspace) -> None:
    for font in fonts:
        if "k" not in font:
            continue
        glyph = font["k"]
        stem = next(c for c in glyph.contours if len(c.points) == 4)
        (top_r, top_l, bot_l, bot_r) = [(p.x, p.y) for p in stem.points]
        x_s0, x_s1 = bot_l[0], bot_r[0]
        xh = font.info.xHeight
        w = (x_s1 - x_s0) / xh          # this master's stem width
        dw = w - W_REG                  # distance from the reference weight

        corner_x = CORNER_X * xh
        corner_y = CORNER_Y * xh
        band = BAND * w * xh
        y_u = corner_y + band / 2
        y_l = corner_y - band / 2
        thickness = THICKNESS * w * xh
        shelf = max(0.05, SHELF_BASE - SHELF_SLOPE * dw) * xh

        # diagonal slopes, dx per dy, steepening with weight
        arm_top = 0.76 - 0.72 * dw
        under = 0.79 - 0.35 * dw
        leg_in = 0.77 - 0.66 * dw
        leg_out = 0.73 - 0.74 * dw

        cap_r = corner_x + (xh - corner_y) * under
        cap_l = shelf + (xh - y_u) * arm_top
        foot_r = corner_x + corner_y * leg_in
        foot_l = shelf + y_l * leg_out

        contour = Contour()
        contour.points = [
            Point(round(x_s1 + cap_r), round(xh), type="line"),
            Point(round(x_s1 + corner_x), round(corner_y), type="line"),
            Point(round(x_s1 + foot_r), 0, type="line"),
            Point(round(x_s1 + foot_l), 0, type="line"),
            Point(round(x_s1 + shelf), round(y_l), type="line"),
            Point(round(x_s1), round(y_l), type="line"),
            Point(round(x_s1), 0, type="line"),
            Point(round(x_s0), 0, type="line"),
            Point(round(x_s0), round(top_l[1]), type="line"),
            Point(round(x_s1), round(top_r[1]), type="line"),
            Point(round(x_s1), round(y_u), type="line"),
            Point(round(x_s1 + shelf), round(y_u), type="line"),
            Point(round(x_s1 + cap_l), round(xh), type="line"),
        ]
        glyph.contours = [contour]
        print(f"  k: stem w {w:.3f} -> strokes {thickness/xh:.3f}, band "
              f"{band/xh:.3f}, shelf {shelf/xh:.3f}, corner +{round(corner_x)}")
