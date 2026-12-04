"""Name a font file the way its name table does, so a preview page can say what
it is drawing instead of showing an anonymous f0.
"""

import os
import pathlib

from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent

# The design target. Every visual page compares against this, never against
# Fira Code: the baseline is history, and only the numeric diff still uses it.
REFERENCE = pathlib.Path(os.environ.get(
    "SPELLCASTER_REFERENCE",
    pathlib.Path.home() / ".local/share/fonts/reference/reference-Regular.ttf"))


def family(path: pathlib.Path) -> str:
    """Typographic family and style, falling back to the legacy pair."""
    font = TTFont(path)
    names = {}
    for record in font["name"].names:
        if record.platformID == 3:
            names.setdefault(record.nameID, record.toUnicode())
    family = names.get(16) or names.get(1) or "?"
    style = names.get(17) or names.get(2) or "Regular"
    return f"{family} {style}".strip()


def label(path: pathlib.Path) -> tuple[str, str]:
    """(family and style, path shown relative to the project when possible)."""
    path = pathlib.Path(path).resolve()
    try:
        shown = path.relative_to(ROOT).as_posix()
    except ValueError:
        shown = path.name
    return family(path), shown
