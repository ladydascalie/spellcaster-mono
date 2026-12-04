# Spellcaster Mono

A [Fira Code](https://github.com/tonsky/FiraCode) derivative, retuned for a
coding texture I like better: a wider cell, a taller x-height, square dots,
and every glyph whose shape annoyed me at a terminal redrawn. Six weights,
hinted, with Nerd Font icons baked in.

## Install

Arch, or anything with `fc-cache`:

```
git clone https://github.com/ladydascalie/spellcaster-mono
cd spellcaster-mono
./sc build && ./sc install     # needs python, uv, fontmake (pip), chromium
```

Or take a built TTF from `build/` after running the build once. The fonts
install to `~/.local/share/fonts/SpellcasterMono` and appear as
`Spellcaster Mono` in Light, Regular, Retina, Medium, SemiBold, Bold.

## The loop

`sc` is one entry point. Every screenshot passes `check_fonts.py` first, so a
silent fallback to another font cannot reach a picture.

```
./sc build [weights]   # sources + patches -> work/ -> build/<Weight>.ttf
./sc shot [weight]     # build + install + A/B specimen png
./sc diff [weight]     # harfbuzz diff vs the pristine baseline
./sc focus <chars>     # those glyphs, large, ours over the reference
./sc compare / zoom    # whole-glyph pages, x-height normalised
./sc catalog           # every cv/ss alternate the source ships
./sc install           # copy weights into ~/.local/share/fonts
./sc site              # regenerate docs/, the GitHub Pages page
```

`analyze.py FONT_A FONT_B [glyphs...]` reports per-glyph ink box, stem width,
contour and point count, all normalised by x-height. Every patch below starts
from that measurement.

## The patches

`patches/*.py` run in name order; each exposes `apply(fonts, designspace)`.

| patch | what it does |
|---|---|
| 01_metrics | advance 0.640em, x-height 0.550, line box 1.380; capitals keep cap height |
| 02_width | 1.068x cell fill |
| 03_dots | square dots, detected by containment not winding |
| 04_underline | underscore onto the baseline |
| 05_four | closed counter in 4 |
| 06_squeeze | width outliers (w g s x l r) with falloff, stems keep weight |
| 07_k | the junction, scaled by the master's stem width |
| 08_quotes | quote band and widths |
| 09_liga | ligatures published under liga as well as calt |
| 10_single_g | cv02 baked into ccmp |
| 11_gdef | only true combining marks classed as marks |
| 12_accents | grave/acute on a steeper wedge with horizontal caps |
| 13_r | arm swept and cut at a vertical face |
| 14_one | wide foot, flag cut flush above it |
| 15_g_ear | ear flattened into the bowl's top |
| 16_serifs | i-family bottom serif overhangs and band |
| 17_nerd | Nerd Font icons added to every build |

## The site

`make_site.py` renders `docs/` for
[GitHub Pages](https://ladydascalie.github.io/spellcaster-mono/): eight code
specimens behind language tabs, the specimen weight switchable, editor sizes,
the weight ladder, and the whole character set grouped by Unicode block with a
search that takes a character, a code point (U+2500) or a Unicode name. It
reads the built TTFs, so run `./sc build` first.

```
./sc site
```

## Nerd icons

The icon glyphs are harvested at build time from any Nerd Font TTF. Point
the `SPELLCASTER_NERD` environment variable at one; with none set the patch
skips and you still get a complete font, powerline included.

The icons come from the [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts)
project (MIT) and the sets it aggregates: Font Awesome, Material Design,
Codicons, Octicons, Devicons, Weather Icons, Seti UI and others.

## Licence

SIL Open Font License 1.1. Fira Code's copyright and this face's additions
are both named in `LICENSE`.
