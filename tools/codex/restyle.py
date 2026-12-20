"""Re-render codex/items.html, codex/voyagers.html and codex/builds.html from the current
templates and base.css, keeping the game data already baked into each page.

Use it after a style or layout change to the templates, when you don't want to wait for
(or can't run) the full rebuild from the game. It does exactly what build_codex.py's
page() does, with the data taken from the page that is already published.
Run from the repository root: python tools/codex/restyle.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "codex")
BASE = open(os.path.join(HERE, "base.css"), encoding="utf-8").read()
DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)

for name in ("items.html", "voyagers.html", "builds.html"):
    out = os.path.join(OUT, name)
    m = DATA.search(open(out, encoding="utf-8").read())
    if not m:
        raise SystemExit(f"{name}: no data block found; run build_codex.py instead")
    html = open(os.path.join(HERE, name), encoding="utf-8").read().replace("/*BASECSS*/", BASE)
    html = html.replace("/*DATA*/", m.group(1))
    open(out, "w", encoding="utf-8").write(html)
    print(name, len(html))
