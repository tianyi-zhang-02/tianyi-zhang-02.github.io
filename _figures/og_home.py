#!/usr/bin/env python3
"""The homepage's link preview, images/og.png (1200 x 630): the sky card as the page draws it, in ink on
the card's grey, with the schools, the name and the one-line summary over it.

    python3 _figures/og_home.py [--hour 10] [--month 12] [--out images/og.png]

The sky is ascii-sky.js itself, run by headless Chrome on a page made here. It follows the clock and
the season, so the hour and month are fixed (theme-init.js reads ?hour= and ?month=), and so are its
random numbers and its moment (?t=), so the same arguments draw the same picture. Needs Google Chrome.
"""
from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile

SITE = pathlib.Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1200, 630


def arg(name: str, default: str) -> str:
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def page() -> str:
    u = lambda name: (SITE / name).as_uri()
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="{u('site.css')}">
<script>(function () {{ var s = 42; Math.random = function () {{ s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }}; }})();</script>
<script src="{u('theme-init.js')}"></script>
<style>
html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: var(--card); }}
body::before {{ display: none; }}
.og {{ position: relative; width: {W}px; height: {H}px; min-height: 0; border-radius: 0; }}
.og-copy {{ position: absolute; left: 88px; right: 88px; bottom: 84px; z-index: 1; }}
.og-schools {{ display: flex; align-items: center; gap: 14px; color: var(--muted); font: 500 24px/1 var(--sans); }}
.og-schools span {{ display: inline-flex; align-items: center; gap: 10px; }}
.og-schools img {{ display: block; width: 26px; height: 26px; }}
.og-schools i {{ width: 1px; height: 22px; background: var(--line-2); }}
.og-name {{ margin: 30px 0 0; font: 600 112px/1 var(--display); letter-spacing: -.025em; color: var(--ink); }}
.og-line {{ margin: 30px 0 0; font: 400 30px/1.3 var(--sans); color: var(--muted); }}
</style></head>
<body class="portfolio-refined">
<div class="card sky-hero og"><canvas class="ascii-sky" aria-hidden="true"></canvas>
  <div class="og-copy">
    <div class="og-schools"><span><img src="{u('images/gatech.ico')}" alt="">Georgia Tech</span><i></i><span><img src="{u('images/emory.svg')}" alt="">Emory</span></div>
    <h1 class="og-name">Tianyi Zhang</h1>
    <p class="og-line">Representation learning, LLM post-training, and model &amp; agent evaluation</p>
  </div>
</div>
<script src="{u('ascii-sky.js')}"></script>
</body></html>"""


def main() -> None:
    out = pathlib.Path(arg("--out", str(SITE / "images" / "og.png"))).resolve()
    query = f"?hour={arg('--hour', '10')}&month={arg('--month', '12')}&t={arg('--t', '3')}"
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "og.html"
        src.write_text(page(), encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={tmp}/profile", "--force-device-scale-factor=1", f"--window-size={W},{H}",
                        "--allow-file-access-from-files", "--virtual-time-budget=5000", f"--screenshot={out}",
                        src.as_uri() + query], check=True, capture_output=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
