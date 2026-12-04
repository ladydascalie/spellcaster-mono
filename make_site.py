#!/usr/bin/env python3
"""Generate docs/: the GitHub Pages site.

One page. Code does the talking: seven specimens behind language tabs, the
specimen weight switchable, editor sizes, the ligature texture, the weight
ladder, then the whole character set grouped by Unicode block with a search
box that takes a character, a code point or a Unicode name. Everything is
highlighted and grouped at build time with Pygments and the built font's own
cmap; the client script is only the theme toggle, the weight switch, the filter
and the click-to-enlarge glyph panel, whose open glyph lives in the URL
fragment (#U+0041), so a symbol is linkable. The TTFs ship beside the page, so nothing on it can fall back to the
reader's own font.

Usage: .venv/bin/python make_site.py
"""
import html
import pathlib
import shutil
import unicodedata

from fontTools import unicodedata as fu
from fontTools.ttLib import TTFont
from pygments import highlight as pyg_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import (
    BashLexer, CLexer, GoLexer, PythonLexer, RustLexer, SqlLexer,
    TextLexer, TypeScriptLexer,
)

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs"
BUILD = ROOT / "build"
WEIGHTS = ["Light", "Regular", "Retina", "Medium", "SemiBold", "Bold"]

GO = """\
package ratelimit

import (
    "context"
    "errors"
    "fmt"
    "math"
    "time"
)

// Allow takes one token from key's bucket when there is one. Tokens accrue
// from the clock, so an idle key costs nothing until a request wakes it.
func (l *Limiter) Allow(ctx context.Context, key string) (bool, error) {
    b, err := l.buckets.Get(ctx, key)
    if err != nil && !errors.Is(err, ErrNoBucket) {
        return false, fmt.Errorf("bucket %q: %w", key, err)
    }

    now := l.clock.Now()
    b.Tokens = math.Min(b.Cap, b.Tokens+now.Sub(b.Stamp).Seconds()*l.Rate)
    b.Stamp = now
    if b.Tokens < 1 {
        return false, l.buckets.Put(ctx, key, b)
    }
    b.Tokens--
    return true, l.buckets.Put(ctx, key, b)
}

type bucket struct {
    Tokens float64   // 0 <= Tokens <= Cap
    Cap    float64   // burst, in requests
    Stamp  time.Time
}
"""

RUST = """\
use std::collections::HashMap;
use std::fmt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Frame {
    Data { seq: u32, payload: Vec<u8> },
    Ack { seq: u32 },
    Reset,
}

impl Frame {
    /// Decode one frame. A short buffer is not an error at the transport
    /// layer: it means the reader has not seen the whole frame yet.
    pub fn decode(buf: &[u8]) -> Result<Self, DecodeError> {
        let (seq, rest) = buf.split_first_chunk::<4>().ok_or(DecodeError::Short)?;
        let seq = u32::from_be_bytes(*seq);
        match rest {
            [] => Ok(Frame::Reset),
            [0x01, payload @ ..] => Ok(Frame::Data { seq, payload: payload.to_vec() }),
            [0x02, ..] => Ok(Frame::Ack { seq }),
            [tag, ..] => Err(DecodeError::UnknownTag(*tag)),
        }
    }
}

impl fmt::Display for Frame {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Frame::Data { seq, payload } => write!(f, "data #{seq} ({} bytes)", payload.len()),
            Frame::Ack { seq } => write!(f, "ack #{seq}"),
            Frame::Reset => f.write_str("reset"),
        }
    }
}
"""

PY = """\
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

@dataclass
class Glyph:
    name: str
    unicodes: tuple[int, ...] = ()
    contours: list[Contour] = field(default_factory=list)

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        points = [p for c in self.contours for p in c.points]
        xs, ys = [p.x for p in points], [p.y for p in points]
        return min(xs), min(ys), max(xs), max(ys)

async def read_all(paths: Iterator[Path], limit: int = 64) -> list[str]:
    sem = asyncio.Semaphore(limit)

    async def one(path: Path) -> str:
        async with sem:
            return await asyncio.to_thread(path.read_text, encoding="utf-8")

    return await asyncio.gather(*(one(p) for p in paths))
"""

TS = """\
import { useCallback, useEffect, useRef, useState } from "react";

type Size = { readonly width: number; readonly height: number };
const EMPTY: Size = { width: 0, height: 0 };

export function useElementSize<T extends Element>() {
  const ref = useRef<T | null>(null);
  const [size, setSize] = useState<Size>(EMPTY);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => {
      const { inlineSize, blockSize } = entry.contentBoxSize[0];
      setSize((prev) =>
        prev.width === inlineSize && prev.height === blockSize
          ? prev
          : { width: inlineSize, height: blockSize },
      );
    });
    observer.observe(node, { box: "content-box" });
    return () => observer.disconnect();
  }, []);

  const reset = useCallback(() => setSize(EMPTY), []);
  return { ref, size, reset } as const;
}
"""

