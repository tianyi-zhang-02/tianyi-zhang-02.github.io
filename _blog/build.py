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
    topics: Inference, RL  (optional; /blog/ can be narrowed to one topic, and a post links to its topics)
    featured: true         (optional; the post /blog/ and the homepage show first, as a card. Without
                            one, the newest post is featured)
    cover: fig2            (optional; a figure from the post's folder for that card; fig2 means
                            fig2-light.svg and fig2-dark.svg if both exist, else the file fig2)
    lang: zh-Hans          (optional; en by default)
    draft: true            (optional; a draft is not built)
    ---

A folder beside it with the same name (posts/engine-forgets/) holds its figures; they are copied next
to the page, so the post refers to them by file name.

Inside a post:
  - Key takeaways and notes are callouts. In Markdown, open one with "::: takeaways" or "::: note" (or
    "::: note Any label") on its own line and close it with ":::"; in an HTML post, write
    <aside class="callout takeaways"><p class="callout-label">Key takeaways</p> ... </aside>.
  - ==text== in Markdown, or <mark> in HTML, highlights a key sentence.
  - The terms in terms.json are explained in place: the first use of each in a post becomes a link to
    our Cooking AGI note that shows its definition on hover or tap, and the post ends with the list of
    terms it used. Headings, links, code, math, tables, captions and callouts are left alone.

The script writes blog/index.html, blog/<slug>/index.html, blog/feed.xml and the site's 404.html, and
rewrites the latest posts between the blog:start and blog:end markers in index.html. A post whose folder
holds share.png (made by share.py: its title beside its cover figure) uses it as its link preview. Every page it writes is plain HTML
that shares site.css, script.js and glass.js with the homepage. TeX between \\[ \\], $$ $$, \\( \\) or
$ $ becomes MathML through the vendored KaTeX (math.cjs, needs Node); Jekyll on GitHub Pages ignores
this folder because its name starts with an underscore.

Needs Python 3.9+ and the markdown package (pip install markdown).
"""
from __future__ import annotations

import datetime as dt
import hashlib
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
# A post that was folded into another keeps its address, as a page that forwards to the other one.
MOVED = {"rollout-mismatch": "engine-forgets"}
HOME_LATEST = 3          # the featured card and the next two posts
PHONE = 500              # px: below this a figure with a phone version (NAME-phone-THEME.svg) shows that one
NOTES = "https://tianyi-zhang-02.github.io/cooking-agi/"
TERMS = json.loads((HERE / "terms.json").read_text(encoding="utf-8"))["terms"]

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
        "topics": [t.strip() for t in meta.get("topics", "").split(",") if t.strip()],
        "featured": meta.get("featured", "").lower() == "true",
        "cover": meta.get("cover", ""),
        "kind": path.suffix,
        "assets": path.with_suffix("") if path.with_suffix("").is_dir() else None,
        "source": body,
    }


def render_math(items: list[tuple[str, bool]]) -> list[str]:
    if not items:
        return []
    run = subprocess.run(["node", str(HERE / "math.cjs")], input=json.dumps(items), capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


CALLOUT = re.compile(r"^:::[ \t]*(takeaways|note)[ \t]*(.*?)\n(.*?)^:::[ \t]*$", re.S | re.M)
MARK = re.compile(r"==(?=\S)(.+?)(?<=\S)==")
LABELS = {"takeaways": "Key takeaways", "note": "Note"}


def callout(m: re.Match) -> str:
    kind, label, inner = m.group(1), m.group(2).strip() or LABELS[m.group(1)], m.group(3)
    return f'<aside class="callout {kind}" markdown="1">\n<p class="callout-label">{html.escape(label)}</p>\n\n{inner}\n</aside>\n'


def to_html(source: str) -> tuple[str, list[tuple[str, bool]]]:
    """Markdown to HTML, with each piece of TeX left as a token for body_html to fill in."""
    found: list[tuple[str, bool]] = []

    def stash(m: re.Match) -> str:
        display = m.group("d1") is not None or m.group("d2") is not None
        tex = next(g for g in (m.group("d1"), m.group("d2"), m.group("i1"), m.group("i2")) if g is not None)
        found.append((tex.strip(), display))
        token = f"MATHTOKEN{len(found) - 1}X"
        return f"\n\n{token}\n\n" if display else token

    def shorthand(text: str) -> str:
        text = MATH.sub(stash, text)
        text = CALLOUT.sub(callout, text)
        return MARK.sub(r"<mark>\1</mark>", text)

    parts = FENCE.split(source)
    source = "".join(part if i % 2 else shorthand(part) for i, part in enumerate(parts))
    out = markdown.markdown(
        source,
        extensions=["fenced_code", "tables", "footnotes", "sane_lists", "md_in_html", TocExtension(slugify=slugify_unicode, toc_depth="2-3")],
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
    out = with_phone_figures(out, post["assets"])
    # a wide table scrolls on its own on a phone instead of widening the page
    return re.sub(r"<table\b(.*?)</table>", r'<div class="table-wrap"><table\1</table></div>', out, flags=re.S)


def with_phone_figures(out: str, assets: pathlib.Path | None, prefix: str = "") -> str:
    """Wrap each themed SVG that has a phone version in a <picture> that shows that version below PHONE px.
    The phone file's own width and height go on its <source>, so the page keeps its place while it loads."""
    if not assets:
        return out

    def swap(m: re.Match) -> str:
        name, theme = m.group(2), m.group(3)
        phone = assets / f"{name}-phone-{theme}.svg"
        if not phone.exists():
            return m.group(0)
        w, h = re.search(r'<svg\b[^>]*?\bwidth="(\d+)" height="(\d+)"', phone.read_text(encoding="utf-8")).groups()
        return (f'<picture><source media="(max-width: {PHONE}px)" srcset="{m.group(1)}{name}-phone-{theme}.svg" '
                f'width="{w}" height="{h}">{m.group(0)}</picture>')

    return re.sub(r'<img\b[^>]*?\bsrc="(' + re.escape(prefix) + r')([\w-]+?)-(light|dark)\.svg"[^>]*>', swap, out)


