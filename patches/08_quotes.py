"""Enlarge the straight quotes to the reference's size.

The operator found ' and " too small. Measured in x-height units:

              ours               the reference
    band      0.910 .. 1.385     0.840 .. 1.455
    height    0.475              0.615
    ' width   0.204              0.233
    " width   0.529              0.658

Fira tucks the straight quotes inside the ascender; the reference lets them poke
above it and reach further down. The curly quote family is already within 8%
of the reference and is left alone.

Treatment: remap the vertical band (0.910..1.385 -> 0.840..1.455, scale
1.295), then widen the ink about its own centre, quotesingle by the width
ratio 1.142 and quotedbl by 1.244, so the two marks spread apart. The same
transform applies to both masters, so interpolation holds.
"""

BAND_OLD = (0.910, 1.385)
BAND_NEW = (0.840, 1.455)
WIDTH_RATIO = {"quotesingle": 1.142, "quotedbl": 1.244}


def apply(fonts, designspace) -> None:
    scale = (BAND_NEW[1] - BAND_NEW[0]) / (BAND_OLD[1] - BAND_OLD[0])

    def lift(y: float, xh: float) -> float:
        frac = y / xh
        return xh * (BAND_NEW[0] + (frac - BAND_OLD[0]) * scale)

    for font in fonts:
        xh = font.info.xHeight
        for name, ratio in WIDTH_RATIO.items():
            glyph = font[name]
            xs = [p.x for c in glyph.contours for p in c.points]
            centre = (min(xs) + max(xs)) / 2
            for contour in glyph.contours:
                for point in contour.points:
                    point.y = lift(point.y, xh)
                    point.x = centre + (point.x - centre) * ratio
        print(f"  quotes: band {BAND_OLD} -> {BAND_NEW} (x{scale:.3f}), "
              f"widths x{WIDTH_RATIO['quotesingle']}/x{WIDTH_RATIO['quotedbl']}")
