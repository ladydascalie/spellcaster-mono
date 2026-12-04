#!/usr/bin/env python3
"""Generate docs/: the GitHub Pages site.

One page, the font does the talking: hero, editor sizes (where rasteriser
phase shows), highlighted code in a couple of languages, weight ladder,
glyph grid, download links. The TTFs ship beside the page, so nothing on it
can fall back to the reader's own font. Code is highlighted at build time
with Pygments, tokens coloured from the hex palette; no client-side script
beyond the theme toggle.

Usage: .venv/bin/python make_site.py
"""
import base64
import pathlib
import shutil

from fontTools.ttLib import TTFont
from pygments import highlight as pyg_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import GoLexer, PythonLexer, RustLexer

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs"
BUILD = ROOT / "build"
WEIGHTS = ["Light", "Regular", "Retina", "Medium", "SemiBold", "Bold"]

GO = """\
func (c *Client) Do(ctx context.Context, req *Request) (*Response, error) {
\t// 0 -> 1, x != y, a == b, i <= 10, !flag && ok || nope
\tfor i := 0; i < len(xs); i++ { sum += xs[i] * 3.14159 }
\treturn nil, fmt.Errorf("id=%d :: %q", id, name)
}

const s = `template ${v} -> ${w}`; if (a === b) { z = a ? b : c; }
"""

RUST = """\
pub async fn collect<C>(&self, ctx: &Ctx, cmds: C) -> Result<Vec<Row>>
where
    C: IntoIterator<Item = Command>,
{
    let mut rows: Vec<Row> = Vec::with_capacity(64);
    for (i, cmd) in cmds.into_iter().enumerate() {
        // 0x0040: the header's own length, plus one flag byte
        let frame = Frame::new(i as u8, 0x0040 + cmd.len());
        rows.push(self.push(ctx, frame, cmd).await?);
    }
    Ok(rows)
}
"""

PY = """\
class Glyph:
    def __init__(self, name: str, unicodes: list[int]):
        self.name = name
        self.unicodes = unicodes
        self.contours: list[Contour] = []

    def bounds(self) -> tuple[float, float]:
        xs = [p.x for c in self.contours for p in c.points]
        return min(xs), max(xs)
"""

TEXTURE = """\
-> => >>= <<= |> <| <$> <*> ~> -- ---  == != === !== <= >=
:: ::: := ::= .. ... &&& ||| ??? !! ?? ??= %%  <-- --> <=> // //
SOME_CONSTANT  snake_case_name  __init__  a_b_c  4096  3.14159
aiIlL1| rnm gqQ 8008 O0o tTfFj  .,;:'" `~^
"""
NERD = ["\ue711", "\ue62b", "\uf113", "\ue708", "\uf015", "\ue796",
        "\uf09b", "\ue7c7", "\ue235", "\uf121"]
GRID = list("0123456789") + list("abcdefghijklmnopqrstuvwxyz") \
    + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") \
    + list(".,;:'\"!?()[]{}/\\|@#$%&*+-=_~^<>") \
    + ["->", "=>", "==", "!=", "OOO", "8008"]

# the hex palette (nvim colors/hex.lua, seeded from the mallard)
HEX = {
    "bg": "#17161d", "surface": "#201f29", "surface2": "#272633",
    "border": "#3e3e48", "text": "#e9eaf1", "muted": "#9a9db2",
    "subtle": "#80849a", "faint": "#5c6076", "accent": "#6aa88d",
    "link": "#9fb0cf", "success": "#5fa887", "warn": "#e0a94c",
    "danger": "#e0705a", "plum": "#b39dcc", "orange": "#e08d53",
    "lavender": "#acafc4", "type": "#b5c0d7",
}