SKIP = {"a", "code", "pre", "math", "h1", "h2", "h3", "h4", "figcaption", "table", "aside", "ol"}
TAG = re.compile(r"<(/?)([a-zA-Z][\w-]*)[^>]*?(/?)>")


def link_terms(body: str) -> tuple[str, list[dict]]:
    """Link the first use of each known term in running text; return the body and the terms used, in order."""
    used: list[dict] = []
    left = {t["id"]: t for t in TERMS}
    out, depth, at = [], 0, 0
    pattern = lambda m: re.compile(r"(?<![\w-])" + re.escape(m) + r"(?![\w-])")

    def wrap(text: str) -> str:
        pieces = []
        while left:
            hits = [(f.start(), -len(m), t, f) for t in left.values() for m in t["match"] if (f := pattern(m).search(text))]
            if not hits:
                break
            _, _, t, f = min(hits, key=lambda h: (h[0], h[1]))
            word = f.group(0)
            if t.get("note"):
                link = f'<a class="term" href="{NOTES}{t["note"]}" data-term="{t["id"]}">{word}</a>'
            else:
                link = f'<span class="term" tabindex="0" data-term="{t["id"]}">{word}</span>'
            pieces.append(text[:f.start()] + link)
            text = text[f.end():]
            used.append(t)
            del left[t["id"]]
        return "".join(pieces) + text

    for tag in TAG.finditer(body):
        text = body[at:tag.start()]
        out.append(text if depth else wrap(text))
        out.append(tag.group(0))
        name = tag.group(2).lower()
        if name in SKIP and not tag.group(3):
            depth += -1 if tag.group(1) else 1
        at = tag.end()
    tail = body[at:]
    out.append(tail if depth else wrap(tail))
    return "".join(out), used


def terms_list(used: list[dict]) -> str:
    """The terms a post used, at its end: what each means and where our note on it is."""
    if not used:
        return ""
    e = html.escape
    rows = []
    for t in used:
        note = f'<a class="term-note" href="{NOTES}{t["note"]}">Our note: {e(t["note_title"])}</a>' if t.get("note") else ""
        rows.append(f'      <div class="term-entry" id="term-{t["id"]}"><dt>{e(t["title"])}</dt><dd><p>{e(t["def"])}</p>{note}</dd></div>')
    return ('\n    <section class="post-terms" aria-labelledby="terms-title">\n      <h2 id="terms-title">Terms in this post</h2>\n'
            '      <dl>\n' + "\n".join(rows) + '\n      </dl>\n    </section>')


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
    """The homepage's version of a shared file; a file only the blog loads is versioned by its content."""
    if name in v:
        return f"/{name}?v={v[name]}"
    return f"/{name}?v={hashlib.sha1((SITE / name).read_bytes()).hexdigest()[:8]}"


