#!/usr/bin/env python3
"""Diff two fonts through HarfBuzz: advances per glyph, and shaped sample text.

Usage: .venv/bin/python shapes.py build/baseline-Regular.ttf build/Regular.ttf
Prints only what changed. Exit code 1 when anything differs.
"""
import sys

import uharfbuzz as hb

SAMPLES = [
    "-> => >>= <<= |> <| <$> <*> ~> -- --- == != === !== <= >= ...",
    ":: ::: := ::= .. ... &&& ||| ??? !! ?? ??= %% <-- --> <-> <=> // //",
    "func (c *Client) Do(ctx context.Context) (*Response, error)",
    "aiIlL1| rnm gqQ 8008 O0o tTfFj .,;:'\" `~^",
    "WWW MMM iii lll mmm 0123456789 Hamburgefonstiv",
    "\u250c\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2510 \u2580\u2584\u2588 \u2591\u2592\u2593 \u2190\u2191\u2192\u2193 \u25cf\u25cb\u2713\u2717",
]


def load(path: str) -> hb.Font:
    face = hb.Face(hb.Blob.from_file_path(path))
    font = hb.Font(face)
    font.scale = (face.upem, face.upem)
    return font


def shape(font: hb.Font, text: str):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [
        (font.glyph_to_string(i.codepoint), pos.x_advance)
        for i, pos in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def advances(font: hb.Font) -> dict[str, int]:
    out, gid = {}, 0
    while (name := font.glyph_to_string(gid)) != ".notdef":
        out[name] = font.get_glyph_h_advance(gid)
        gid += 1
    return out


def main(argv: list[str]) -> None:
    a_path, b_path = argv[1], argv[2]
    fa, fb = load(a_path), load(b_path)
    diffs = 0

    adv_a, adv_b = advances(fa), advances(fb)
    for name in sorted(set(adv_a) - set(adv_b)):
        print(f"glyph only in A: {name}")
        diffs += 1
    for name in sorted(set(adv_b) - set(adv_a)):
        print(f"glyph only in B: {name}")
        diffs += 1
    for name in sorted(set(adv_a) & set(adv_b)):
        if adv_a[name] != adv_b[name]:
            print(f"advance {name}: {adv_a[name]} -> {adv_b[name]}")
            diffs += 1

    for text in SAMPLES:
        sa, sb = shape(fa, text), shape(fb, text)
        if sa != sb:
            diffs += 1
            print(f"\nshape diff: {text!r}")
            print(f"  A: {' '.join(n for n, _ in sa)}")
            print(f"  B: {' '.join(n for n, _ in sb)}")

    verdict = "identical" if not diffs else f"{diffs} difference(s)"
    print(f"\n{verdict} :: {a_path} vs {b_path}")
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main(sys.argv)
