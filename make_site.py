#!/usr/bin/env python3
"""Generate docs/: the GitHub Pages site.

One page, the font does the talking: hero, editor sizes (where rasteriser
phase shows), code texture, weight ladder, glyph grid, download links. The
TTFs ship beside the page, so nothing on it can fall back to the reader's
own font.

Usage: .venv/bin/python make_site.py
"""
import base64
import hashlib
import html
import pathlib
import shutil

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs"
BUILD = ROOT / "build"
WEIGHTS = ["Light", "Regular", "Retina", "Medium", "SemiBold", "Bold"]

CODE = """\
func (c *Client) Do(ctx context.Context, req *Request) (*Response, error) {
    // 0 -> 1, x != y, a == b, i <= 10, !flag && ok || nope
    for i := 0; i < len(xs); i++ { sum += xs[i] * 3.14159 }
    return nil, fmt.Errorf("id=%d :: %q", id, name)
}
const s = `template ${v} -> ${w}`; if (a === b) { z = a ? b : c; }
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
    + ["->", "=>", "==", "!=", "->=", "|>", "</>", "OOO", "8008"]


def slug(weight: str) -> str:
    """The site's download name; the build names plain <Weight>.ttf."""
    return f"SpellcasterMono-{weight}.ttf"


def built(weight: str) -> str:
    return f"{weight}.ttf"


def data_url(path: pathlib.Path) -> str:
    return "data:font/ttf;base64," + base64.b64encode(path.read_bytes()).decode()


def css(faces: list[str]) -> str:
    return """\
:root { --bg:#0d1117; --fg:#e6edf3; --dim:#7d8590; --rule:#21262d;
        --accent:#7fc4a0; }
:root.light { --bg:#fbfbf9; --fg:#1f2328; --dim:#6e7781; --rule:#d8dee4;
        --accent:#1a7f5a; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--fg);
       font:14px/1.5 ui-monospace,monospace; transition:background .15s; }
.wrap { max-width:1040px; margin:0 auto; padding:40px 24px 80px; }
h1 { font:600 20px/1.3 ui-monospace,monospace; margin:0 0 4px; }
p.lede { color:var(--dim); margin:0 0 24px; }
h2 { font:600 11px/1 ui-monospace,monospace; color:var(--dim);
     letter-spacing:.14em; text-transform:uppercase; margin:44px 0 14px; }
hr { border:0; border-top:1px solid var(--rule); margin:0 0 20px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }

/* theme toggle */
#theme { position:fixed; top:16px; right:16px; z-index:2;
  border:1px solid var(--rule); background:var(--bg); color:var(--fg);
  font:12px/1 ui-monospace,monospace; padding:7px 12px; border-radius:6px;
  cursor:pointer; }

/* font stacks, inlined per weight */
.stack { white-space:pre; }
.sR { font-family:'sR'; }
.sB { font-family:'sB'; }
.sM { font-family:'sM'; }

.hero { font-size:26px; line-height:1.5; color:var(--fg);
        white-space:pre-wrap; }
.hero .hi { color:var(--accent); }
.sizer { border:1px solid var(--rule); border-radius:8px; padding:10px 14px;
         margin:0 0 14px; overflow-x:auto; }
.sizer .px { font:10px/1.6 ui-monospace,monospace; color:var(--dim); }
.sizer .stack { font-size:var(--fs); line-height:1.55; }
.texture { font-size:15px; line-height:1.7; white-space:pre-wrap; }
.ladder div { white-space:pre; overflow-x:auto; margin:2px 0; }
.ladder .nm { color:var(--dim); }
.grid { display:flex; flex-wrap:wrap; }
.grid span { width:44px; height:44px; border:1px solid var(--rule);
  display:flex; align-items:center; justify-content:center;
  font-size:20px; color:var(--fg); margin:-1px 0 0 -1px; }
.grid span.lig { width:66px; font-size:16px; }
.nerd { display:flex; flex-wrap:wrap; gap:14px; }
.nerd span { font-size:26px; color:var(--fg); }
.dl { display:flex; flex-wrap:wrap; gap:10px; }
.dl a { border:1px solid var(--rule); border-radius:6px; padding:7px 12px; }
footer { margin-top:56px; color:var(--dim); font-size:12px; }
"""


def face(fam: str, path: pathlib.Path) -> str:
    """A @font-face with the TTF inlined, so the page is one file per weight."""
    return ("@font-face { font-family:'%s'; "
            "src:url('%s') format('truetype'); }" % (fam, data_url(path)))


def face_rel(fam: str, weight: str) -> str:
    """Same, referenced same-origin: the ladder uses all six weights and
    inlining them would make the page 13 MB before the reader scrolls."""
    return ("@font-face { font-family:'%s'; "
            "src:url('fonts/%s') format('truetype'); }" % (fam, slug(weight)))


def glyph_name(font: TTFont, ch: str) -> str:
    return font.getBestCmap().get(ord(ch))


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "fonts").mkdir(parents=True)

    regular = TTFont(BUILD / "Regular.ttf")
    # keep only glyphs the font really draws
    cmap = regular.getBestCmap()
    grid = [c for c in GRID if cmap.get(ord(c[0]))]
    nerd = [c for c in NERD if cmap.get(ord(c))]

    for w in WEIGHTS:
        shutil.copy(BUILD / built(w), OUT / "fonts" / slug(w))
    faces = [face("sR", BUILD / built("Regular"))]
    faces += [face_rel(f"w{i}", w) for i, w in enumerate(WEIGHTS)]

    doc = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spellcaster Mono</title>
<style>{chr(10).join(faces)}
{css(faces)}</style>
<button id="theme" onclick="t()">light</button>
<div class="wrap">
<h1>Spellcaster Mono</h1>
<p class="lede">A <a href="https://github.com/tonsky/FiraCode">Fira Code</a>
derivative, retuned for a coding texture I like better. Six weights, hinted,
<a href="https://github.com/ryanoasis/nerd-fonts">Nerd Font</a> icons baked in.</p>

<h2>texture</h2>
<hr>
<div class="hero sR">{html.escape(CODE)}</div>

<h2>editor sizes</h2>
<hr>
<div class="sizer" style="--fs:13px"><div class="px">13px</div>
<div class="stack sR">{html.escape(CODE.splitlines()[1])}</div></div>
<div class="sizer" style="--fs:15px"><div class="px">15px</div>
<div class="stack sR">{html.escape(CODE.splitlines()[1])}</div></div>
<div class="sizer" style="--fs:16px"><div class="px">16px</div>
<div class="stack sR">{html.escape(CODE.splitlines()[1])}</div></div>

<h2>ligatures and punctuation</h2>
<hr>
<div class="texture sR">{html.escape(TEXTURE)}</div>

<h2>weights</h2>
<hr>
<div class="ladder">
{chr(10).join(f'<div><span class="nm">{w}</span>  <span style="font-family:w{i}">{html.escape("Hamburgefonstiv  0123456789  -> => !=")}</span></div>' for i, w in enumerate(WEIGHTS))}
</div>

<h2>glyphs</h2>
<hr>
<div class="grid sR">{''.join(f'<span>{html.escape(c)}</span>' for c in grid)}</div>

<h2>nerd icons</h2>
<hr>
<div class="nerd sR">{''.join(f'<span>{html.escape(c)}</span>' for c in nerd)}</div>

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
document.documentElement.classList.remove('light');
</script>
"""
    (OUT / "index.html").write_text(doc)
    print(f"docs/: index.html ({len(doc) // 1024} KB inlined Regular), "
          f"6 TTFs in docs/fonts/")


if __name__ == "__main__":
    main()
