#!/usr/bin/env python3
"""Build the blog from Markdown.

    python3 _blog/build.py

Each post is one file in _blog/posts/, named after its address (engine-forgets.html ->
/blog/engine-forgets/), written in Markdown (.md) or as an HTML fragment (.html), and opening with a
few lines of front matter:

    ---
    title: The title
    date: 2026-12-08
    summary: One line.     (optional; shown under the title and in the lists. Without it the lists
                            show the first paragraph and the post shows no subtitle)
    order: 1               (optional; on the same date a higher order is listed first)
    lang: zh-Hans          (optional; en by default)
    draft: true            (optional; a draft is not built)
    ---

A folder beside it with the same name (posts/engine-forgets/) holds its figures; they are copied next
to the page, so the post refers to them by file name.

The script writes blog/index.html, blog/<slug>/index.html and blog/feed.xml, and rewrites the latest
posts between the blog:start and blog:end markers in index.html. Every page it writes is plain HTML
that shares site.css, script.js and glass.js with the homepage. TeX between \\[ \\], $$ $$, \\( \\) or
$ $ becomes MathML through the vendored KaTeX (math.cjs, needs Node); Jekyll on GitHub Pages ignores
this folder because its name starts with an underscore.

Needs Python 3.9+ and the markdown package (pip install markdown).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys

import markdown
from markdown.extensions.toc import TocExtension, slugify_unicode

HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent
POSTS = HERE / "posts"
OUT = SITE / "blog"
ORIGIN = "https://tianyi-zhang-02.github.io"
AUTHOR = "Tianyi Zhang"
EMAIL = "zhangtianyi975@gmail.com"
HOME_LATEST = 3

# ---------------------------------------------------------------------------------------- reading

FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
FENCE = re.compile(r"(^```.*?^```[ \t]*$)", re.S | re.M)
MATH = re.compile(
    r"\\\[(?P<d1>.+?)\\\]"                        # \[ display \]
    r"|\$\$(?P<d2>.+?)\$\$"                       # $$ display $$
    r"|\\\((?P<i1>.+?)\\\)"                       # \( inline \)
    r"|(?<![\\$\w])\$(?=\S)(?P<i2>[^$\n]+?)(?<=\S)\$(?![\w$])",   # $inline$, not prices
    re.S,
)


def read_post(path: pathlib.Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    m = FRONT.match(text)
    if not m:
        sys.exit(f"{path.name}: needs front matter (title and date)")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    if meta.get("draft", "").lower() == "true":
        return None
    for key in ("title", "date"):
        if not meta.get(key):
            sys.exit(f"{path.name}: front matter needs {key}")
    body = text[m.end():].lstrip("\n")
    # the title is the page's heading; drop a leading "# Title" that repeats it
    first = body.split("\n", 1)
    if first[0].startswith("# ") and first[0][2:].strip() == meta["title"]:
        body = first[1].lstrip("\n") if len(first) > 1 else ""
    return {
        "slug": path.stem,
        "title": meta["title"],
        "date": dt.date.fromisoformat(meta["date"]),
        "lang": meta.get("lang", "en"),
        "summary": meta.get("summary", ""),
        "order": int(meta.get("order", 0)),
        "kind": path.suffix,
        "assets": path.with_suffix("") if path.with_suffix("").is_dir() else None,
        "source": body,
    }


def render_math(items: list[tuple[str, bool]]) -> list[str]:
    if not items:
        return []
    run = subprocess.run(["node", str(HERE / "math.cjs")], input=json.dumps(items), capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def to_html(source: str) -> tuple[str, list[tuple[str, bool]]]:
    """Markdown to HTML, with each piece of TeX left as a token for body_html to fill in."""
    found: list[tuple[str, bool]] = []

    def stash(m: re.Match) -> str:
        display = m.group("d1") is not None or m.group("d2") is not None
        tex = next(g for g in (m.group("d1"), m.group("d2"), m.group("i1"), m.group("i2")) if g is not None)
        found.append((tex.strip(), display))
        token = f"MATHTOKEN{len(found) - 1}X"
        return f"\n\n{token}\n\n" if display else token

    parts = FENCE.split(source)
    source = "".join(part if i % 2 else MATH.sub(stash, part) for i, part in enumerate(parts))
    out = markdown.markdown(
        source,
        extensions=["fenced_code", "tables", "footnotes", "sane_lists", TocExtension(slugify=slugify_unicode, toc_depth="2-3")],
        output_format="html",
    )
    return out, found


def body_html(post: dict) -> str:
    """The post's HTML: Markdown converted, or an HTML fragment as written; TeX rendered as MathML."""
    if post["kind"] == ".html":
        out, found = post["source"], []
    else:
        out, found = to_html(post["source"])
    rendered = render_math(found)
    for i, (math, (_, display)) in enumerate(zip(rendered, found)):
        token = f"MATHTOKEN{i}X"
        if display:
            out = out.replace(f"<p>{token}</p>", f'<div class="math-block">{math}</div>')
        out = out.replace(token, math)
    # a wide table scrolls on its own on a phone instead of widening the page
    return re.sub(r"<table\b(.*?)</table>", r'<div class="table-wrap"><table\1</table></div>', out, flags=re.S)


def plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def excerpt(body_html: str) -> str:
    for para in re.findall(r"<p>(.*?)</p>", body_html, re.S):
        # skip formulas and a lone italic note ahead of the text
        if "<math" not in para and not re.fullmatch(r"\s*<em>.*</em>\s*", para, re.S):
            text = re.sub(r"\s+", " ", plain(para))
            if text:
                return text
    return ""


def minutes(body_html: str) -> int:
    text = plain(re.sub(r"<math.*?</math>", "", body_html, flags=re.S))
    cjk = len(re.findall(r"[㐀-鿿豈-﫿]", text))
    words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text))
    return max(1, round(cjk / 400 + words / 230))


# ---------------------------------------------------------------------------------------- writing

def long_date(d: dt.date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def short_date(d: dt.date) -> str:
    return f"{d:%b} {d.day}, {d.year}"


def versions() -> dict[str, str]:
    """Reuse the homepage's cache-busting numbers, so every page asks for the same files."""
    home = (SITE / "index.html").read_text(encoding="utf-8")
    return dict(re.findall(r'/?([\w-]+\.(?:css|js))\?v=(\d+)', home))


def asset(name: str, v: dict[str, str]) -> str:
    return f"/{name}?v={v[name]}" if name in v else f"/{name}"


ICON = re.search(r'<link rel="icon" href="([^"]+)">', (SITE / "index.html").read_text(encoding="utf-8")).group(1)
CSP = ("default-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'; script-src 'self'; "
       "style-src 'self'; img-src 'self' data:; media-src 'none'; frame-src 'none'; connect-src 'none'; "
       "font-src 'self'; worker-src 'none'; upgrade-insecure-requests")
THEME_TOGGLE = """<button class="theme-toggle" type="button" aria-label="Switch colour theme" title="Switch colour theme">
      <svg class="tt-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.6v2.2M12 19.2v2.2M4.2 12H2M22 12h-2.2M6.5 6.5 4.9 4.9M19.1 19.1l-1.6-1.6M17.5 6.5l1.6-1.6M4.9 19.1l1.6-1.6"/></svg>
      <svg class="tt-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.4A8.4 8.4 0 0 1 9.6 4a8.4 8.4 0 1 0 10.4 10.4Z"/></svg>
    </button>"""


def page(*, title: str, description: str, path: str, kind: str, current: str, main: str, v: dict[str, str]) -> str:
    e = html.escape
    url = ORIGIN + path
    return f"""<!doctype html>
<html lang="en" data-page="blog">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#ffffff">
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{ORIGIN}/images/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="{AUTHOR} — Blog" href="/blog/feed.xml">
<link rel="icon" href="{ICON}">
<link rel="stylesheet" href="{asset('site.css', v)}">
<script src="{asset('theme-init.js', v)}"></script>
</head>
<body class="portfolio-refined">

<a class="skip-to-profile" href="#content">Skip to content</a>

<header class="portfolio-bar glass" data-refract="28">
  <div class="portfolio-bar-inner">
    <a class="portfolio-wordmark" href="/">{AUTHOR}</a>
    <nav class="bar-links" aria-label="Site">
      <a href="/">Home</a>
      <a href="/blog/" aria-current="{current}">Blog</a>
    </nav>
    {THEME_TOGGLE}
    <a class="bar-cta" href="mailto:{EMAIL}">Email</a>
  </div>
</header>

<main class="page blog" id="content">
{main}
</main>

<footer class="onepage-footer"><span>© <span id="yr">{dt.date.today().year}</span> {AUTHOR}</span><span class="footer-links"><a href="/blog/feed.xml">RSS</a><a href="#content">Back to top</a></span></footer>

<script src="{asset('script.js', v)}"></script>
<script defer src="{asset('glass.js', v)}"></script>
</body>
</html>
"""


def rows(posts: list[dict], heading: str) -> str:
    e = html.escape
    out = []
    for p in posts:
        lang = f' lang="{p["lang"]}"' if p["lang"] != "en" else ""
        out.append(f"""  <li class="post-row">
    <a href="/blog/{p['slug']}/" data-post="{p['slug']}">
      <time class="post-date" datetime="{p['date'].isoformat()}">{short_date(p['date'])}</time>
      <div class="post-text">
        <{heading} class="post-name"{lang}>{e(p['title'])}</{heading}>
        <span class="post-excerpt"{lang}>{e(p['excerpt'])}</span>
        <span class="post-read">{p['minutes']} min read</span>
      </div>
    </a>
  </li>""")
    return "\n".join(out)


def post_page(p: dict, newer: dict | None, older: dict | None, v: dict[str, str]) -> str:
    e = html.escape
    lang = f' lang="{p["lang"]}"' if p["lang"] != "en" else ""
    pager = []
    for post, rel, label in ((older, "prev", "Older"), (newer, "next", "Newer")):
        if post:
            plang = f' lang="{post["lang"]}"' if post["lang"] != "en" else ""
            pager.append(f'<a class="pager-card" href="/blog/{post["slug"]}/" rel="{rel}" data-post="{post["slug"]}"><span class="pager-label">{label}</span><span class="pager-name"{plang}>{e(post["title"])}</span></a>')
    pager_html = f'\n      <nav class="post-pager" aria-label="More posts">{"".join(pager)}</nav>' if pager else ""
    dek = f'\n      <p class="post-dek"{lang}>{e(p["summary"])}</p>' if p["summary"] else ""
    main = f"""  <article class="post" data-post="{p['slug']}">
    <header class="post-head">
      <p class="post-meta"><a class="post-crumb" href="/blog/">Blog</a><time datetime="{p['date'].isoformat()}">{long_date(p['date'])}</time><span>{p['minutes']} min read</span></p>
      <h1 class="post-title"{lang}>{e(p['title'])}</h1>{dek}
    </header>
    <div class="post-body"{lang}>
{p['html']}
    </div>
    <footer class="post-foot">{pager_html}
      <a class="more" href="/blog/">All posts</a>
    </footer>
  </article>"""
    return page(title=f"{p['title']} — {AUTHOR}", description=p["excerpt"], path=f"/blog/{p['slug']}/", kind="article",
                current="true", main=main, v=v)


def index_page(posts: list[dict], v: dict[str, str]) -> str:
    main = f"""  <header class="grid blog-head">
    <h1 class="blog-title span-12">Blog</h1>
  </header>
  <section class="grid" aria-labelledby="all-posts">
    <h2 class="visually-hidden" id="all-posts">All posts</h2>
    <ol class="post-list span-12">
{rows(posts, "h3")}
    </ol>
  </section>"""
    return page(title=f"Blog — {AUTHOR}", description=f"Writing by {AUTHOR}.", path="/blog/", kind="website",
                current="page", main=main, v=v)


def feed(posts: list[dict]) -> str:
    e = html.escape
    items = "".join(f"""
  <item>
    <title>{e(p['title'])}</title>
    <link>{ORIGIN}/blog/{p['slug']}/</link>
    <guid>{ORIGIN}/blog/{p['slug']}/</guid>
    <pubDate>{dt.datetime.combine(p['date'], dt.time(12)).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>
    <description>{e(p['excerpt'])}</description>
  </item>""" for p in posts)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
<channel>
  <title>{AUTHOR} — Blog</title>
  <link>{ORIGIN}/blog/</link>
  <description>Writing by {AUTHOR}.</description>
  <language>en</language>{items}
</channel>
</rss>
"""


def main() -> None:
    sources = sorted([*POSTS.glob("*.md"), *POSTS.glob("*.html")])
    posts = [p for p in (read_post(f) for f in sources) if p]
    slugs = [p["slug"] for p in posts]
    if len(set(slugs)) != len(slugs):
        sys.exit("two posts share an address: " + ", ".join(sorted(s for s in slugs if slugs.count(s) > 1)))
    posts.sort(key=lambda p: (p["date"], p["order"], p["slug"]), reverse=True)
    for p in posts:
        p["html"] = body_html(p)
        p["excerpt"] = p["summary"] or excerpt(p["html"])
        p["minutes"] = minutes(p["html"])
    v = versions()

    OUT.mkdir(exist_ok=True)
    keep = {p["slug"] for p in posts}
    for old in OUT.iterdir():                      # a post that was removed or turned back into a draft
        if old.is_dir() and old.name not in keep:
            shutil.rmtree(old)
    for i, p in enumerate(posts):
        newer = posts[i - 1] if i else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        folder = OUT / p["slug"]
        if folder.exists():
            shutil.rmtree(folder)
        if p["assets"]:
            shutil.copytree(p["assets"], folder)
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(post_page(p, newer, older, v), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(posts, v), encoding="utf-8")
    (OUT / "feed.xml").write_text(feed(posts), encoding="utf-8")

    home_path = SITE / "index.html"
    home = home_path.read_text(encoding="utf-8")
    block = re.compile(r"(<!-- blog:start[^>]*-->\n).*?(\s*<!-- blog:end -->)", re.S)
    if not block.search(home):
        sys.exit("index.html: blog:start / blog:end markers not found")
    home = block.sub(lambda m: m.group(1) + rows(posts[:HOME_LATEST], "h3") + m.group(2), home)
    home_path.write_text(home, encoding="utf-8")
    print(f"built {len(posts)} post(s): " + ", ".join(p["slug"] for p in posts))


if __name__ == "__main__":
    main()
