#!/usr/bin/env python3
"""Glyph zoom: one cell per character, font A stacked over font B, with x-height
and cap-height guides drawn in. Big enough to see terminal and aperture shapes.

Usage: .venv/bin/python make_zoom.py [fontA.ttf fontB.ttf]
       .venv/bin/python make_zoom.py "focus=14*cesSCG" [fontA.ttf fontB.ttf]

A focus= argument replaces the default rows with one row of exactly those
characters, which is how a handful of glyphs gets reviewed at size.
"""
import html
import pathlib
import sys

from fontTools.ttLib import TTFont

from labels import REFERENCE
from labels import family as family_name
from labels import label

ROOT = pathlib.Path(__file__).resolve().parent
CELL_XH = 46    # px of x-height inside each cell
FOCUS_XH = 120  # the same, for a focus page, which reviews few glyphs closely

GROUPS = [
    ("lower", "abcdefghijklmnopqrstuvwxyz"),
    ("upper", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    ("digits", "0123456789"),
    ("punct", ".,;:'\"!?()[]{}/\\|@#$%&*+-=_~^<>"),
    ("dots", ".,:;!?ij\u00b7\u2026"),
    ("dots", ".,:;!?ij\u00b7\u2026"),
]


def probe(path: pathlib.Path, cell: float) -> tuple[float, float, float]:
    """px font-size, cap height and advance, all driven by the cell x-height."""
    f = TTFont(path)
    upem, os2 = f["head"].unitsPerEm, f["OS/2"]
    xh, cap = os2.sxHeight, os2.sCapHeight
    size = cell * upem / xh
    advance = size * f["hmtx"][f.getBestCmap()[ord("M")]][0] / upem
    return size, cell * cap / xh, advance


def main(argv: list[str]) -> None:
    groups = GROUPS
    focus = False
    rest = argv[1:]
    for i, arg in enumerate(rest):
        if arg.startswith("focus="):
            groups = [("focus", arg[len("focus="):])]
            focus = True
            rest = rest[:i] + rest[i + 1:]
            break
    paths = [ROOT / p for p in rest] or [ROOT / "build/Regular.ttf", REFERENCE]
    faces, sizes, legend, cell = [], [], [], 96
    for i, p in enumerate(paths):
        size, cap, advance = probe(p, FOCUS_XH if focus else CELL_XH)
        sizes.append((size, cap))
        cell = max(cell, round(advance))
        faces.append(f"@font-face {{ font-family:g{i}; src:url('file://{p}'); }}")
        family, shown = label(p)
        legend.append(f'<div class="key"><b>g{i}</b> {html.escape(family)}'
                      f' <em>{html.escape(shown)}</em></div>')

    cells = []
    for group, chars in groups:
        cells.append(f'<h2>{group}</h2><div class="row">')
        for ch in chars:
            stack = []
            for i, (size, cap) in enumerate(sizes):
                stack.append(
                    f'<div class="glyph" style="font-family:g{i};font-size:{size:.2f}px;'
                    f'--cap:{cap:.2f}px">{html.escape(ch)}</div>')
            cells.append(f'<div class="cell"><div class="chars">{"".join(stack)}</div>'
                         f'<div class="name">{html.escape(ch)}</div></div>')
        cells.append('</div>')

    doc = f"""<!doctype html>
<meta charset="utf-8">
<style>
{chr(10).join(faces)}
body {{ margin:0; padding:14px 16px; background:#111; color:#e6e6e6; }}
h2 {{ font:500 9px/1 ui-monospace,monospace; color:#5a5a5a; letter-spacing:.14em;
      text-transform:uppercase; margin:14px 0 6px; }}
.row {{ display:flex; flex-wrap:wrap; gap:6px; }}
.cell {{ width:{cell}px; }}
.chars {{ position:relative; }}
.glyph {{ position:relative; white-space:pre; color:#e6e6e6; line-height:1.15;
          border-bottom:1px solid #2a2a2a; }}
.glyph::before {{ content:''; position:absolute; left:0; right:0;
                  top:calc(100% - var(--cap)); border-top:1px dashed #333; }}
.name {{ font:400 9px/1 ui-monospace,monospace; color:#4a4a4a; padding-top:3px; }}
</style>
<div class="legend">{''.join(legend)}</div>
{chr(10).join(cells)}
"""
    out = ROOT / ("preview/focus.html" if groups is not GROUPS else "preview/zoom.html")
    out.write_text(doc)
    print(out)


if __name__ == "__main__":
    main(sys.argv)
