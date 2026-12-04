#!/usr/bin/env python3
"""Generate preview/specimen.html: same text rendered in every given font, one column each."""
import html
import pathlib
import sys

from labels import REFERENCE, label

ROOT = pathlib.Path(__file__).resolve().parent


SAMPLES = [
    ("code", """\
func (c *Client) Do(ctx context.Context, req *Request) (*Response, error) {
    // 0 -> 1, x != y, a == b, i <= 10, !flag && ok || nope
    for i := 0; i < len(xs); i++ { sum += xs[i] * 3.14159 }
    return nil, fmt.Errorf("id=%d :: %q", id, name)
}
const s = `template ${v} -> ${w}`; if (a === b) { z = a ? b : c; }
"""),
    ("ligatures", """\
-> => >>= <<= |> <| <$> <*> ~> -- ---
== != === !== <= >= ... :: ::: := ::=
.. ... &&& ||| ??? !! ?? ??= %% <-- -->
<-> <=> // // <==> --> <-- |=> =<< -< >-
"""),
    ("letterforms", """\
aiIlL1| rnm gqQ 8008 O0o tTfFj .,;:'" `~^
"""),
    ("weight / spacing", """\
WWW MMM iii lll mmm 0123456789 Hamburgefonstiv hamburgefonstiv
MMMMM lllll WWWWW iiiii @@@@@ %%%%% &&&&& ||||| ##### $$$$$ #####
"""),
    ("quotes", """'single' "double" `grave` ‘curly’ “curly” it's \"quoted\" nested '"'"""),
    ("underscores", """\
SOME_CONSTANT  MY_LONG_NAME  snake_case_name  __init__  a_b_c  _private
MAX_BUFFER_SIZE = 4096; lorem_ipsum_dolor_sit_amet(); def _helper(self): pass
"""),
    ("line box", "three lines\nof the same text\nat the font's own metrics"),
    ("blocks", """\
\u250c\u2500\u2500\u2500\u2500\u2500\u252c\u2500\u2500\u2500\u2500\u2500\u2510 \u2580\u2584\u2588 \u2591\u2592\u2593 \u2581\u2582\u2583\u2584\u2585\u2586\u2587\u2588 \u2190\u2191\u2192\u2193 \u2194 \u2195
\u2502 box \u2502 draw\u2502 \u25cf\u25cb\u25d0\u25d1 \u2713\u2717 \u2605\u2606 \u2660\u2663\u2665\u2666 \u2318\u2325\u21e7\u2303
\u2514\u2500\u2500\u2500\u2500\u2500\u2534\u2500\u2500\u2500\u2500\u2500\u2518 \u03b1\u03b2\u03b3\u03b4\u03b5 \u2211\u220f\u222b\u221a\u221e \u2248\u2260\u2264\u2265 \u00b1\u00d7\u00f7\u00ac\u2202\u2206
"""),
]

CSS = """\
:root { --bg:#111; --fg:#e6e6e6; --dim:#7a7a7a; --rule:#2a2a2a; }
* { box-sizing: border-box; }
body { margin:0; padding:20px 24px; background:var(--bg); display:flex; gap:24px; }
body.single { display:block; }
.col { flex:1 1 0; min-width:0; }
.row { display:flex; gap:24px; }
h2 { font:600 11px/1 ui-monospace,monospace; color:var(--dim); letter-spacing:.12em;
     text-transform:uppercase; margin:0 0 8px; }
.stack { color:var(--fg); white-space:pre; font-size:FONTSIZEpx; line-height:1.5; }
.big .stack { font-size:BIGSIZEpx; }
.metrics .stack { line-height: normal; }
hr { border:0; border-top:1px solid var(--rule); margin:12px 0; }
.head { display:flex; gap:8px; align-items:baseline; margin:0 0 2px; }
.tag { font:600 10px/1 ui-monospace,monospace; color:#555; }
.fam { font:600 11px/1 ui-monospace,monospace; color:var(--fg); }
.file { font:400 9px/1 ui-monospace,monospace; color:#4a4a4a; margin:0 0 12px; }
"""


def column(name: str, family: str, shown: str,
           sample_filter: list[str] | None) -> str:
    parts = [f'<div class="col" style="font-family:\'{name}\'">']
    parts.append(f'<div class="head"><span class="tag">{name}</span>'
                 f'<span class="fam">{html.escape(family)}</span></div>'
                 f'<div class="file">{html.escape(shown)}</div>')
    for title, text in SAMPLES:
        if sample_filter and title not in sample_filter:
            continue
        cls = ' big' if title in ("letterforms", "ligatures") else ''
        cls += ' metrics' if title == "line box" else ''
        parts.append(f'<h2>{title}</h2>')
        parts.append(f'<div class="{cls.strip()}"><div class="stack">{html.escape(text)}</div></div>')
        parts.append('<hr>')
    parts.append('</div>')
    return "\n".join(parts)


def main(argv: list[str]) -> None:
    fonts = argv[1:] or ["build/Regular.ttf", str(REFERENCE)]
    size = 15
    big = 26
    faces, cols = [], []
    for i, f in enumerate(fonts):
        name = f"f{i}"
        p = (ROOT / f).resolve()
        faces.append(f"@font-face {{ font-family:'{name}'; src:url('file://{p}'); }}")
        family, shown = label(p)
        cols.append(column(name, family, shown, None))

    style = CSS.replace("FONTSIZE", str(size)).replace("BIGSIZE", str(big))
    doc = f"""<!doctype html>
<meta charset="utf-8">
<style>{chr(10).join(faces)}
{style}</style>
<body>{chr(10).join(cols)}</body>
"""
    out = ROOT / "preview" / "specimen.html"
    out.write_text(doc)
    print(out)


if __name__ == "__main__":
    main(sys.argv)
