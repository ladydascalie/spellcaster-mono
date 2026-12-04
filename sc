#!/bin/bash
# One entry point for the font loop.
#
#   ./sc build [weight...]      rebuild from sources + patches
#   ./sc install                copy the built weights into ~/.local/share/fonts
#   ./sc shot [weight]          build, then A/B screenshot against the baseline
#   ./sc diff [weight]          harfbuzz diff against the baseline: advances + shaped text
#   ./sc catalog                every cv/ss alternate that ships in the source
#   ./sc zoom [fontA fontB]     glyph grid, x-height normalised
#   ./sc focus <characters>     those glyphs only, large, against the target
#   ./sc compare [fontA fontB]  text rows, x-height normalised
#   ./sc site                   regenerate docs/, the GitHub Pages page
#
# Every screenshot passes check_fonts.py first, so a silent fallback to Noto
# cannot reach an image.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

PY=.venv/bin/python
REFERENCE_DIR="${SPELLCASTER_REFERENCE_DIR:-$HOME/.local/share/fonts/reference}"
mkdir -p build

# The reference weight that best matches the one we just built.
reference_for() {
  case "$1" in
    Light)    echo "$REFERENCE_DIR/reference-Light.ttf" ;;
    Medium)   echo "$REFERENCE_DIR/reference-Medium.ttf" ;;
    SemiBold) echo "$REFERENCE_DIR/reference-Medium.ttf" ;;
    Bold)     echo "$REFERENCE_DIR/reference-Bold.ttf" ;;
    *)        echo "$REFERENCE_DIR/reference-Regular.ttf" ;;
  esac
}

install_fonts() {
  local dir="$HOME/.local/share/fonts/SpellcasterMono"
  mkdir -p "$dir"
  for f in build/*.ttf; do
    case "$(basename "$f")" in baseline-*) continue ;; esac
    cp "$f" "$dir/"
  done
  fc-cache -f "$dir" > /dev/null
  echo "installed: $(ls "$dir" | tr '\n' ' ')"
}

shoot() {
  local name="$1" width="${2:-1700}" height="${3:-1200}"
  $PY check_fonts.py "preview/${name}.html"
  chromium --headless=new --disable-gpu --hide-scrollbars --no-sandbox \
    --force-device-scale-factor=2 --window-size="${width},${height}" \
    --screenshot="build/${name}.png" --virtual-time-budget=8000 \
    "file://$PWD/preview/${name}.html" > "build/chromium.log" 2>&1
  echo "build/${name}.png"
}

cmd="${1:-shot}"
shift || true

case "$cmd" in
  build)
    $PY build.py "$@"
    ;;
  shot)
    weight="${1:-Regular}"
    $PY build.py "$weight"
    # the pristine build is kept only for ./sc diff, never shown against the target
    [ -f "build/baseline-${weight}.ttf" ] || cp "build/${weight}.ttf" "build/baseline-${weight}.ttf"
    install_fonts
    $PY make_specimen.py "build/${weight}.ttf" "$(reference_for "$weight")" > /dev/null
    shoot specimen 1800 1250
    ;;
  install)
    install_fonts
    ;;
  diff)
    weight="${1:-Regular}"
    $PY shapes.py "build/baseline-${weight}.ttf" "build/${weight}.ttf"
    ;;
  catalog)
    $PY make_catalog.py
    shoot catalog 900 1500
    ;;
  zoom)
    $PY make_zoom.py "$@"
    shoot zoom 1400 2100
    ;;
  focus)
    chars="${1:?usage: ./sc focus <characters>}"
    $PY make_zoom.py "focus=$chars" > /dev/null
    shoot focus 1500 700
    ;;
  compare)
    $PY make_compare.py "$@"
    shoot compare 1700 1800
    ;;
  site)
    $PY make_site.py
    ;;
  *)
    echo "unknown command: $cmd" >&2
    sed -n '2,14p' "$0" >&2
    exit 1
    ;;
esac
