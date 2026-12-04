"""Square dots.

Fira Code draws every dot as a circle: 12 points, all curves. The reference draws
them as rectangles. That roundness is a loud tell at code size, and squaring a
circle at the same size makes it 27% heavier, so the rectangle is also smaller:

    width  0.251 x-height  (was 0.309)
    height 0.269 x-height

A contour is a dot when three things hold:

  * the glyph name carries a dot token (period, comma, colon, semicolon,
    exclam, question, i, j, ij, ellipsis, dot, periodcentered), so counters
    inside eight, g, percent and the emoji glyphs are never touched;
  * it is drawn only with curves, which excludes stems and brackets;
  * it fits inside half an x-height;
  * it does not sit inside another contour, which is what separates a dot from
    a counter: the hole in eight, g or percent is enclosed, i's dot is not.
    Winding cannot be used here: Fira draws i's dot one way in the Light master
    and the other way in Bold.

Comma and semicolon draw the dot and the tail as one contour, so the tail
contour is replaced by a rectangle plus a straight tail and the rest of the
glyph is squared normally.

Both masters must agree on the dot count per glyph, otherwise the glyph is left
alone: a mismatched point count breaks interpolation.
"""

from ufoLib2.objects import Contour, Point

XH = 1100
DOT_W = 276
DOT_H = 296
SNAP = 0.06 * XH
TAIL_DEPTH = -380
TAILED = {"comma", "semicolon"}
DOT_TOKENS = {"period", "comma", "colon", "semicolon", "exclam", "question",
              "i", "j", "ij", "ellipsis", "dot", "periodcentered"}


def tokens(name: str) -> set[str]:
    return {t for t in name.replace("-", "_").split(".") for t in t.split("_") if t}


def signed_area(contour) -> float:
    pts = [(p.x, p.y) for p in contour.points]
    total = 0.0
    for i, (x1, y1) in enumerate(pts):
        x2, y2 = pts[(i + 1) % len(pts)]
        total += x1 * y2 - x2 * y1
    return total / 2


def inside(point: tuple[float, float], contour) -> bool:
    """Even-odd ray cast over the contour's point polygon."""
    x, y = point
    pts = [(p.x, p.y) for p in contour.points]
    hit = False
    for i, (x1, y1) in enumerate(pts):
        x2, y2 = pts[(i + 1) % len(pts)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def is_dot(contour, others) -> bool:
    if "line" in {p.type for p in contour.points}:
        return False
    xs = [p.x for p in contour.points]
    ys = [p.y for p in contour.points]
    if max(xs) - min(xs) > 0.5 * XH or max(ys) - min(ys) > 0.5 * XH:
        return False
    centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    return not any(inside(centre, other) for other in others)


def dot_indexes(glyph) -> list[int]:
    if not (tokens(glyph.name) & DOT_TOKENS) or not glyph.contours:
        return []
    contours = list(glyph.contours)
    return [i for i, c in enumerate(contours)
            if is_dot(c, [o for j, o in enumerate(contours) if j != i])]


def tail_index(glyph) -> int | None:
    for i, contour in enumerate(glyph.contours):
        if min(p.y for p in contour.points) < -100:
            return i
    return None


def rect(x0: float, y0: float, x1: float, y1: float) -> Contour:
    contour = Contour()
    contour.points = [
        Point(x0, y0, type="line"),
        Point(x0, y1, type="line"),
        Point(x1, y1, type="line"),
        Point(x1, y0, type="line"),
    ]
    return contour


def squared(contour) -> Contour:
    xs = [p.x for p in contour.points]
    ys = [p.y for p in contour.points]
    cx = (min(xs) + max(xs)) / 2
    cy = DOT_H / 2 if min(ys) < SNAP else (min(ys) + max(ys)) / 2
    return rect(cx - DOT_W / 2, cy - DOT_H / 2, cx + DOT_W / 2, cy + DOT_H / 2)


def square_tail(glyph, index: int) -> None:
    """Rectangle plus a straight tail, in place of Fira's round comma."""
    cx = glyph.width / 2
    x0, x1 = cx - DOT_W / 2, cx + DOT_W / 2
    tail = Contour()
    tail.points = [
        Point(x1, 0, type="line"),
        Point(x1 - 150, TAIL_DEPTH, type="line"),
        Point(x0 - 88, TAIL_DEPTH, type="line"),
        Point(x1 - 122, 0, type="line"),
    ]
    glyph.contours[index] = rect(x0, 0, x1, DOT_H)
    glyph.contours.insert(index + 1, tail)


def apply(fonts, designspace) -> None:
    # Plan from the light master and apply the same indexes to every master:
    # interpolation needs identical point counts, and the source is not
    # consistent about winding, so per-master planning drifts apart.
    plans = {g.name: dot_indexes(g) for g in fonts[0]}
    counts = [{g.name: len(g.contours) for g in font} for font in fonts]
    agreed = [name for name, idx in plans.items()
              if idx and all(c.get(name) == counts[0].get(name) for c in counts)]

    for font in fonts:
        # Tailed glyphs first and unconditionally: comma fails the dot test,
        # because its dot and its tail are one contour.
        for name in TAILED:
            if name not in font:
                continue
            glyph = font[name]
            if (i := tail_index(glyph)) is None:
                continue
            square_tail(glyph, i)
            for j in dot_indexes(glyph):
                glyph.contours[j] = squared(glyph.contours[j])
        for name in agreed:
            if name in TAILED:
                continue
            glyph = font[name]
            for i in plans[name]:
                glyph.contours[i] = squared(glyph.contours[i])

    skipped = [n for n, idx in plans.items() if idx and n not in agreed]
    print(f"  squared dots in {len(agreed)} glyphs")
    if skipped:
        print(f"  skipped (masters disagree): {' '.join(sorted(skipped))}")