C = """\
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* CRC-32, reflected, polynomial 0xEDB88320. Table-free on purpose: this runs
 * once per font, not once per glyph. */
static uint32_t crc32_update(uint32_t crc, const uint8_t *buf, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        crc ^= buf[i];
        for (int bit = 0; bit < 8; bit++)
            crc = (crc >> 1) ^ (0xEDB88320u & -(crc & 1u));
    }
    return crc;
}

int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++) {
        uint32_t crc = crc32_update(0xFFFFFFFFu, (const uint8_t *)argv[i], strlen(argv[i]));
        printf("%-24s 0x%08X\\n", argv[i], crc ^ 0xFFFFFFFFu);
    }
    return argc > 1 ? 0 : 2;
}
"""

SQL = """\
WITH recent AS (
    SELECT
        e.account_id,
        e.created_at,
        e.amount_cents,
        ROW_NUMBER() OVER (
            PARTITION BY e.account_id
            ORDER BY e.created_at DESC
        ) AS rank,
        SUM(e.amount_cents) OVER (PARTITION BY e.account_id) AS total_cents
    FROM ledger_entries AS e
    WHERE e.created_at >= now() - interval '30 days'
      AND e.status <> 'void'
      AND e.amount_cents <> 0
)
SELECT account_id, created_at, amount_cents, total_cents
FROM recent
WHERE rank <= 3
ORDER BY total_cents DESC, created_at DESC
LIMIT 100;
"""

SHELL = """\
#!/usr/bin/env bash
# Rebuild every weight in parallel, then prove each TTF landed and is newer
# than the source it came from.
set -euo pipefail

readonly OUT="${OUT:-build}"
readonly WEIGHTS=(Light Regular Retina Medium SemiBold Bold)

printf '%s\\n' "${WEIGHTS[@]}" |
    xargs -P "$(nproc)" -I{} ./sc build {}

for w in "${WEIGHTS[@]}"; do
    [[ -s "$OUT/$w.ttf" ]] || { echo "!! $w did not land" >&2; exit 1; }
done

find "$OUT" -maxdepth 1 -name '*.ttf' -newer sources/FiraCode.designspace -print0 |
    xargs -0 -r shasum -a 256 | sort -k2
"""

TABLE = """\
┌─────────────┬───────┬────────┬────────────┬───────────┐
│ weight      │ stems │ x-ht   │ advance    │ use       │
├─────────────┼───────┼────────┼────────────┼───────────┤
│ Light       │  58   │ 0.550  │ 0.640em    │ print     │
│ Regular     │  84   │ 0.550  │ 0.640em    │ editor    │
│ Retina      │  96   │ 0.550  │ 0.640em    │ hidpi     │
│ Medium      │ 108   │ 0.550  │ 0.640em    │ terminal  │
│ SemiBold    │ 124   │ 0.550  │ 0.640em    │ headings  │
│ Bold        │ 140   │ 0.550  │ 0.640em    │ emphasis  │
└─────────────┴───────┴────────┴────────────┴───────────┘

a->b   x=>y    n<=0   p!=q   a&&b   a||b   s::T   v...w   x:::<T>
"""

SAMPLES = [
    ("go", GoLexer(), GO, "a limiter that refills from the clock"),
    ("rust", RustLexer(), RUST, "an enum, a match and a Display impl"),
    ("python", PythonLexer(), PY, "dataclass, property, async gather"),
    ("typescript", TypeScriptLexer(), TS, "a hook with generics and JSX-free types"),
    ("c", CLexer(), C, "hex literals, shifts and a printf table"),
    ("sql", SqlLexer(), SQL, "window functions and a CTE"),
    ("shell", BashLexer(), SHELL, "arrays, pipelines and job control"),
    ("table", TextLexer(), TABLE, "box drawing holds the column grid"),
]

TEXTURE = """\
-> => >>= <<= |> <| <$> <*> ~> -- ---  == != === !== <= >=
:: ::: := ::= .. ... &&& ||| ??? !! ?? ??= %%  <-- --> <=> // //
SOME_CONSTANT  snake_case_name  __init__  a_b_c  4096  3.14159
aiIlL1| rnm gqQ 8008 O0o tTfFj  .,;:'" `~^
"""

