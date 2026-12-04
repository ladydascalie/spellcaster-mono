"""Metrics pass: adopt the target's proportions.

advance      0.600 -> 0.640 em   (1200 -> 1280 at upem 2000)
x-height     0.525 -> 0.550 em   (1050 -> 1100)
line box     1.200 -> 1.380 em   (2400 -> 2760)
family       Fira Code -> Spellcaster Mono

Uppercase and digits keep Fira's 0.687 em cap height. The reference is 0.700, a
1.9% difference worth 26 units, and scaling capitals to reach it would drag
their crossbars out of position. Not worth the distortion.

The x-height warp is piecewise: everything below the old x-height stretches,
everything above it shifts up by the same amount. Overshoots and ascenders keep
their relative size, so curves do not kink at the join.

The advance grows by the same ratio for every glyph, but the ink moves in one
of three ways, because a wider cell is not the same thing for every glyph:

  * ink that leaves the cell is scaled about x=0. Fira's calt ligatures draw a
    whole two or three character sequence inside one cell, with the earlier
    characters at negative x, and scaling about the origin keeps every
    character in its band.
  * ink that fills the cell is scaled about the glyph centre, so a box drawing
    rule or a block still butts against its neighbour.
  * everything else is translated to stay centred, which keeps sidebearings in
    absolute units instead of scaling them.
"""

import unicodedata

from fontTools.pens.boundsPen import BoundsPen

XH_OLD = 1050
XH_NEW = 1100
ADV_OLD = 1200
ADV_NEW = 1280
ASC_OLD, DESC_OLD = 1887, 513
LINE_NEW = 2760
FAMILY = "Spellcaster Mono"
FULL_BLEED = 0.95

KEEP_HEIGHT = {"Lu", "Lt", "Nd"}  # capitals and digits: cap height, untouched


def warped(y: float) -> float:
    if y <= 0:
        return y
    if y >= XH_OLD:
        return y + (XH_NEW - XH_OLD)
    return y * XH_NEW / XH_OLD


def grows(glyph) -> bool:
    """True when the glyph lives in the x-height band and should stretch."""
    if not glyph.unicodes:
        return True  # ligatures and unencoded glyphs follow their components
    return unicodedata.category(chr(glyph.unicodes[0])) not in KEEP_HEIGHT


def ink_box(glyph, glyphs):
    pen = BoundsPen(glyphs)
    glyph.draw(pen)
    return pen.bounds


def place(glyph, box) -> None:
    """Move the ink into the wider cell. Zero-width glyphs stay put."""
    old, new = glyph.width, round(glyph.width * ADV_NEW / ADV_OLD)
    if not old:
        return
    ratio = new / old
    x0, _, x1, _ = box
    if x0 < 0 or x1 > old:
        def move(x):
            return x * ratio
    elif (x1 - x0) > FULL_BLEED * old:
        centre = old / 2

        def move(x):
            return new / 2 + (x - centre) * ratio
    else:
        shift = (new - old) / 2

        def move(x):
            return x + shift

    for contour in glyph.contours:
        for point in contour.points:
            point.x = move(point.x)
    for component in glyph.components:
        xx, xy, yx, yy, dx, dy = component.transformation
        component.transformation = (xx, xy, yx, yy, move(dx), dy)
    for anchor in glyph.anchors:
        anchor.x = move(anchor.x)
    glyph.width = new


def apply(fonts, designspace) -> None:
    for font in fonts:
        glyphs = {g.name: g for g in font}
        for glyph in font:
            box = ink_box(glyph, glyphs) if (glyph.contours or glyph.components) else None
            if box is not None:
                place(glyph, box)
            else:
                glyph.width = round(glyph.width * ADV_NEW / ADV_OLD)
            if grows(glyph):
                for contour in glyph.contours:
                    for point in contour.points:
                        point.y = warped(point.y)
                for anchor in glyph.anchors:
                    anchor.y = warped(anchor.y)

        info = font.info
        info.familyName = FAMILY
        info.xHeight = XH_NEW
        ascent = round(LINE_NEW * ASC_OLD / (ASC_OLD + DESC_OLD))
        info.openTypeHheaAscender = ascent
        info.openTypeHheaDescender = ascent - LINE_NEW
        info.openTypeHheaLineGap = 0
        info.openTypeOS2TypoAscender = ascent
        info.openTypeOS2TypoDescender = ascent - LINE_NEW
        info.openTypeOS2TypoLineGap = 0
        info.openTypeOS2WinAscent = ascent
        info.openTypeOS2WinDescent = LINE_NEW - ascent

    for instance in designspace.instances:
        style = instance.styleName
        instance.familyName = FAMILY
        instance.name = f"{FAMILY} {style}"
        instance.postScriptFontName = f"{FAMILY.replace(' ', '')}-{style}"
