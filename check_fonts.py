#!/usr/bin/env python3
"""Refuse to screenshot a page whose fonts did not load.

A missing @font-face falls back to whatever fontconfig offers, which changes
every width on the page and makes the screenshot a lie. This measures the
rendered advance of each font in the page and compares it against a family that
cannot exist.

Usage: .venv/bin/python check_fonts.py preview/specimen.html
"""
import pathlib
import re
import subprocess
import sys
import tempfile

URL_RE = re.compile(r"src:\s*url\('file://([^']+)'\)")


def probe(paths: list[pathlib.Path]) -> dict[str, float]:
    faces, spans = [], []
    for i, p in enumerate(paths):
        faces.append(f"@font-face {{ font-family:t{i}; src:url('file://{p}'); }}")
        spans.append(f'<span id="t{i}" style="font-family:t{i}">MMMMMMMMMM</span>')
    spans.append('<span id="bogus" style="font-family:no-such-family-xyz">MMMMMMMMMM</span>')

    page = f"""<!doctype html><meta charset="utf-8">
<style>{''.join(faces)} span {{ font-size:100px; white-space:pre; }}</style>
<body>{''.join(spans)}
<script>
document.fonts.ready.then(() => {{
  const w = id => document.getElementById(id).getBoundingClientRect().width;
  const out = {{}};
  for (const s of document.querySelectorAll('span')) out[s.id] = w(s.id);
  document.body.insertAdjacentHTML('beforeend',
    '<p id=r>RESULT' + JSON.stringify(out) + '</p>');
}});
</script>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as fh:
        fh.write(page)
        tmp = fh.name

    dom = subprocess.run(
        ["chromium", "--headless=new", "--disable-gpu", "--no-sandbox",
         "--virtual-time-budget=6000", "--dump-dom", f"file://{tmp}"],
        capture_output=True, text=True,
    ).stdout
    pathlib.Path(tmp).unlink(missing_ok=True)

    m = re.search(r"RESULT(\{.*?\})</p>", dom, re.S)
    if not m:
        sys.exit("font probe produced no result; cannot verify fonts")
    import json
    raw = json.loads(m.group(1))
    return {k: float(v) for k, v in raw.items()}


def main(argv: list[str]) -> None:
    page = pathlib.Path(argv[1]).resolve()
    paths = [pathlib.Path(u) for u in URL_RE.findall(page.read_text())]
    if not paths:
        print(f"{page.name}: no @font-face to check")
        return

    widths = probe(paths)
    fallback = widths.pop("bogus")
    failed = []
    for i, p in enumerate(paths):
        w = widths[f"t{i}"]
        ok = w != fallback and p.exists()
        print(f"  {'ok  ' if ok else 'FAIL'} {w:8.1f}px  {p.name}")
        if not ok:
            failed.append(p)
    if failed:
        sys.exit(f"{page.name}: {len(failed)} font(s) fell back, refusing to screenshot")


if __name__ == "__main__":
    main(sys.argv)