# the hex palette (nvim colors/hex.lua, seeded from the mallard)
HEX = {
    "bg": "#17161d", "surface": "#201f29", "surface2": "#272633",
    "border": "#3e3e48", "text": "#e9eaf1", "muted": "#9a9db2",
    "subtle": "#80849a", "faint": "#5c6076", "accent": "#6aa88d",
    "link": "#9fb0cf", "success": "#5fa887", "warn": "#e0a94c",
    "danger": "#e0705a", "plum": "#b39dcc", "orange": "#e08d53",
    "lavender": "#acafc4", "type": "#b5c0d7",
}

# pygments token -> (role, extra style), mirroring colors/hex.lua's decisions
TOKEN_ROLE = {
    "c": ("comment", "italic"), "cp": ("comment", "italic"),
    "k": ("keyword", ""), "kn": ("keyword", ""), "kd": ("keyword", ""),
    "kt": ("type", ""), "kc": ("constant", ""),
    "nf": ("func", ""), "nc": ("type", ""), "nn": ("type", ""),
    "no": ("constant", ""), "nb": ("text", ""), "nd": ("decorator", ""),
    "s": ("string", ""), "s1": ("string", ""), "s2": ("string", ""),
    "sd": ("string", ""), "sa": ("string", ""), "se": ("escape", ""),
    "mi": ("number", ""), "mf": ("number", ""), "mh": ("number", ""),
    "mb": ("number", ""), "mo": ("number", ""),
    "o": ("op", ""), "ow": ("op", ""), "p": ("op", ""),
}

DARK = {
    "text": HEX["text"], "comment": HEX["subtle"], "keyword": HEX["accent"],
    "type": HEX["type"], "constant": HEX["warn"], "func": HEX["link"],
    "string": HEX["success"], "escape": HEX["orange"], "number": HEX["warn"],
    "op": HEX["lavender"], "decorator": HEX["plum"],
}
LIGHT = {
    "text": "#26252e", "comment": "#8b8894", "keyword": "#2f6653",
    "type": "#3c5575", "constant": "#8a5f16", "func": "#3c5c8c",
    "string": "#2c6b4a", "escape": "#9c5418", "number": "#8a5f16",
    "op": "#5c5966", "decorator": "#6d4f8c",
}

# blocks the reader lands on first; everything else starts closed
OPEN_BLOCKS = {"Basic Latin", "Latin-1 Supplement", "General Punctuation",
               "Arrows", "Mathematical Operators"}


def metrics(path: pathlib.Path) -> dict[str, float]:
    """The vertical grid the specimen draws: ascent, descent, x, cap, advance."""
    font = TTFont(path)
    upm = font["head"].unitsPerEm
    os2 = font["OS/2"]
    return {
        "asc": font["hhea"].ascent / upm,
        "desc": abs(font["hhea"].descent) / upm,
        "x": os2.sxHeight / upm,
        "cap": os2.sCapHeight / upm,
        "adv": font["hmtx"][font.getBestCmap()[ord("A")]][0] / upm,
    }


def ink_room(font: TTFont) -> dict[int, tuple[float, float]]:
    """Room the drawer leaves for a glyph, in em: how far the ink reaches left
    of the origin, and how far it reaches right of the advance box.

    A combining mark is drawn on a base letter, so its ink starts a cell right.
    Glyphs that stay inside the advance box are left out of the map.
    """
    upm = font["head"].unitsPerEm
    glyf, hmtx = font["glyf"], font["hmtx"]
    slack = upm // 100
    out: dict[int, tuple[float, float]] = {}
    for cp, name in font.getBestCmap().items():
        glyph = glyf[name]
        if glyph.numberOfContours == 0:
            continue
        adv = hmtx[name][0]
        base = adv if unicodedata.category(chr(cp)) == "Mn" else 0
        lo = max(0, -(base + glyph.xMin))
        hi = max(adv, base + glyph.xMax)
        if lo > slack or hi > adv + slack:
            out[cp] = (round(lo / upm, 3), round(hi / upm, 3))
    return out


def guides(m: dict[str, float]) -> str:
    """Dotted lines at the metrics, drawn inside the glyph box."""
    def hline(pos: float, label: str) -> str:
        return (f'<i class="gline" style="bottom:{pos:.3f}em">'
                f'<span>{label}</span></i>')

    out = [hline(0, "desc"),
           hline(m["desc"], "base"),
           hline(m["desc"] + m["x"], f'x {m["x"]:.3f}'),
           hline(m["desc"] + m["cap"], f'cap {m["cap"]:.3f}'),
           hline(m["desc"] + m["asc"], f'asc {m["asc"]:.3f}')]
    out.append(f'<i class="gvline" style="left:{m["adv"]:.3f}em"></i>')
    out.append(f'<span class="glabel" style="left:{m["adv"]:.3f}em">'
               f'adv {m["adv"]:.3f}</span>')
    return "".join(out)