# pygments token -> hex role, mirroring colors/hex.lua's decisions
TOKEN_CSS = {
    "c": (HEX["subtle"], "italic"),          # Comment
    "cp": (HEX["subtle"], "italic"),         # Comment.Preproc
    "k": (HEX["accent"], ""),                # Keyword
    "kn": (HEX["accent"], ""),
    "kd": (HEX["accent"], ""),
    "kt": (HEX["type"], ""),
    "kc": (HEX["warn"], ""),                 # Keyword.Constant (nil, true)
    "nf": (HEX["link"], ""),                 # Name.Function
    "nc": (HEX["type"], ""),                 # Name.Class
    "nn": (HEX["type"], ""),                 # Name.Namespace
    "no": (HEX["warn"], ""),                 # Name.Constant
    "nb": (HEX["text"], ""),
    "nd": (HEX["plum"], ""),                 # Name.Decorator
    "s": (HEX["success"], ""),               # String
    "s1": (HEX["success"], ""),
    "s2": (HEX["success"], ""),
    "sd": (HEX["success"], ""),
    "se": (HEX["orange"], ""),               # String.Escape
    "sa": (HEX["success"], ""),
    "mi": (HEX["warn"], ""),                 # Number
    "mf": (HEX["warn"], ""),
    "mh": (HEX["warn"], ""),
    "mb": (HEX["warn"], ""),
    "mo": (HEX["warn"], ""),
    "o": (HEX["lavender"], ""),              # Operator
    "ow": (HEX["lavender"], ""),
    "p": (HEX["lavender"], ""),              # Punctuation
}


def slug(weight: str) -> str:
    return f"SpellcasterMono-{weight}.ttf"


def built(weight: str) -> str:
    return f"{weight}.ttf"


def data_url(path: pathlib.Path) -> str:
    return "data:font/ttf;base64," + base64.b64encode(path.read_bytes()).decode()


def face_rel(fam: str, weight: str) -> str:
    return ("@font-face { font-family:'%s'; "
            "src:url('fonts/%s') format('truetype'); }" % (fam, slug(weight)))


def token_css() -> str:
    out = [".hl { color:%s; }" % HEX["text"]]
    for cls, (color, style) in TOKEN_CSS.items():
        rule = ".hl .%s { color:%s;%s }" % (cls, color,
                                            " font-style:italic;" if style else "")
        out.append(rule)
    return "\n".join(out)


def code_block(lexer, source: str, lang: str) -> str:
    fmt = HtmlFormatter(nowrap=True)
    body = pyg_highlight(source, lexer, formatter=fmt)
    lines = "\n".join(f'<span class="ln">{i:>3}</span>  {line}'
                      for i, line in enumerate(body.splitlines(), 1))
    return (f'<div class="codebox"><div class="codehead">{lang}</div>'
            f'<pre class="stack sR hl">{lines}</pre></div>')


def css() -> str:
    return """\
:root { --bg:%(bg)s; --surface:%(surface)s; --surface2:%(surface2)s;
        --border:%(border)s; --fg:%(text)s; --dim:%(muted)s;
        --faint:%(faint)s; --accent:%(accent)s; }
:root.light { --bg:#fbfaf7; --surface:#f1f0ec; --surface2:#e8e7e2;
        --border:#d5d4cf; --fg:#26252e; --dim:#6f6e7a;
        --faint:#a3a2ad; --accent:#3d6756; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
       font:14px/1.5 ui-monospace,monospace; }
.wrap { max-width:1060px; margin:0 auto; padding:40px 24px 80px; }
h1 { font:600 20px/1.3 ui-monospace,monospace; margin:0 0 4px; }
p.lede { color:var(--dim); margin:0 0 24px; }
h2 { font:600 11px/1 ui-monospace,monospace; color:var(--dim);
     letter-spacing:.14em; text-transform:uppercase; margin:44px 0 14px; }
hr { border:0; border-top:1px solid var(--border); margin:0 0 20px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }

#theme { position:fixed; top:16px; right:16px; z-index:2;
  border:1px solid var(--border); background:var(--surface); color:var(--fg);
  font:12px/1 ui-monospace,monospace; padding:7px 12px; border-radius:6px;
  cursor:pointer; }

.stack { white-space:pre; }
.sR { font-family:'sR'; }

.hero { font-size:26px; line-height:1.5; white-space:pre-wrap; }

.codebox { border:1px solid var(--border); border-radius:8px;
  background:var(--surface); padding:0; margin:0 0 16px; overflow-x:auto; }
.sizer { border:1px solid var(--border); border-radius:8px;
  background:var(--surface); padding:6px 14px 10px; margin:0 0 12px;
  overflow-x:auto; }
.sizer .px { font:10px/1.8 ui-monospace,monospace; color:var(--faint);
  letter-spacing:.12em; text-transform:uppercase; }
.sizer .stack { font-size:var(--fs); line-height:1.55; }
.codehead { font:600 10px/1 ui-monospace,monospace; color:var(--dim);
  letter-spacing:.14em; text-transform:uppercase; padding:9px 14px;
  border-bottom:1px solid var(--border); }
.codebox pre { margin:0; padding:12px 14px; font-size:14.5px; line-height:1.65; }
.codebox .ln { color:var(--faint); user-select:none; }

.texture { font-size:15px; line-height:1.7; white-space:pre-wrap;
  padding:14px 16px; border:1px solid var(--border); border-radius:8px;
  background:var(--surface); }
.ladder div { white-space:pre; overflow-x:auto; margin:3px 0; font-size:16px; }
.ladder .nm { color:var(--dim); display:inline-block; width:88px; }
.grid { display:flex; flex-wrap:wrap; }
.grid span { width:44px; height:44px; border:1px solid var(--border);
  display:flex; align-items:center; justify-content:center;
  font-size:20px; margin:-1px 0 0 -1px; }
.grid span.lig { width:66px; font-size:16px; }
.nerd { display:flex; flex-wrap:wrap; gap:16px; }
.nerd span { font-size:26px; }
.dl { display:flex; flex-wrap:wrap; gap:10px; }
.dl a { border:1px solid var(--border); border-radius:6px; padding:7px 12px; }
footer { margin-top:56px; color:var(--dim); font-size:12px; }
""" % HEX + "\n" + token_css()


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "fonts").mkdir(parents=True)

    regular = TTFont(BUILD / built("Regular"))
    cmap = regular.getBestCmap()
    grid = [c for c in GRID if cmap.get(ord(c[0]))]
    nerd = [c for c in NERD if cmap.get(ord(c))]

    for w in WEIGHTS:
        shutil.copy(BUILD / built(w), OUT / "fonts" / slug(w))
    faces = [face_rel(f"w{i}", w) for i, w in enumerate(WEIGHTS)]
    faces.append("@font-face { font-family:'sR'; "
                 "src:url('%s') format('truetype'); }"
                 % data_url(BUILD / built("Regular")))

    go_block = code_block(GoLexer(), GO, "go")
    rust_block = code_block(RustLexer(), RUST, "rust")
    py_block = code_block(PythonLexer(), PY, "python")

    doc = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spellcaster Mono</title>
