#!/usr/bin/env python3
"""The homepage's link preview, images/og.png (1200 x 630): the name, the one-line summary and the
schools on white, above the whole panorama, as the page itself opens.

    python3 _figures/og_home.py [--out images/og.png]

Rendered by headless Chrome, so the name is set in the site's own font. Needs Google Chrome.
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
<style>
html, body {{ width: {W}px; height: {H}px; overflow: hidden; }}
.og {{ height: {H - 293}px; padding: 52px 72px 0; }}
.og h1 {{ font-size: 92px; }}
.og p {{ margin-top: 20px; font-size: 30px; line-height: 1.35; }}
.og ul {{ display: flex; gap: 32px; margin-top: 24px; font-size: 24px; }}
.og li {{ display: flex; align-items: center; gap: 10px; color: var(--muted); }}
.og img {{ width: 26px; height: 26px; object-fit: contain; }}
.view {{ width: {W}px; height: auto; }}
</style></head>
<body>
<div class="og">
  <h1>Tianyi Zhang</h1>
  <p>Representation learning, LLM post-training, and model &amp; agent evaluation</p>
  <ul><li><img src="{u('images/gatech.ico')}" alt="">Georgia Tech</li><li><img src="{u('images/emory.svg')}" alt="">Emory</li></ul>
</div>
<img class="view" src="{u('images/namcha-barwa.jpg')}" alt="">
</body></html>"""


def main() -> None:
    out = pathlib.Path(arg("--out", str(SITE / "images" / "og.png"))).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "og.html"
        src.write_text(page(), encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={tmp}/profile", "--force-device-scale-factor=1", f"--window-size={W},{H}",
                        "--allow-file-access-from-files", "--virtual-time-budget=5000", f"--screenshot={out}",
                        src.as_uri()], check=True, capture_output=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