ICON = re.search(r'<link rel="icon" href="([^"]+)">', (SITE / "index.html").read_text(encoding="utf-8")).group(1)
CSP = ("default-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'; script-src 'self'; "
       "style-src 'self'; img-src 'self' data:; media-src 'none'; frame-src 'none'; connect-src 'none'; "
       "font-src 'self'; worker-src 'none'; upgrade-insecure-requests")
THEME_TOGGLE = """<button class="theme-toggle" type="button" aria-label="Switch colour theme" title="Switch colour theme">
      <svg class="tt-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.6v2.2M12 19.2v2.2M4.2 12H2M22 12h-2.2M6.5 6.5 4.9 4.9M19.1 19.1l-1.6-1.6M17.5 6.5l1.6-1.6M4.9 19.1l1.6-1.6"/></svg>
      <svg class="tt-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.4A8.4 8.4 0 0 1 9.6 4a8.4 8.4 0 1 0 10.4 10.4Z"/></svg>
    </button>"""


READING = """<button class="read-toggle" type="button" aria-label="Reading settings" title="Reading settings" aria-expanded="false" aria-controls="read-pop" hidden>Aa</button>"""
READ_POP = """
<div class="read-pop glass" id="read-pop" role="group" aria-label="Reading settings" hidden>
  <div class="read-row"><span>Font</span><div class="read-seg" role="group" aria-label="Font"><button type="button" data-font="sans" aria-pressed="false">Sans</button><button type="button" data-font="" aria-pressed="true">Serif</button></div></div>
  <div class="read-row"><span>Size</span><div class="read-seg" role="group" aria-label="Text size"><button type="button" data-size="small" aria-pressed="false" aria-label="Smaller text">A</button><button type="button" data-size="" aria-pressed="true" aria-label="Default size">A</button><button type="button" data-size="large" aria-pressed="false" aria-label="Larger text">A</button></div></div>
</div>"""


def page(*, title: str, description: str, path: str, kind: str, current: str, main: str, v: dict[str, str],
         extra_script: str = "", bar_extra: str = "", reading: bool = False, image: tuple[str, str] | None = None,
         listed: bool = True) -> str:
    """image: (path, alt) of the page's share picture, 1200 x 630; the homepage's otherwise.
    listed=False is for the 404 page: no canonical address, and search engines are asked to skip it."""
    e = html.escape
    url = ORIGIN + path
    img, alt = image or ("/images/og.png", "Tianyi Zhang, beside a ringed planet drawn in characters")
    where = f'<link rel="canonical" href="{url}">' if listed else '<meta name="robots" content="noindex">'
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
<meta property="og:image" content="{ORIGIN}{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
{where}
<link rel="alternate" type="application/rss+xml" title="{AUTHOR} — Blog" href="/blog/feed.xml">
<link rel="icon" href="{ICON}">
<link rel="stylesheet" href="{asset('site.css', v)}">
<script src="{asset('theme-init.js', v)}"></script>
</head>
<body class="portfolio-refined">

<a class="skip-to-profile" href="#content">Skip to content</a>

<header class="portfolio-bar glass" data-refract="28">
  <div class="portfolio-bar-inner">
    <a class="portfolio-wordmark" href="/">{AUTHOR}</a>{bar_extra}
    <nav class="bar-links" aria-label="Site">
      <a href="/">Home</a>
      <a href="/blog/"{f' aria-current="{current}"' if current else ""}>Blog</a>
    </nav>
    {READING if reading else ""}{THEME_TOGGLE}
    <a class="bar-cta" href="mailto:{EMAIL}">Email</a>
  </div>
</header>{READ_POP if reading else ""}

<main class="page blog" id="content">
{main}
</main>

<footer class="onepage-footer"><span>© <span id="yr">{dt.date.today().year}</span> {AUTHOR}</span><span class="footer-links"><a href="/blog/feed.xml">RSS</a><a href="#content">Back to top</a></span></footer>