def slug(weight: str) -> str:
    return f"SpellcasterMono-{weight}.ttf"


def built(weight: str) -> str:
    return f"{weight}.ttf"


def face(fam: str, weight: str) -> str:
    return ("@font-face { font-family:'%s'; "
            "src:url('fonts/%s') format('truetype'); }" % (fam, slug(weight)))


def token_css() -> str:
    out = [".hl { color:%s; }" % HEX["text"],
           ":root.light .hl { color:%s; }" % LIGHT["text"]]
    for name, palette in (("", DARK), (":root.light ", LIGHT)):
        for cls, (role, style) in TOKEN_ROLE.items():
            out.append("%s.hl .%s { color:%s;%s }" % (
                name, cls, palette[role],
                " font-style:italic;" if style else ""))
    return "\n".join(out)


def code_block(source: str, lexer, lang: str, note: str) -> str:
    source = source.expandtabs(4)
    body = pyg_highlight(source, lexer, HtmlFormatter(nowrap=True)).rstrip("\n")
    pad = len(str(source.count("\n") + 1))
    tight = "─" in source
    lines = "\n".join(f'<span class="ln">{i:>{pad}}</span>  {line}'
                      for i, line in enumerate(body.splitlines(), 1))
    return (f'<div class="codebox{" tight" if tight else ""}"><div class="codehead">'
            f'<b>{lang}</b><span>{note}</span></div>'
            f'<pre class="hl">{lines}</pre></div>')


def chip(index: int, weight: str) -> str:
    on = ' class="on"' if weight == "Regular" else ""
    return f'<button data-w="w{index}"{on}>{weight}</button>'


def cell(cp: int, ink: tuple[float, float] | None) -> str:
    ch = chr(cp)
    name = unicodedata.name(ch, "")
    category = unicodedata.category(ch)
    blank = category in ("Cc", "Cf", "Zs")
    classes = [c for c in ("blank" if blank else "",
                           "mark" if category == "Mn" else "") if c]
    attr = f' class="{" ".join(classes)}"' if classes else ""
    if ink:
        attr += f' data-ink="{ink[0]:.3f} {ink[1]:.3f}"'
    title = f"U+{cp:04X} {name.title()}" if name else f"U+{cp:04X}"
    return (f'<figure{attr}'
            f' data-cp="{cp:04X}" data-ch="{html.escape("" if blank else ch)}"'
            f' data-name="{html.escape(name)}" title="{html.escape(title)}">'
            f'<span>{"" if blank else html.escape(ch)}</span>'
            f'<figcaption>U+{cp:04X}</figcaption></figure>')


def blocks_of(cmap) -> list[tuple[str, list[int]]]:
    groups: dict[str, list[int]] = {}
    for cp in sorted(cmap):
        groups.setdefault(fu.block(chr(cp)), []).append(cp)
    return sorted(groups.items(), key=lambda kv: kv[1][0])


def charset(cmap, ink) -> str:
    out = []
    for name, cps in blocks_of(cmap):
        opened = name in OPEN_BLOCKS
        body = "".join(cell(cp, ink.get(cp)) for cp in cps)
        out.append(
            f'<details class="block" data-block="{html.escape(name)}"'
            f' data-open="{int(opened)}"{" open" if opened else ""}>'
            f'<summary><h3>{html.escape(name)}</h3>'
            f'<span class="cnt">{len(cps)}</span></summary>'
            f'<div class="cgrid">{body}</div></details>')
    return "\n".join(out)


