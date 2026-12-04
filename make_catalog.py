#!/usr/bin/env python3
"""Emit preview/catalog.html: every cv/ss alternate that ships with the source,
base form next to variant form, so we can pick what to bake in as default.

Usage: .venv/bin/python make_catalog.py [font.ttf]   (default build/Regular.ttf)
"""
import html
import pathlib
import re
import sys

from fontTools.ttLib import TTFont

from labels import label

ROOT = pathlib.Path(__file__).resolve().parent
FEATURES = ROOT / "upstream/FiraCode/features"

SUB_RE = re.compile(r"sub\s+([A-Za-z0-9_.]+)(?:\s+by\s+([A-Za-z0-9_.]+))?")


def targets(feat: str) -> list[str]:
    """Base glyph names that feature `feat` swaps for something else."""
    path = FEATURES / f"{feat}.fea"
    if not path.exists():
        return []
    names = []
    for line in path.read_text().splitlines():
        m = SUB_RE.match(line.strip())
        if not m or not m.group(2):
            continue
        base = m.group(1)
        if base.endswith(f".{feat}") or base == "lookup":
            continue
        names.append(base)
    return names


def char_map(font: TTFont) -> dict[str, str]:
    out = {}
    for cp, name in font.getBestCmap().items():
        out.setdefault(name, chr(cp))
    return out


def main(argv: list[str]) -> None:
    font_path = ROOT / (argv[1] if len(argv) > 1 else "build/Regular.ttf")
    font = TTFont(font_path)
    chars = char_map(font)
    feats = [f"cv{i:02d}" for i in range(1, 33)] + [f"ss{i:02d}" for i in range(1, 11)] + ["zero", "onum"]

    family, shown = label(font_path)
    rows = []
    for feat in feats:
        glyphs = [g for g in targets(feat) if g in chars]
        if not glyphs:
            continue
        sample = "".join(chars[g] for g in glyphs)
        rows.append((feat, sample, glyphs))

    body = []
    for feat, sample, glyphs in rows:
        tag = f'"{feat}" 1'
        body.append(f"""\
<div class="row">
  <div class="tag">{feat}</div>
  <div class="base">{html.escape(sample)}</div>
  <div class="var" style="font-feature-settings:{tag}">{html.escape(sample)}</div>
  <div class="names">{html.escape(', '.join(glyphs[:8]))}</div>
</div>""")

    doc = f"""<!doctype html>
<meta charset="utf-8">
<style>
@font-face {{ font-family:f; src:url('file://{font_path}'); }}
body {{ margin:0; padding:18px 22px; background:#111; color:#e6e6e6; font-family:f; }}
.head {{ font:600 12px/1 ui-monospace,monospace; color:#e6e6e6; margin:0 0 12px; }}
.head em {{ font:400 10px/1 ui-monospace,monospace; color:#4a4a4a; font-style:normal; }}
.row {{ display:flex; align-items:baseline; gap:18px; padding:3px 0; border-bottom:1px solid #1e1e1e; }}
.tag {{ font:500 11px/1 ui-monospace,monospace; color:#7a7a7a; width:44px; flex:none; }}
.base {{ font-size:26px; color:#4a4a4a; width:150px; flex:none; }}
.var {{ font-size:26px; width:150px; flex:none; }}
.names {{ font:400 10px/1 ui-monospace,monospace; color:#444; white-space:nowrap; overflow:hidden; }}
</style>
<body>
<div class="head">{html.escape(family)} <em>{html.escape(shown)}</em></div>
{chr(10).join(body)}
</body>
"""
    out = ROOT / "preview/catalog.html"
    out.write_text(doc)
    print(f"{len(rows)} features -> {out}")


if __name__ == "__main__":
    main(sys.argv)