<script src="{asset('script.js', v)}"></script>
<script defer src="{asset('glass.js', v)}"></script>{f"""
<script defer src="{asset(extra_script, v)}"></script>""" if extra_script else ""}
</body>
</html>
"""


def topic_slug(topic: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


def all_topics(posts: list[dict]) -> list[str]:
    """Every topic in use, the most used first."""
    counts: dict[str, int] = {}
    for p in posts:
        for t in p["topics"]:
            counts[t] = counts.get(t, 0) + 1
    return sorted(counts, key=lambda t: (-counts[t], t.lower()))


def cover_images(p: dict) -> str:
    name = p["cover"]
    if not name or not p["assets"]:
        return ""
    if (p["assets"] / f"{name}-light.svg").exists() and (p["assets"] / f"{name}-dark.svg").exists():
        base = f'/blog/{p["slug"]}/'
        return with_phone_figures(f'<img class="t-light" src="{base}{name}-light.svg" alt="" decoding="async">'
                                  f'<img class="t-dark" src="{base}{name}-dark.svg" alt="" loading="lazy" decoding="async">',
                                  p["assets"], base)
    if (p["assets"] / name).exists():
        return f'<img src="/blog/{p["slug"]}/{name}" alt="" decoding="async">'
    sys.exit(f"{p['slug']}: cover {name} not found in its folder")


def topics_line(p: dict) -> str:
    return f'<span class="post-topics">{" · ".join(html.escape(t) for t in p["topics"])}</span>' if p["topics"] else ""


def feature_card(p: dict, heading: str, extra: str = "") -> str:
    """The featured post: a card with its title, subtitle and, if it has one, a figure."""
    e = html.escape
    lang = f' lang="{p["lang"]}"' if p["lang"] != "en" else ""
    cover = cover_images(p)
    figure = f'\n    <span class="feature-cover">{cover}</span>' if cover else ""
    return f"""<a class="card post-feature{' has-cover' if cover else ''}{extra}" href="/blog/{p['slug']}/" data-post="{p['slug']}">
    <span class="feature-text">
      <span class="feature-meta"><time datetime="{p['date'].isoformat()}">{short_date(p['date'])}</time><span>{p['minutes']} min read</span></span>
      <{heading} class="post-name"{lang}>{e(p['title'])}</{heading}>
      <span class="post-excerpt"{lang}>{e(p['excerpt'])}</span>
      {topics_line(p)}
    </span>{figure}
  </a>"""


def rows(posts: list[dict], heading: str, featured: str = "") -> str:
    e = html.escape
    out = []
    for p in posts:
        lang = f' lang="{p["lang"]}"' if p["lang"] != "en" else ""
        topics = " ".join(topic_slug(t) for t in p["topics"])
        cls = "post-row is-featured" if p["slug"] == featured else "post-row"
        out.append(f"""  <li class="{cls}" data-topics="{topics}">
    <a href="/blog/{p['slug']}/" data-post="{p['slug']}">
      <time class="post-date" datetime="{p['date'].isoformat()}">{short_date(p['date'])}</time>
      <div class="post-text">
        <{heading} class="post-name"{lang}>{e(p['title'])}</{heading}>
        <span class="post-excerpt"{lang}>{e(p['excerpt'])}</span>
        <span class="post-read">{p['minutes']} min read{(" · " + " · ".join(e(t) for t in p["topics"])) if p["topics"] else ""}</span>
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
    tags = ""
    if p["topics"]:
        pills = "".join(f'<a class="topic-pill glass" href="/blog/?topic={topic_slug(t)}">{e(t)}</a>' for t in p["topics"])
        tags = f'<nav class="post-tags" aria-label="Topics">{pills}</nav>'

    # the head: a glass way back to the list, the title and its subtitle, then one line of small facts
    main = f"""  <article class="post" data-post="{p['slug']}">
    <header class="post-head">
      <a class="post-back glass" href="/blog/"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg>Blog</a>
      <h1 class="post-title"{lang}>{e(p['title'])}</h1>{dek}
      <div class="post-meta"><time datetime="{p['date'].isoformat()}">{long_date(p['date'])}</time><span>{p['minutes']} min read</span>{tags}</div>
    </header>
    <div class="post-body"{lang}>
{p['html']}
    </div>{terms_list(p["terms"])}
    <footer class="post-foot">{pager_html}
      <a class="more" href="/blog/">All posts</a>
    </footer>
  </article>"""
    # once the title has scrolled under the bar, the bar shows it small, with the section being read
    docked = f'\n    <span class="bar-title" aria-hidden="true"><strong{lang}>{e(p["title"])}</strong><span class="bar-section"{lang}></span></span>'
    # the share picture made by share.py: the title beside the cover figure
    share = (f"/blog/{p['slug']}/share.png", f"{p['title']}: the post's title beside its key figure") \
        if p["assets"] and (p["assets"] / "share.png").exists() else None
    return page(title=f"{p['title']} — {AUTHOR}", description=p["excerpt"], path=f"/blog/{p['slug']}/", kind="article",
                current="true", main=main, v=v, bar_extra=docked, reading=True, extra_script="read.js", image=share)