SCRIPT = """\
const root = document.documentElement;
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];

$('#theme').addEventListener('click', () => {
  const light = root.classList.toggle('light');
  $('#theme').textContent = light ? 'dark' : 'light';
});

$$('[data-w]').forEach((b) => b.addEventListener('click', () => {
  root.style.setProperty('--spec', b.dataset.w);
  $$('[data-w]').forEach((x) => x.classList.toggle('on', x === b));
}));

const blocks = $$('.block');
const input = $('#q');
const tally = $('#tally');
const total = blocks.reduce((n, b) => n + b.querySelectorAll('figure').length, 0);

function filter() {
  const q = input.value.trim().toLowerCase().replace(/^u\\+/, '');
  const hex = q.toUpperCase();
  let shown = 0;
  for (const block of blocks) {
    const blockHit = q.length > 1 && block.dataset.block.toLowerCase().includes(q);
    let n = 0;
    for (const fig of block.querySelectorAll('figure')) {
      const hit = !q || blockHit || (q.length === 1
        ? fig.dataset.ch === q
        : fig.dataset.cp.includes(hex) || (fig.dataset.name || '').includes(hex));
      fig.hidden = !hit;
      if (hit) n++;
    }
    block.hidden = n === 0;
    block.open = q ? n > 0 : block.dataset.open === '1';
    shown += n;
  }
  tally.textContent = q ? `${shown} of ${total} code points` : `${total} code points`;
}

input.addEventListener('input', filter);
input.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && $('#glyph').hidden) { input.value = ''; filter(); }
});
$('#open').addEventListener('click', () => {
  if (!input.value) blocks.forEach((b) => { b.open = true; });
});
$('#close').addEventListener('click', () => {
  if (!input.value) blocks.forEach((b) => { b.open = false; });
});

const glyph = $('#glyph');
const big = $('#big');
const stage = $('#gstage');
const adv = parseFloat(getComputedStyle(stage).getPropertyValue('--adv')) || 0.64;
let glyphChar = '';
const bytes = new TextEncoder();

function openCp(hex) {
  const fig = document.querySelector(`figure[data-cp="${hex}"]`);
  if (!fig) return false;
  fig.closest('details').open = true;
  show(fig, false);
  return true;
}

function applyHash() {
  const m = location.hash.match(/^#?[Uu]\\+?([0-9A-Fa-f]{1,6})$/);
  if (m && openCp(m[1].toUpperCase().padStart(4, '0'))) return;
  if (!glyph.hidden) hide(false);
}

function show(fig, push = true) {
  if (push) history.pushState(null, '', '#U+' + fig.dataset.cp);
  const ch = fig.dataset.ch;
  $$('.cgrid figure.sel').forEach((f) => f.classList.remove('sel'));
  fig.classList.add('sel');
  const mark = fig.classList.contains('mark');
  const [lo, hi] = fig.dataset.ink ? fig.dataset.ink.split(' ') : [0, adv];
  stage.style.setProperty('--lo', lo);
  stage.style.setProperty('--hi', hi);
  glyphChar = ch;
  big.textContent = mark ? 'e' + ch : ch;
  big.classList.toggle('blank', fig.classList.contains('blank'));
  $('#gnote').textContent = mark ? 'combining mark, shown on a base letter' : '';
  $('#gcp').textContent = 'U+' + fig.dataset.cp;
  $('#gname').textContent = fig.dataset.name || 'no Unicode name';
  $('#gblock').textContent = fig.closest('details').dataset.block;
  $('#gdec').textContent = parseInt(fig.dataset.cp, 16);
  const enc = bytes.encode(ch);
  $('#gutf').textContent = enc.length
    ? [...enc].map((b) => b.toString(16).toUpperCase().padStart(2, '0')).join(' ')
    : 'none, no character';
  glyph.hidden = false;
}

function hide(clear = true) {
  if (clear) history.pushState(null, '', location.pathname + location.search);
  glyph.hidden = true;
  $$('.cgrid figure.sel').forEach((f) => f.classList.remove('sel'));
}

$('.charset').addEventListener('click', (e) => {
  const fig = e.target.closest('figure');
  if (fig) show(fig);
});
$('#gclose').addEventListener('click', hide);
$('#ggrid').addEventListener('change', (e) => {
  root.classList.toggle('nogrid', !e.target.checked);
});

window.addEventListener('popstate', applyHash);
window.addEventListener('hashchange', applyHash);
applyHash();
$('#gcopy').addEventListener('click', (e) => {
  navigator.clipboard?.writeText(glyphChar);
  e.target.textContent = 'copied';
  setTimeout(() => { e.target.textContent = 'copy'; }, 900);
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') hide();
});
"""


