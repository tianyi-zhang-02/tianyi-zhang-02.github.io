#!/usr/bin/env python3
"""Share images for the blog: one 1200 x 630 PNG per post, _blog/posts/<slug>/share.png, which build.py
names as the post's og:image, so a link to the post previews as that post and not as the homepage.

    python3 _blog/share.py            run after changing a post's title, topics or cover; then build.py

Each image looks like the post's featured card: the title on the card's grey, beside the post's cover
figure (its phone version, which is drawn with larger labels) on white. It is rendered by headless
Chrome from a small HTML page, so the title is set in the same system font as the site. Needs Google
Chrome; build.py itself does not.
"""
from __future__ import annotations

import html
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build  # noqa: E402  (read_post, POSTS, AUTHOR)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H = 1200, 630
THEMES = {"light": dict(card="#f5f5f7", page="#ffffff", ink="#1d1d1f", muted="#6e6e73"),
          "dark": dict(card="#161617", page="#000000", ink="#f5f5f7", muted="#a1a1a6")}
FONT = '"SF Pro Display", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'


def figure(p: dict, theme: str) -> pathlib.Path | None:
    if not p["cover"] or not p["assets"]:
        return None
    for name in (f"{p['cover']}-phone-{theme}.svg", f"{p['cover']}-{theme}.svg"):
        if (p["assets"] / name).exists():
            return p["assets"] / name
    return None


def card(p: dict, theme: str) -> str:
    t, e = THEMES[theme], html.escape
    fig = figure(p, theme)
    img = f'<div class="fig"><img src="{fig.as_uri()}" alt=""></div>' if fig else ""
    topics = " · ".join(p["topics"])
    return f"""<!doctype html><meta charset="utf-8"><style>
html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; }}
body {{ box-sizing: border-box; display: grid; grid-template-columns: {"1fr 460px" if fig else "1fr"}; gap: 56px;
  padding: 56px; background: {t['card']}; color: {t['ink']}; font-family: {FONT}; -webkit-font-smoothing: antialiased; }}
.text {{ display: flex; flex-direction: column; justify-content: space-between; padding: 8px 0 8px 8px; }}
.by {{ font-size: 26px; font-weight: 600; color: {t['muted']}; letter-spacing: -.01em; }}
h1 {{ margin: 0; font-size: {64 if len(p['title']) < 40 else 58}px; line-height: 1.07; font-weight: 600; letter-spacing: -.022em; }}
.meta {{ font-size: 24px; color: {t['muted']}; }}
.fig {{ display: grid; place-items: center; padding: 24px; border-radius: 32px; background: {t['page']}; }}
.fig img {{ width: 100%; height: 100%; object-fit: contain; }}
</style>
<div class="text"><div class="by">{e(build.AUTHOR)} · Blog</div><h1>{e(p['title'])}</h1><div class="meta">{e(topics)}</div></div>{img}"""


def render(page: str, out: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "card.html"
        src.write_text(page, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={tmp}/profile", "--force-device-scale-factor=1", f"--window-size={W},{H}",
                        "--allow-file-access-from-files", "--virtual-time-budget=2000", f"--screenshot={out}", src.as_uri()],
                       check=True, capture_output=True)


def main() -> None:
    theme = sys.argv[sys.argv.index("--theme") + 1] if "--theme" in sys.argv else "light"
    out_dir = pathlib.Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else None
    for path in sorted([*build.POSTS.glob("*.md"), *build.POSTS.glob("*.html")]):
        p = build.read_post(path)
        if not p:
            continue
        if out_dir:
            out = out_dir / f"{p['slug']}-{theme}.png"
        else:
            if not p["assets"]:
                p["assets"] = path.with_suffix("")
                p["assets"].mkdir()
            out = p["assets"] / "share.png"
        render(card(p, theme), out)
        print("wrote", out.relative_to(build.SITE) if out.is_relative_to(build.SITE) else out)


if __name__ == "__main__":
    main()