def not_found_page(v: dict[str, str]) -> str:
    """GitHub Pages serves /404.html for any address with no page; it links home and to the blog."""
    main = """  <section class="grid not-found">
    <div class="span-12">
      <p class="not-found-code">404</p>
      <h1 class="blog-title">Page not found</h1>
      <p class="not-found-text">The address may be mistyped, or the page has moved.</p>
      <div class="not-found-actions"><a class="btn btn-fill" href="/">Home</a><a class="btn btn-line glass" href="/blog/">Blog</a></div>
    </div>
  </section>"""
    return page(title=f"Page not found — {AUTHOR}", description="There is no page at this address.", path="/404.html",
                kind="website", current="", main=main, v=v, listed=False)


def index_page(posts: list[dict], lead: dict, v: dict[str, str]) -> str:
    e = html.escape
    topics = all_topics(posts)
    switch = ""
    if len(topics) > 1:
        buttons = '<button type="button" data-topic="" aria-pressed="true">All</button>' + "".join(
            f'<button type="button" data-topic="{topic_slug(t)}" aria-pressed="false">{e(t)}</button>' for t in topics)
        switch = f'\n    <div class="topic-switch glass span-12" role="group" aria-label="Show posts on" data-refract="16" hidden>{buttons}</div>'
    main = f"""  <header class="grid blog-head">
    <h1 class="blog-title span-12">Blog</h1>{switch}
  </header>
  <section class="grid blog-list" aria-labelledby="all-posts">
    <h2 class="visually-hidden" id="all-posts">All posts</h2>
    {feature_card(lead, "h3", " span-12")}
    <ol class="post-list span-12">
{rows(posts, "h3", lead["slug"])}
    </ol>
    <p class="post-none span-12" hidden>No posts on this topic yet.</p>
  </section>"""
    return page(title=f"Blog — {AUTHOR}", description=f"Writing by {AUTHOR}.", path="/blog/", kind="website",
                current="page", main=main, v=v, extra_script="blog.js")


def moved_page(new: dict) -> str:
    e = html.escape
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(new['title'])} — {AUTHOR}</title>
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url=/blog/{new['slug']}/">
<link rel="canonical" href="{ORIGIN}/blog/{new['slug']}/">
</head>
<body>
<p>This post is now part of <a href="/blog/{new['slug']}/">{e(new['title'])}</a>.</p>
</body>
</html>
"""


def feed(posts: list[dict]) -> str:
    e = html.escape
    items = "".join(f"""
  <item>
    <title>{e(p['title'])}</title>
    <link>{ORIGIN}/blog/{p['slug']}/</link>
    <guid>{ORIGIN}/blog/{p['slug']}/</guid>
    <pubDate>{dt.datetime.combine(p['date'], dt.time(12)).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>
    <description>{e(p['excerpt'])}</description>{"".join(f"""
    <category>{e(t)}</category>""" for t in p["topics"])}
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
        p["html"], p["terms"] = link_terms(body_html(p))
        p["excerpt"] = p["summary"] or excerpt(p["html"])
        p["minutes"] = minutes(p["html"])
    lead = next((p for p in posts if p["featured"]), posts[0])
    v = versions()

    OUT.mkdir(exist_ok=True)
    keep = {p["slug"] for p in posts} | set(MOVED)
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
    by_slug = {p["slug"]: p for p in posts}
    for old, new in MOVED.items():
        if old in by_slug or new not in by_slug:
            sys.exit(f"moved post {old} -> {new}: {old} must be gone and {new} must exist")
        (OUT / old).mkdir(exist_ok=True)
        (OUT / old / "index.html").write_text(moved_page(by_slug[new]), encoding="utf-8")
    (OUT / "index.html").write_text(index_page(posts, lead, v), encoding="utf-8")
    (SITE / "404.html").write_text(not_found_page(v), encoding="utf-8")
    (OUT / "feed.xml").write_text(feed(posts), encoding="utf-8")

    home_path = SITE / "index.html"
    home = home_path.read_text(encoding="utf-8")
    block = re.compile(r"(<!-- blog:start[^>]*-->\n).*?(\s*<!-- blog:end -->)", re.S)
    if not block.search(home):
        sys.exit("index.html: blog:start / blog:end markers not found")
    rest = [p for p in posts if p is not lead][:HOME_LATEST - 1]
    latest = f"""    {feature_card(lead, "h3", " span-12")}
    <ol class="post-list span-12">
{rows(rest, "h3")}
    </ol>"""
    home = block.sub(lambda m: m.group(1) + latest + m.group(2), home)
    home_path.write_text(home, encoding="utf-8")
    print(f"built {len(posts)} post(s): " + ", ".join(p["slug"] for p in posts))


if __name__ == "__main__":
    main()