def css() -> str:
    return """\
:root { --spec:'sR'; --bg:%(bg)s; --surface:%(surface)s; --surface2:%(surface2)s;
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
p.lede { color:var(--dim); margin:0 0 14px; max-width:74ch; }
h2 { font:600 11px/1 ui-monospace,monospace; color:var(--dim);
     letter-spacing:.14em; text-transform:uppercase; margin:0 0 16px;
     padding-bottom:9px; border-bottom:1px solid var(--border); }
section { margin:0 0 46px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }
nav { display:flex; flex-wrap:wrap; gap:16px; margin:0 0 30px;
      font-size:12px; color:var(--dim); }
nav a { color:var(--dim); }
nav a:hover { color:var(--accent); }

#theme { position:fixed; top:16px; right:16px; z-index:3;
  border:1px solid var(--border); background:var(--surface); color:var(--fg);
  font:12px/1 ui-monospace,monospace; padding:7px 12px; border-radius:6px;
  cursor:pointer; }

.sechead { display:flex; align-items:baseline; justify-content:space-between;
  gap:16px; flex-wrap:wrap; margin:0 0 16px;
  border-bottom:1px solid var(--border); padding-bottom:9px; }
.sechead h2 { border:0; padding:0; margin:0; }
.wchips { display:flex; gap:6px; flex-wrap:wrap; }
.wchips button { border:1px solid var(--border); background:transparent;
  color:var(--dim); font:11px/1 ui-monospace,monospace; padding:5px 8px;
  border-radius:5px; cursor:pointer; }
.wchips button.on { color:var(--fg); background:var(--surface2);
  border-color:var(--accent); }

.sR { font-family:var(--spec); }
.stack { white-space:pre; }

.tabs > input { position:absolute; opacity:0; pointer-events:none; }
.tabs > label { display:inline-block; border:1px solid var(--border);
  border-bottom-color:transparent; border-radius:6px 6px 0 0;
  padding:6px 12px; margin:0 3px -1px 0; font:11px/1.4 ui-monospace,monospace;
  color:var(--dim); cursor:pointer; }
.tabs > input:checked + label { background:var(--surface); color:var(--fg);
  border-color:var(--border); }
.panels > .panel { display:none; }
%(panel_rules)s

.codebox { border:1px solid var(--border); border-radius:0 6px 6px 6px;
  background:var(--surface); margin:0; overflow-x:auto; }
.codehead { display:flex; align-items:baseline; gap:10px;
  font:10px/1 ui-monospace,monospace; color:var(--dim);
  letter-spacing:.12em; text-transform:uppercase; padding:9px 14px;
  border-bottom:1px solid var(--border); }
.codehead b { color:var(--fg); font-weight:600; }
.codehead span { text-transform:none; letter-spacing:.02em; color:var(--faint);
  font-size:11px; }
.codebox pre { margin:0; padding:12px 14px; font-family:var(--spec);
  font-size:14.5px; line-height:1.65; }
.codebox .ln { color:var(--faint); user-select:none; }
.codebox.tight pre { line-height:1.38; }

.sizer { border:1px solid var(--border); border-radius:6px;
  background:var(--surface); padding:6px 14px 10px; margin:0 0 10px;
  overflow-x:auto; }
.sizer .px { font:10px/1.8 ui-monospace,monospace; color:var(--faint);
  letter-spacing:.12em; text-transform:uppercase; }
.sizer .stack { font-size:var(--fs); line-height:1.55; }

.texture { font-size:15px; line-height:1.7; white-space:pre-wrap;
  padding:14px 16px; border:1px solid var(--border); border-radius:6px;
  background:var(--surface); }
.ladder div { white-space:pre; overflow-x:auto; margin:3px 0; font-size:16px; }
.ladder .nm { color:var(--dim); display:inline-block; min-width:10ch; }

.charsetbar { position:sticky; top:0; z-index:2; background:var(--bg);
  display:flex; flex-wrap:wrap; align-items:center; gap:10px;
  padding:10px 0 12px; margin:0 0 6px; border-bottom:1px solid var(--border);
  padding-right:110px; }
.charsetbar input { flex:1 1 260px; max-width:420px; background:var(--surface);
  border:1px solid var(--border); border-radius:6px; color:var(--fg);
  font:12px/1 ui-monospace,monospace; padding:8px 10px; }
.charsetbar input:focus { outline:1px solid var(--accent); }
.charsetbar .mini { border:1px solid var(--border); background:transparent;
  color:var(--dim); font:11px/1 ui-monospace,monospace; padding:7px 9px;
  border-radius:5px; cursor:pointer; }
.charsetbar .mini:hover { color:var(--fg); }
#tally { color:var(--faint); font-size:11px; letter-spacing:.06em; }
.hint { color:var(--faint); font-size:11px; margin:0 0 14px; }

details.block { border-bottom:1px solid var(--border); }
details.block summary { display:flex; align-items:baseline; gap:10px;
  cursor:pointer; padding:10px 2px; list-style:none; }
details.block summary::-webkit-details-marker { display:none; }
details.block summary::before { content:'+'; width:10px; color:var(--faint); }
details.block[open] summary::before { content:'\\2212'; }
details.block h3 { margin:0; font:600 12px/1.4 ui-monospace,monospace;
  color:var(--fg); letter-spacing:.04em; }
details.block .cnt { color:var(--faint); font-size:11px; }
.cgrid { display:grid; grid-template-columns:repeat(auto-fill, minmax(70px, 1fr));
  gap:0; padding:0 0 14px; }
.cgrid figure { margin:0; border:1px solid var(--border); margin:-1px 0 0 -1px;
  display:flex; flex-direction:column; align-items:center;
  padding:11px 2px 6px; cursor:pointer; }
.cgrid figure:hover { background:var(--surface2); }
.cgrid figure.sel { background:var(--surface2);
  box-shadow:inset 0 0 0 1px var(--accent); }
.cgrid figure span { font-family:var(--spec); font-size:21px;
  line-height:1.25; min-height:26px; }
.cgrid figure.blank span { border-bottom:1px dotted var(--faint); min-width:22px; }
.cgrid figcaption { font:9px/1.6 ui-monospace,monospace; color:var(--faint);
  letter-spacing:.02em; }
#glyph { --panel:min(400px, calc(100vw - 32px));
  position:fixed; top:64px; right:16px; bottom:16px;
  width:var(--panel); z-index:4; display:flex;
  flex-direction:column; padding:14px 18px 18px; background:var(--surface);
  border:1px solid var(--border); border-radius:10px; overflow:auto;
  box-shadow:0 18px 60px rgba(0, 0, 0, .45); }
#glyph[hidden] { display:none; }
#glyph header { display:flex; align-items:baseline; justify-content:space-between;
  gap:12px; border-bottom:1px solid var(--border); padding-bottom:10px; }
#gcp { font:600 12px/1.4 ui-monospace,monospace; letter-spacing:.1em; }
#glyph header button, #gcopy { border:1px solid var(--border); background:transparent;
  color:var(--dim); font:11px/1 ui-monospace,monospace; padding:6px 10px;
  border-radius:5px; cursor:pointer; }
#glyph header button:hover, #gcopy:hover { color:var(--fg); border-color:var(--accent); }
.bigshelf { flex:1; display:grid; place-items:center; min-height:200px;
  padding:10px 12px; }
.glyphstage { --lo:0; --hi:.64; --adv:.64;
  position:relative; height:1.38em;
  width:calc((var(--lo) + var(--hi)) * 1em);
  font-size:min(40vh, 300px,
    calc((var(--panel) - 60px) / (var(--lo) + var(--hi)))); }
.glyphbox { position:absolute; top:0; left:calc(var(--lo) * 1em);
  width:calc(var(--adv) * 1em); height:1.38em; }
#big { display:block; font-family:var(--spec); font-size:1em;
  line-height:1.38; white-space:nowrap; }
#big.blank { position:absolute; left:0; bottom:.295em; width:.45em; height:0;
  border-bottom:3px dotted var(--faint); }
.gline { position:absolute; left:0; right:0; border-top:1px dotted var(--faint); }
.gvline { position:absolute; top:0; bottom:0; border-left:1px dotted var(--faint); }
.gline span, .glabel { position:absolute; left:100%%; margin-left:7px;
  font:9px/1 ui-monospace,monospace; color:var(--faint); white-space:nowrap; }
.gline span { top:-5px; }
.glabel { bottom:-15px; transform:translateX(-50%%); }
html.nogrid .gline, html.nogrid .gvline, html.nogrid .glabel { display:none; }
.ghead { display:flex; align-items:center; gap:10px; }
.gtoggle { display:flex; align-items:center; gap:5px; color:var(--dim);
  font:11px/1 ui-monospace,monospace; cursor:pointer; }
.gtoggle input { accent-color:var(--accent); margin:0; }
.bignote { margin:0; text-align:center; color:var(--faint);
  font:11px/1.5 ui-monospace,monospace; }
.bignote:empty { display:none; }
#glyph dl { display:grid; grid-template-columns:auto 1fr; gap:3px 14px; margin:0 0 16px; }
#glyph dt { color:var(--faint); font:10px/1.7 ui-monospace,monospace;
  letter-spacing:.1em; text-transform:uppercase; }
#glyph dd { margin:0; font:12px/1.7 ui-monospace,monospace; word-break:break-word; }
#gcopy { align-self:flex-start; }
@media (max-width:520px) { #glyph { --panel:100vw; top:0; right:0; bottom:0;
  width:var(--panel); border:0; border-radius:0; } }

.dl { display:flex; flex-wrap:wrap; gap:10px; }
.dl a { border:1px solid var(--border); border-radius:6px; padding:7px 12px; }
footer { margin-top:20px; color:var(--dim); font-size:12px; }
""" % {**HEX,
        "panel_rules": "\n".join(
            f"#L{i}:checked ~ .panels > .panel:nth-child({i + 1}) {{ display:block; }}"
            for i in range(len(SAMPLES)))} + "\n" + token_css()


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "fonts").mkdir(parents=True)

    regular = TTFont(BUILD / built("Regular"))
    cmap = regular.getBestCmap()

    for w in WEIGHTS:
        shutil.copy(BUILD / built(w), OUT / "fonts" / slug(w))
    faces = [face(f"w{i}", w) for i, w in enumerate(WEIGHTS)]
    faces.append(face("sR", "Regular"))

    chips = "".join(chip(i, w) for i, w in enumerate(WEIGHTS))
    tabs = "".join(
        f'<input type="radio" name="lang" id="L{i}"{" checked" if i == 0 else ""}>'
        f'<label for="L{i}">{lang}</label>'
        for i, (lang, _, _, _) in enumerate(SAMPLES))
    panels = "".join(
        f'<div class="panel">{code_block(src, lexer, lang, note)}</div>'
        for lang, lexer, src, note in SAMPLES)

    all_blocks = blocks_of(cmap)
    m = metrics(BUILD / built("Regular"))
    guide_html = guides(m)
    stage_style = f' style="--adv:{m["adv"]:.3f};--hi:{m["adv"]:.3f}"'
    doc = f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spellcaster Mono</title>
