"""Add the Braille Patterns block, U+2800..=U+28FF.

btop's graphs are Braille cells, and so is every terminal sparkline that draws
with the 8-dot block. Fira Code ships no Braille, so those cells fall through
to a fallback face (DejaVu Sans) whose braille advance is 0.732 em, wider than
our 0.640 em cell: a viewer that lays text down cell by cell gets a smeared,
drifting graph. Carrying the block at our own advance fixes that at the font.

Every pattern is a 4-point rectangle per lit dot, in a fixed order, the same in
both masters so interpolation stays valid. U+2800 is the blank Braille cell and
carries no contour at all.

The geometry follows the 2 by 4 dot grid `pkg/ui/terminal/cell_art.blood`
(`ca_braille_art`) draws for a terminal cell: sub-cell width cw/2, sub-cell
height ch/4, dot diameter 0.7 of the smaller, each dot centred in its sub-cell.
The cell is the one the block elements already cover: x 0..1280 across the
advance, y -600..1850, the extent of U+2588 FULL BLOCK, so a Braille graph
stands on the same box as the box-drawing rules around it.
"""

import math

from ufoLib2.objects import Contour, Glyph, Point

UPM = 2000
ADV = 1280          # the cell advance every glyph in the font is drawn on
CELL_X0 = 0
CELL_X1 = 1280
CELL_Y0 = -600      # U+2588 FULL BLOCK bbox in the built Regular
CELL_Y1 = 1850
DOT_RATIO = 0.7     # dot diameter over the smaller sub-cell, ca_braille_art

# Bit -> (column, row). Row 0 is the top row of the cell, as in cell_art.
DOT_COLS = (0, 0, 0, 1, 1, 1, 0, 1)
DOT_ROWS = (0, 1, 2, 0, 1, 2, 3, 3)


def rect(x0: int, y0: int, x1: int, y1: int) -> Contour:
    contour = Contour()
    contour.points = [
        Point(x0, y0, type="line"),
        Point(x0, y1, type="line"),
        Point(x1, y1, type="line"),
        Point(x1, y0, type="line"),
    ]
    return contour


def dot_box(bit: int) -> tuple[int, int, int, int]:
    """The rectangle of one Braille dot, in font units."""
    cw = CELL_X1 - CELL_X0
    ch = CELL_Y1 - CELL_Y0
    sub_w = cw / 2.0
    sub_h = ch / 4.0
    base = min(sub_w, sub_h)
    d = base * DOT_RATIO
    half = d / 2.0
    cx = CELL_X0 + (DOT_COLS[bit] + 0.5) * sub_w
    # Row 0 is the top row: measure down from the cell's top edge.
    cy = CELL_Y1 - (DOT_ROWS[bit] + 0.5) * sub_h
    x0 = round(cx - half)
    x1 = round(cx + half)
    y0 = round(cy - half)
    y1 = round(cy + half)
    return x0, y0, x1, y1


def braille_glyph(cp: int) -> Glyph:
    mask = cp - 0x2800
    name = f"uni{cp:04X}"
    glyph = Glyph(name=name, unicodes=[cp])
    glyph.width = ADV
    for bit in range(8):
        if mask & (1 << bit):
            x0, y0, x1, y1 = dot_box(bit)
            glyph.contours.append(rect(x0, y0, x1, y1))
    return glyph


def apply(fonts, designspace) -> None:
    added = 0
    for font in fonts:
        have = {cp for g in font for cp in g.unicodes}
        for cp in range(0x2800, 0x2900):
            if cp in have:
                continue
            font[braille_glyph(cp).name] = braille_glyph(cp)
        added = added or 1
    print(f"  +256 braille glyphs, U+2800..=U+28FF, advance {ADV}")