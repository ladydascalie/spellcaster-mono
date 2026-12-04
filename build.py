#!/usr/bin/env python3
"""Build the working font.

  1. copy pristine UFOs (sources/) into work/
  2. run every patches/*.py in name order; each exposes apply(fonts, designspace)
     where fonts are ufoLib2 masters (light first) and designspace is the
     DesignSpaceDocument that will be handed to fontmake
  3. fontmake work/FiraCode.designspace -> build/<weight>.ttf, autohinted
     (ttfautohint-py; hints steer the rasterizer, outlines stay identical)

Usage: ./build.py [weights...]      default: Regular
"""
import pathlib
import shutil
import subprocess
import sys

import ufoLib2
from fontTools.designspaceLib import DesignSpaceDocument

ROOT = pathlib.Path(__file__).resolve().parent
WORK = ROOT / "work"
DS_PATH = WORK / "FiraCode.designspace"
FAMILY = "Spellcaster Mono"
WEIGHTS = ("Light", "Regular", "Retina", "Medium", "SemiBold", "Bold")


def sync_work() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(ROOT / "sources", WORK)


def apply_patches() -> None:
    ds = DesignSpaceDocument.fromfile(DS_PATH)
    fonts = [(ufoLib2.Font.open(WORK / src.filename), WORK / src.filename)
             for src in ds.sources]
    for path in sorted((ROOT / "patches").glob("*.py")):
        namespace: dict = {"__file__": str(path)}
        exec(compile(path.read_text(), str(path), "exec"), namespace)
        fn = namespace.get("apply")
        if fn is None:
            print(f"skip {path.name}: no apply()")
            continue
        fn([f for f, _ in fonts], ds)
        print(f"applied {path.name}")
    for font, path in fonts:
        font.save(path, overwrite=True)
    ds.write(DS_PATH)


def build(weights: list[str]) -> None:
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    for weight in weights:
        # -a: run ttfautohint (pip ttfautohint-py). Hints steer the rasterizer;
        # the outline coordinates stay identical.
        cmd = [
            str(ROOT / ".venv/bin/fontmake"), "-m", str(DS_PATH),
            "-o", "ttf", "-i", f"{FAMILY} {weight}",
            "-a", "--output-path", str(out / f"{weight}.ttf"),
        ]
        log = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        (out / "fontmake.log").write_text(log.stdout + log.stderr)
        if log.returncode:
            print(log.stdout[-3000:], log.stderr[-3000:])
            sys.exit(f"fontmake failed for {weight}")
        print(f"built build/{weight}.ttf")


def main(argv: list[str]) -> None:
    weights = argv[1:] or ["Regular"]
    for w in weights:
        if w not in WEIGHTS:
            sys.exit(f"unknown weight {w}; pick from {', '.join(WEIGHTS)}")
    sync_work()
    apply_patches()
    build(weights)


if __name__ == "__main__":
    main(sys.argv)
