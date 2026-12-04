"""Add Nerd Font icons, harvested from the NF build of the target font.

The operator's design target exists twice: the reference Custom (plain) and
The reference Custom Nerd Font (the same outlines plus the Nerd Fonts patch). The
patched variant is the one the operator runs, so the icons come in by default.

Source: SPELLCASTER_NERD (a local Nerd Fonts TTF, upem 1000). Ours is upem 2000, so
every icon scales by 2 on the way in. All 3,691 icons are simple contours (no
composites) at advance 640/1000 = 0.64 em, exactly our cell, so nothing is
repositioned: scale about the origin, copy, map the codepoint.

Only glyphs whose codepoint falls in the private use area (U+E000-U+F8FF) and
is unmapped here are copied. That skips NF's letterform remaps (its build maps
'g' to g.ss04; ours carries its own single-storey-g decision via cv02) and the
~6,900 md-* glyphs NF's build keeps without a cmap entry, which are dead weight
in the source font.

Icons we already cover keep ours: powerline (E0A0-E0B3) and Fira's E000-E003,
EE00-EE0B. NF's versions of those replace nothing.
"""

import os
import pathlib

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from ufoLib2.objects import Glyph

SOURCE = (pathlib.Path.home() / os.environ.get("SPELLCASTER_NERD",
          ".local/share/fonts/reference/reference-NerdFont-Regular.ttf"
          ).lstrip("/"))
UPM_SRC = 1000


class QuadToCubic(BasePen):
    """Draws TTF glyphs as cubics: every quad becomes an exact cubic. BasePen
    splits quad chains at their implied on-curve midpoints, so each segment is
    a single quad; the cubic's controls sit at the thirds."""

    def __init__(self, out, scale):
        super().__init__(None)
        self.out = out
        self.scale = scale

    def _moveTo(self, p):
        self.out.moveTo((p[0] * self.scale, p[1] * self.scale))

    def _lineTo(self, p):
        self.out.lineTo((p[0] * self.scale, p[1] * self.scale))

    def _curveToOne(self, a, b, c):
        self.out.curveTo((a[0] * self.scale, a[1] * self.scale),
                         (b[0] * self.scale, b[1] * self.scale),
                         (c[0] * self.scale, c[1] * self.scale))

    def _closePath(self):
        self.out.closePath()

    def _qCurveToOne(self, a, b):
        p0 = self._getCurrentPoint()
        s = self.scale
        a = (a[0] * s, a[1] * s)
        b = (b[0] * s, b[1] * s)
        p0 = (p0[0] * s, p0[1] * s)
        c1 = (p0[0] + 2 / 3 * (a[0] - p0[0]), p0[1] + 2 / 3 * (a[1] - p0[1]))
        c2 = (b[0] + 2 / 3 * (a[0] - b[0]), b[1] + 2 / 3 * (a[1] - b[1]))
        self.out.curveTo(c1, c2, b)


def apply(fonts, designspace) -> None:
    if not SOURCE.exists():
        print(f"  skipped: no Nerd Font source at {SOURCE}")
        return
    nf = TTFont(str(SOURCE), lazy=True)
    nf_cmap = nf.getBestCmap()
    nf["glyf"]  # force-load before the per-font loop touches programs
    scale = None
    for font in fonts:
        if scale is None:
            scale = font.info.unitsPerEm / UPM_SRC
        # the UFO carries codepoints on the glyphs themselves
        taken = {cp for g in font for cp in g.unicodes}
        names = {g.name for g in font}
        added = 0
        for cp in sorted(nf_cmap):
            if not (0xE000 <= cp <= 0xF8FF) or cp in taken:
                continue
            name = nf_cmap[cp]
            if name in names:
                continue
            src = nf["glyf"][name]
            glyph = Glyph(name=name, unicodes=[cp])
            glyph.width = round(nf["hmtx"][name][0] * scale)
            if src.numberOfContours > 0:
                # NF icons carry TrueType quadratics; the boolean filter
                # ufo2ft runs on compile cannot do qcurves, so every quad
                # becomes an exact cubic on the way in.
                nf.getGlyphSet()[name].draw(QuadToCubic(glyph.getPen(), scale))
            names.add(name)
            taken.add(cp)
            font[name] = glyph
            added += 1
        total = added
        print(f"  {font.info.styleName}: +{added} nerd icons "
              f"({SOURCE.name}, x{scale:g})")
    nf.close()