<style>{chr(10).join(faces)}
{css()}</style>
<button id="theme">light</button>
<div class="wrap">
<h1>Spellcaster Mono</h1>
<p class="lede">A <a href="https://github.com/tonsky/FiraCode">Fira Code</a>
derivative, retuned for a coding texture I like better. Six weights, hinted,
<a href="https://github.com/ryanoasis/nerd-fonts">Nerd Font</a> icons baked in,
{len(cmap)} code points across {len(all_blocks)} Unicode blocks.</p>
<nav>
<a href="#code">code</a><a href="#sizes">editor sizes</a>
<a href="#ligatures">ligatures</a><a href="#weights">weights</a>
<a href="#charset">character set</a><a href="#download">download</a>
</nav>

<section id="code">
<div class="sechead"><h2>code</h2>
<div class="wchips">{chips}</div></div>
<div class="tabs">
{tabs}
<div class="panels">{panels}</div>
</div>
</section>

<section id="sizes">
<h2>editor sizes</h2>
<div class="sizer" style="--fs:13px"><div class="px">13px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>
<div class="sizer" style="--fs:15px"><div class="px">15px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>
<div class="sizer" style="--fs:16px"><div class="px">16px</div><div class="stack sR hl" contenteditable="true" spellcheck="false">for i := 0; i &lt; len(xs); i++ {{ sum += xs[i] * 3.14159 }}  // phase shows at the edges</div></div>
</section>

