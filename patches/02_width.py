"""Width rebalance, stage one: fill the cell like the reference does.

Fira leaves a lot of air in the cell. Its mean lowercase ink width is 0.803
x-height units against the reference's 0.857. The reference is not drawing longer arms,
it is drawing wider: its stems measure 0.167 x-height against Fira's 0.153.

So the whole glyph is stretched horizontally about its own centre. That shrinks
both sidebearings equally, keeps the advance untouched, and lands stem
thickness at 0.164 x-height, within 2% of the reference's 0.167.

Two classes of glyph are left exactly as Fira drew them:

  * full-bleed glyphs, whose ink already fills the cell. Box drawing and block
    elements must butt together between cells, and stretching them pulls the
    joins apart.
  * glyphs whose ink leaves the advance box. Fira's calt ligatures draw a whole
    two or three character sequence inside one cell, with the earlier
    characters' ink at negative x. Stretching those about the glyph's centre
    extends them further out of the cell.

Composites only translate: their base glyphs are already stretched, so scaling
the component transform as well would stretch them twice.

Outliers after this pass, left for shape work: w and g are still too wide,
l and r still too narrow.
"""

from fontTools.pens.boundsPen import BoundsPen

STRETCH = 1.068  # mean lowercase ink 0.803 -> 0.857 x-height, matching the reference
FULL_BLEED = 0.95  # ink this wide already fills the cell


def ink_box(glyph, glyphs):
    pen = BoundsPen(glyphs)
    glyph.draw(pen)
    return pen.bounds


def apply(fonts, designspace) -> None:
    for font in fonts:
        glyphs = {g.name: g for g in font}
        stretched = skipped = 0
        for glyph in font:
            centre = glyph.width / 2
            box = ink_box(glyph, glyphs) if glyph.components or glyph.contours else None
            if not centre or box is None:
                continue
            x0, _, x1, _ = box
            if x0 < 0 or x1 > glyph.width or (x1 - x0) > FULL_BLEED * glyph.width:
                skipped += 1
                continue
            stretched += 1
            for contour in glyph.contours:
                for point in contour.points:
                    point.x = centre + (point.x - centre) * STRETCH
            for component in glyph.components:
                xx, xy, yx, yy, dx, dy = component.transformation
                component.transformation = (xx, xy, yx, yy,
                                            centre + (dx - centre) * STRETCH, dy)
            for anchor in glyph.anchors:
                anchor.x = centre + (anchor.x - centre) * STRETCH
        print(f"  stretched {stretched} glyphs, left {skipped} alone")
