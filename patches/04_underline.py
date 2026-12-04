"""Lift the underscore onto the baseline.

Fira hangs the underscore below the baseline, so in a name like SOME_CONSTANT
the bar floats under the letters instead of joining them. At the Regular
instance it sits 0.195 x-height down. The reference puts the bar's top edge exactly
on the baseline:

             top    bottom
    Fira     -215      -362
    Reference      0       -74

Thickness and width already agree closely, so only the position changes. The
bar is moved by measuring, not by a hardcoded offset: the bar's top edge is the
highest point below the baseline, and everything at or below it moves up by
that amount.

Only glyphs whose name carries the underscore token are touched. rhoStrokeSymbol
and uniEE01 also draw a bar below the baseline, and a rho's stroke is not an
underscore. underscoredbl is excluded by the same rule: its upper bar already
sits on the baseline, so lifting the lower one would stack them.

The points are lifted rather than the contour, because in numbersign_underscore
the bar is welded to the hash: one contour holds the hash above the baseline and
the bar below it. Moving the whole contour would drag the hash down.

The plan is taken from the light master and applied by contour index, because
the two masters disagree on bar thickness: 117 units in Light, 248 in Bold, and
a per-master test would lift the bar at one weight and not the other.
"""

XH = 1100
FLAT = 0.25 * XH  # a bar is thinner than this, 248 at the Bold master
WIDE = 0.5 * XH   # and wider than this
TOKEN = "underscore"


def bar_top(contour) -> float | None:
    """Top y of the bar this contour holds, or None when it holds no bar."""
    ys = [p.y for p in contour.points]
    if not any(y < 0 for y in ys):
        return None
    top = max(y for y in ys if y < 0)
    xs = [p.x for p in contour.points if p.y <= top]
    if top - min(ys) > FLAT or max(xs) - min(xs) < WIDE:
        return None
    return top


def bar_indexes(glyph) -> list[int]:
    if TOKEN not in glyph.name.split(".")[0].split("_"):
        return []
    return [i for i, c in enumerate(glyph.contours) if bar_top(c) is not None]


def apply(fonts, designspace) -> None:
    plans = {g.name: bar_indexes(g) for g in fonts[0]}
    counts = [{g.name: len(g.contours) for g in font} for font in fonts]
    agreed = [name for name, idx in plans.items()
              if idx and all(c.get(name) == counts[0].get(name) for c in counts)]

    for font in fonts:
        for name in agreed:
            glyph = font[name]
            for i in plans[name]:
                contour = glyph.contours[i]
                top = bar_top(contour)
                for point in contour.points:
                    if point.y <= top:
                        point.y -= top

    print(f"  lifted {len(agreed)} underscore bars: {' '.join(sorted(agreed))}")
