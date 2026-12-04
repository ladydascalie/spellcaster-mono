"""Class only real combining marks as GDEF marks.

ufo2ft derives GDEF glyph classes from anchors: a glyph carrying a
`_`-prefixed anchor (the convention for accent components) is classed as a
mark. Fira's spacing accents (grave, acute, breve, caron, cedilla) carry such
anchors because they are reused as accent components, so they ended up marked.
HarfBuzz then treats the spacing backtick as a combining accent and welds it
onto the following letter: `zsh rendered the grave over the h.

The official Fira 6.2 build marks only the 19 true combining codepoints.

This patch writes public.openTypeCategories into each master's lib, listing
every glyph: mark when its first unicode is a combining character (category
Mn), base otherwise. With the key present, ufo2ft uses it as authoritative.
"""

import unicodedata


def categories(font) -> dict[str, str]:
    out = {}
    for glyph in font:
        if glyph.unicodes:
            try:
                cat = unicodedata.category(chr(glyph.unicodes[0]))
            except (ValueError, IndexError):
                cat = None
            out[glyph.name] = "mark" if cat == "Mn" else "base"
        else:
            out[glyph.name] = "base"
    return out


def apply(fonts, designspace) -> None:
    for font in fonts:
        lib = font.lib
        before = sum(1 for v in (lib.get("public.openTypeCategories") or {}).values()
                     if v == "mark")
        lib["public.openTypeCategories"] = categories(font)
        after = sum(1 for v in lib["public.openTypeCategories"].values() if v == "mark")
        print(f"  {font.info.styleName}: GDEF marks {before} -> {after}")