<section id="ligatures">
<h2>ligatures and punctuation</h2>
<div class="texture sR">{TEXTURE}</div>
</section>

<section id="weights">
<h2>weights</h2>
<div class="ladder">
{chr(10).join(f'<div><span class="nm">{w}</span><span style="font-family:w{i}">Hamburgefonstiv  0123456789  -&gt; =&gt; !=  0.550em</span></div>' for i, w in enumerate(WEIGHTS))}
</div>
</section>

<section id="charset" class="charset">
<h2>character set</h2>
<div class="charsetbar">
<input id="q" type="search" spellcheck="false"
 placeholder="U+0041  ·  arrow  ·  cyrillic  ·  single character">
<button id="open" class="mini">expand all</button>
<button id="close" class="mini">collapse all</button>
<span id="tally">{len(cmap)} code points</span>
</div>
<p class="hint">Every code point in the Regular weight, grouped by Unicode
block. Search by character, code point, or Unicode name. Click a glyph to copy
it.</p>
{charset(cmap, ink_room(regular))}
</section>

<section id="download">
<h2>download</h2>
<div class="dl">{''.join(f'<a href="fonts/{slug(w)}">{w}</a>' for w in WEIGHTS)}</div>
</section>

<footer>SIL Open Font License 1.1. Fira Code
&copy; The Fira Code Project Authors.
<a href="https://github.com/ladydascalie/spellcaster-mono">source</a></footer>
</div>

<aside id="glyph" hidden>
<header><span id="gcp">U+0000</span>
<div class="ghead">
<label class="gtoggle"><input type="checkbox" id="ggrid" checked> grid</label>
<button id="gclose">close</button>
</div></header>
<div class="bigshelf">
<div class="glyphstage" id="gstage"{stage_style}>
<div class="glyphbox" id="gbox">{guide_html}<span id="big"></span></div>
</div>
</div>
<p id="gnote" class="bignote"></p>
<dl>
<dt>name</dt><dd id="gname"></dd>
<dt>block</dt><dd id="gblock"></dd>
<dt>decimal</dt><dd id="gdec"></dd>
<dt>utf-8</dt><dd id="gutf"></dd>
</dl>
<button id="gcopy">copy</button>
</aside>

<script>
{SCRIPT}
</script>
"""
    (OUT / "index.html").write_text(doc)
    print(f"docs/: index.html {len(doc) // 1024} KB, "
          f"{len(cmap)} code points in {len(all_blocks)} blocks, "
          f"{len(SAMPLES)} code specimens, {len(WEIGHTS)} TTFs in docs/fonts/")


if __name__ == "__main__":
    main()
