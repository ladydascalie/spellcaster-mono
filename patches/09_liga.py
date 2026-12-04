"""Publish the ligature rules under liga as well as calt.

Fira Code puts every ligature in calt. The glyphs source also carries a liga
block, but glyphsLib fills it with the rules commented out ("# disabled"), so
the font advertises liga with nothing in it. Editors and terminals are
inconsistent about which feature they enable by default, and the operator's
editor enables liga only, so the ligatures never fired there.

The calt block in features.fea holds 99 named lookups defined inline, with a
few top-level rules interleaved. This patch walks that block in order, hoists
every lookup definition to the top level, and writes both features as the same
ordered sequence of lookup references and inline rules:

    lookup less_bar_greater { ... } less_bar_greater;
    feature calt { lookup less_bar_greater; ... } calt;
    feature liga { lookup less_bar_greater; ... } liga;

The existing empty liga block is replaced. The rules exist once, both features
apply them in the original order, and an editor enabling either feature gets
the ligatures.
"""

import re

LOOKUP_RE = re.compile(r"lookup (\w+) \{.*?\n\} \1;", re.S)
CALT_RE = re.compile(r"^feature calt \{\n(.*?)\n\} calt;$", re.S | re.M)
LIGA_RE = re.compile(r"^feature liga \{.*?^\} liga;$", re.S | re.M)


def sequence(body: str) -> tuple[list[str], str]:
    """Split a feature body into hoisted lookups and the ordered reference sequence."""
    segments: list[tuple[str, str]] = []
    pos = 0
    for m in LOOKUP_RE.finditer(body):
        between = body[pos:m.start()].strip()
        if between:
            segments.append(("text", between))
        segments.append(("lookup", m.group(1)))
        pos = m.end()
    tail = body[pos:].strip()
    if tail:
        segments.append(("text", tail))

    lookups = [p for kind, p in segments if kind == "lookup"]
    seq = "\n\n".join(f"lookup {p};" if k == "lookup" else t
                      for k, p, t in ((k, p, "") for k, p in segments))
    return lookups, seq


def apply(fonts, designspace) -> None:
    for font in fonts:
        # ufoLib2 keeps features as an in-memory string and rewrites
        # features.fea from it on save, so edit the string, never the file:
        # a file edit would be clobbered by build.py's font.save().
        text = font.features.text
        if "hoisted" in text:
            print(f"  {font.info.familyName} {font.info.styleName}: already rewritten")
            continue
        block = CALT_RE.search(text)
        if not block:
            print(f"  {path.parent.name}: no calt block")
            continue
        body = block.group(1)

        segments: list[tuple[str, str]] = []
        pos = 0
        for m in LOOKUP_RE.finditer(body):
            between = body[pos:m.start()].strip()
            if between:
                segments.append(("text", between))
            name = m.group(1)
            segments.append(("lookup", name))
            segments.append(("def", m.group(0)))
            pos = m.end()
        tail = body[pos:].strip()
        if tail:
            segments.append(("text", tail))

        defs = "\n\n".join(p for k, p in segments if k == "def")
        seq = "\n\n".join(f"lookup {p};" if k == "lookup" else p
                          for k, p in segments if k != "def")
        n = sum(1 for k, _ in segments if k == "def")

        # the empty liga block sits BEFORE the calt block in features.fea, and
        # fea requires lookups defined before referenced: the hoisted
        # definitions take the liga block's position, both features replace calt.
        features = (f"feature calt {{\n{seq}\n}} calt;\n\n"
                    f"feature liga {{\n{seq}\n}} liga;")
        # lambda replacements: the fea text holds backslashes that re would
        # otherwise parse as escapes
        text = LIGA_RE.sub(lambda m: defs, text)
        text = CALT_RE.sub(lambda m: features, text)
        marker = "# lookups hoisted from calt so liga can reference the same rules"
        font.features.text = text.replace(defs, f"{marker}\n{defs}", 1)
        print(f"  {font.info.styleName}: hoisted {n} lookups, filled liga")
