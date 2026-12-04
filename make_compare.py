#!/usr/bin/env python3
"""Glyph-level A/B page: fonts normalised to the same x-height, stacked per sample
so the two renderings line up directly.

Usage: .venv/bin/python make_compare.py [font.ttf ...]   (default: Fira Code vs the reference)
"""
import html
import pathlib
import sys

from fontTools.ttLib import TTFont

from labels import REFERENCE
from labels import family as family_name
from labels import label

ROOT = pathlib.Path(__file__).resolve().parent
XH_PX = 30  # render every font so its x-height measures this many px

ROWS = [
    ("lowercase", "abcdefghijklmnopqrstuvwxyz"),
    ("uppercase", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    ("digits", "0123456789"),
    ("trouble", "aiIlL1| rnm gqQ 8008 O0o tTfFj .,;:'\" `~^"),
    ("brackets", "()[]{}<> /\\ @#$%&*+-=_"),
    ("code", "func (c *Client) Do(ctx context.Context) (*Response, error) {"),
    ("code2", "    for i := 0; i < len(xs); i++ { sum += xs[i] * 3.14159 }"),
    ("hash and underscore", "#_ #__ ##_ _# a#_b #_x"),
    ("words", "Hamburgefonstiv hamburgefonstiv minimalism 0123456789"),
]


def probe(path: pathlib.Path) -> float:
    """px font-size that puts x-height at XH_PX."""
    f = TTFont(path)
    upem = f["head"].unitsPerEm
    xh = f["OS/2"].sxHeight or 0
    if not xh:
        raise SystemExit(f"{path} has no sxHeight")
    return XH_PX * upem / xh


def main(argv: list[str]) -> None:
    paths = [ROOT / p for p in argv[1:]] or [ROOT / "build/Regular.ttf", REFERENCE]

    faces, legend, blocks = [], [], []
    for i, p in enumerate(paths):
        size = probe(p)
        family = family_name(p)
        faces.append(f"@font-face {{ font-family:f{i}; src:url('file://{p}'); }}")
        _, shown = label(p)
        legend.append(f'<span class="key"><b>f{i}</b> {html.escape(family)}'
                      f' <em>{html.escape(shown)} {size:.1f}px</em></span>')

    for title, text in ROWS:
        blocks.append(f'<h2>{title}</h2>')
        for i, p in enumerate(paths):
            size = probe(p)
            blocks.append(f'<div class="line" style="font-family:f{i};font-size:{size:.2f}px">'
                          f'<span class="idx">f{i}</span>'
                          f'<span class="stack">{html.escape(text)}</span></div>')

    doc = f"""<!doctype html>
<meta charset="utf-8">
<style>
{chr(10).join(faces)}
body {{ margin:0; padding:16px 20px; background:#111; color:#e6e6e6; }}
.legend {{ display:flex; gap:22px; margin-bottom:14px; }}
.key {{ font:400 11px/1 ui-monospace,monospace; color:#8a8a8a; }}
.key b {{ color:#ddd; }}
.key em {{ color:#555; font-style:normal; }}
h2 {{ font:500 9px/1 ui-monospace,monospace; color:#5a5a5a; letter-spacing:.14em;
      text-transform:uppercase; margin:14px 0 5px; }}
.line {{ display:flex; gap:12px; align-items:baseline; }}
.idx {{ font:400 9px/1 ui-monospace,monospace; color:#3d3d3d; width:14px; flex:none;
        position:relative; top:-3px; }}
.stack {{ white-space:pre; line-height:1.5; }}
</style>
<div class="legend">{''.join(legend)}</div>
{chr(10).join(blocks)}
"""
    out = ROOT / "preview/compare.html"
    out.write_text(doc)
    print(out)


if __name__ == "__main__":
    main(sys.argv)
