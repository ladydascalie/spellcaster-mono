"""Redraw w on the reference's construction.

The operator finds w narrow and hard to read. Measured, the narrowness is not
the real fault: 06_squeeze pulled w to the reference's ink width (0.933 vs
their 0.936) but compressed every diagonal on the way, leaving the strokes at
0.110 xh against the reference's 0.151 and the family's 0.164. Pristine Fira
was already thin here (0.125); the squeeze made it worse.

The reference's w shares our topology exactly (flat valley cuts, crossed
middle strokes with a flat cap), so this is a proportion swap, measured per
weight of the reference (Light / Regular / Bold):

    ink width       0.909 / 0.936 / 0.986   ours matches at Regular already
    stroke run      0.117-0.187 / 0.143-0.187 / 0.206-0.212
    top flat        0.144 / 0.169 / 0.233 of the ink width
    outer lean      0.151 / 0.151 / 0.153   constant
    inner lean      0.117 / 0.111 / 0.098   the outer stroke tapers
    cap height      0.711 / 0.704 / 0.713   constant 0.71
    cap width       0.046 / 0.051 / 0.087
    crossing N      0.453 / 0.382 / 0.316   falls as the strokes thicken
    valley V        0.122 / 0.138 / 0.222

The middle cap sits at 0.71 x-height in every weight; ours had it at 0.873,
which is why the peak crowded the terminals. The crossing falls with weight
because the thickening strokes close the middle notch from below.

The build solves each master from its own envelope: outer stroke drawn with
the constant lean, inner edge tapering by the reference's lean difference,
the middle stroke's slope solved so the crossing lands on the centre line at
N, and the foot/valley cuts close off the solved run. Straight lines: ours
keeps Fira's straight-stroke character; the reference's outer-edge curves are
a fraction of a pixel of ease and are not adopted.

wacute, wcircumflex, wdieresis, wgrave and uni051D are components of w with
no offset and follow automatically.

Those constants are the reference's own, so they carry its absolute stroke
thickness. Copied onto a heavier master they leave w light, and that is what
the operator saw at Bold: our Bold master's n stem is 0.306 xh against the
reference Bold's 0.229, so the reference's Bold row drew w at a 0.200
mid-height run where the family runs 0.306, and at an ink area 0.83 of the
o's where the reference holds about 1.09 in every weight.

The Bold row is solved for our master instead. The thickness constants take
the reference's weight ratio (top flat 0.233 -> 0.297 of the ink width, cap
0.087 -> 0.140) and the crossing and the valley continue the reference's own
fall and rise past its Bold (N 0.316 -> 0.250, V 0.222 -> 0.300). That puts w
at 0.99 of the o's ink area, its outer stroke at 0.25 and its middle stroke at
0.22 at mid-height, against 0.20 and 0.21 in the reference Bold, with the ink
width unchanged at 0.978.

The middle stroke sets the ceiling: past a 0.30 top flat the valley's notch
closes and w reads as a block. Light keeps the reference's absolute
constants. Our Light stem is 0.120 against the reference's 0.133, so that row
already sits above its master's weight, and thinning it would cost the
legibility this patch exists to restore.
"""

from ufoLib2.objects import Contour, Point

# per-weight-class constants, measured from the reference (see docstring)
CLASS = {
    "Light": dict(f=0.144, lean=0.151, lean_i=0.117,
                  A=0.711, capw=0.046, N=0.453, V=0.122),
    "Bold":  dict(f=0.297, lean=0.153, lean_i=0.060,
                  A=0.713, capw=0.140, N=0.250, V=0.300),
}


def envelope(glyph, xh) -> tuple[float, float, float]:
    """Outer-top left and right x, and the centre, in x-height units."""
    tops = [p.x for c in glyph.contours for p in c.points
            if p.y == max(q.y for r in glyph.contours for q in r.points)]
    return min(tops) / xh, max(tops) / xh, (min(tops) + max(tops)) / 2 / xh


def build(glyph, k, xh) -> Contour:
    L, R, C = envelope(glyph, xh)
    A, capw, N, V = k["A"], k["capw"], k["N"], k["V"]
    f = k["f"] * (R - L)
    lean, lean_i = k["lean"], k["lean_i"]

    # the valley vertex sits where the outer stroke's tapered inner edge ends
    P3x = L + f + lean_i * (1 - V)
    # the middle stroke's slope solves so the crossing lands on the centre
    # line at N, with the cap the reference's width
    s = (C - P3x - capw / 2) / (A - V)
    if s <= 0:
        raise ValueError(f"w: slope collapsed ({s:.3f}); constants do not close")
    cl = P3x + s * (A - V)          # cap left
    # the middle stroke's right edge meets the baseline inside the foot cut
    P7 = P3x - s * V + (C - P3x - s * (N - V))
    if P7 <= L + lean:
        raise ValueError(f"w: foot cut collapsed ({P7:.3f} <= {L + lean:.3f})")

    pts = [
        (R - lean, 0),        # right foot, right end
        (2 * C - P7, 0),      # right foot, left end
        (C, N),               # crossing
        (P7, 0),              # left foot, right end
        (L + lean, 0),        # left foot, left end
        (L, 1),               # outer-left top, outer edge
        (L + f, 1),           # top flat, inner end
        (P3x, V),             # valley vertex
        (cl, A),              # cap left
        (2 * C - cl, A),      # cap right
        (2 * C - P3x, V),     # valley vertex, right
        (R - f, 1),           # top flat, outer-right inner end
        (R, 1),               # outer-right top, outer edge
    ]
    contour = Contour()
    contour.points = [Point(round(x * xh), round(y * xh), type="line")
                      for x, y in pts]
    return contour


def apply(fonts, designspace) -> None:
    for font in fonts:
        style = font.info.styleName
        if style not in CLASS:
            print(f"  {style}: no w constants, skipped")
            continue
        glyph = font["w"]
        xh = font.info.xHeight
        contour = build(glyph, CLASS[style], xh)
        glyph.contours = [contour]
        xs = [p.x / xh for p in contour.points]
        print(f"  {style}: w rebuilt, ink {min(xs):.3f}..{max(xs):.3f} "
              f"(w {max(xs) - min(xs):.3f})")