<style>{chr(10).join(faces)}
{css()}</style>
<button id="theme" onclick="t()">light</button>
<div class="wrap">
<h1>Spellcaster Mono</h1>
<p class="lede">A <a href="https://github.com/tonsky/FiraCode">Fira Code</a>
derivative, retuned for a coding texture I like better. Six weights, hinted,
<a href="https://github.com/ryanoasis/nerd-fonts">Nerd Font</a> icons baked in.</p>

<h2>go</h2>
<hr>
{go_block}

<h2>rust</h2>
<hr>
{rust_block}

<h2>python</h2>
<hr>
{py_block}

<h2>editor sizes</h2>
<hr>
<div class="sizer" style="--fs:13px"><div class="px">13px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>
<div class="sizer" style="--fs:15px"><div class="px">15px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>
<div class="sizer" style="--fs:16px"><div class="px">16px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>

<h2>ligatures and punctuation</h2>
<hr>
<div class="texture sR">{TEXTURE}</div>

<h2>weights</h2>
<hr>
<div class="ladder">
{chr(10).join(f'<div><span class="nm">{w}</span><span style="font-family:w{i}">Hamburgefonstiv  0123456789  -&gt; =&gt; !=</span></div>' for i, w in enumerate(WEIGHTS))}
</div>

<h2>glyphs</h2>
<hr>
<div class="grid sR">{''.join(f'<span class="{"lig" if len(c) > 1 else ""}">{c}</span>' for c in grid)}</div>

<h2>nerd icons</h2>
<hr>
<div class="nerd sR">{''.join(f'<span>{c}</span>' for c in nerd)}</div>

<h2>download</h2>
<hr>
<div class="dl">{''.join(f'<a href="fonts/{slug(w)}">{w}</a>' for w in WEIGHTS)}</div>

<footer>SIL Open Font License 1.1. Fira Code
&copy; The Fira Code Project Authors.
<a href="https://github.com/ladydascalie/spellcaster-mono">source</a></footer>
</div>
<script>
function t() {{
  document.documentElement.classList.toggle('light');
  document.getElementById('theme').textContent =
    document.documentElement.classList.contains('light') ? 'dark' : 'light';
}}
</script>
"""
    (OUT / "index.html").write_text(doc)
    print(f"docs/: index.html ({len(doc) // 1024} KB inlined Regular), "
          f"6 TTFs in docs/fonts/")


if __name__ == "__main__":
    main()
