"""Make the single-storey g the default.

Fira's default g is the double-storey (binocular) form; the reference's default is
single-storey, which the operator prefers. Fira already draws the single-storey
g as the cv02 alternate (g.cv02 and accented siblings), so no drawing is
needed: bake cv02's substitutions into ccmp, which runs before every other
feature and is always on.

The cv02 feature itself stays intact, so an editor can still reach the
double-storey form explicitly.
"""

CCMP_RULES = """\
# single-storey g as default (was cv02)
sub g by g.cv02;
sub gbreve by gbreve.cv02;
sub gcircumflex by gcircumflex.cv02;
sub gcommaaccent by gcommaaccent.cv02;
sub gdotaccent by gdotaccent.cv02;
"""


def apply(fonts, designspace) -> None:
    for font in fonts:
        text = font.features.text
        if "single-storey g as default" in text:
            continue
        marker = "# single-storey g as default (was cv02)"
        if marker in text:
            continue
        # insert as the first lookup of ccmp, so it runs before everything
        i = text.index("feature ccmp {") + len("feature ccmp {")
        font.features.text = text[:i] + "\n" + CCMP_RULES + text[i:]
        print(f"  {font.info.styleName}: cv02 baked into ccmp")
