#!/usr/bin/env python3
"""Figures of six Cooking AGI notes, one idea each, drawn as SVG.

    python3 _figures/make.py

Each figure is drawn for the site's one theme: the system font, white ground, grey for structure, blue
and orange for the two things being compared. Every number comes from the note the figure illustrates.

Writes images/notes/<name>-light.svg and a phone version, <name>-phone-light.svg, drawn at the size a
phone shows it. The homepage does not show these figures at present. Needs numpy.
"""
from __future__ import annotations

import math
import pathlib
from collections import deque

import numpy as np

SITE = pathlib.Path(__file__).resolve().parent.parent
NOTES = SITE / "images" / "notes"

THEMES = {
    "light": dict(ink="#1d1d1f", muted="#6e6e73", grid="#e5e5ea", axis="#c7c7cc", card="#f5f5f7",
                  wall="#e8e8ed", blue="#0071e3", blue_soft="#eef5fd", orange="#e8590c", orange_soft="#fdf1ea", on_fill="#ffffff"),
}
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"


# ------------------------------------------------------------------------------------ drawing

def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w: int, h: int, body: list[str], title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'font-family="{FONT}"><title>{esc(title)}</title>\n' + "\n".join(body) + "\n</svg>\n")


def text(x, y, s, c, size=13, anchor="start", weight=400, italic=False):
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{style}>{esc(s)}</text>')


def rect(x, y, w, h, fill, r=6, stroke=None, sw=1.5, dash=None):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{s}{d}/>'


def line(x1, y1, x2, y2, c, w=1.0, dash=None, cap="round"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" '
            f'stroke-linecap="{cap}"{d}/>')


def poly(pts, c, w=2.0, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f'<polyline points="{p}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" '
            f'stroke-linecap="round"{d}/>')


def circle(x, y, r, fill, stroke=None, sw=2):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}"{s}/>'


def arrow(x1, y1, x2, y2, c, w=1.5):
    a = math.atan2(y2 - y1, x2 - x1)
    tip = [(x2 - 8 * math.cos(a - .45), y2 - 8 * math.sin(a - .45)), (x2, y2), (x2 - 8 * math.cos(a + .45), y2 - 8 * math.sin(a + .45))]
    return line(x1, y1, x2 - 2 * math.cos(a), y2 - 2 * math.sin(a), c, w) + poly(tip, c, w)


def write(folder: pathlib.Path, name: str, draw) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        (folder / f"{name}-{theme}.svg").write_text(draw(t), encoding="utf-8")


# ------------------------------------------------------------- the Cooking AGI card: six notes

W, H = 640, 400


def attention(t):
    """One row of causal attention: the query "sat" spreads its weight over the tokens up to itself."""
    words = ["The", "cat", "sat", "on", "the", "mat"]
    weights = [.10, .80, .10, None, None, None]
    cw, gap, x0 = 82, 12, 40
    b = [text(x0, 34, "the query “sat” weighs every token up to itself", t["muted"], 14)]
    base, top = 300, 120
    b.append(line(x0, base, x0 + 6 * cw + 5 * gap, base, t["axis"], 1))
    for i, (word, w) in enumerate(zip(words, weights)):
        x = x0 + i * (cw + gap)
        query = word == "sat"
        b.append(rect(x, 54, cw, 38, t["blue"] if query else t["card"], 10))
        b.append(text(x + cw / 2, 78, word, t["on_fill"] if query else t["ink"], 16, "middle", 600 if query else 400))
        if w is None:
            b.append(rect(x + 14, base - 28, cw - 28, 28, "none", 5, t["axis"], 1.2, "3 3"))
            continue
        hgt = w * (base - top)
        b.append(rect(x + 14, base - hgt, cw - 28, hgt, t["blue"], 5))
        b.append(text(x + cw / 2, base - hgt - 10, f"{w:.2f}".lstrip("0"), t["ink"], 15, "middle", 600))
    mx = x0 + 3 * (cw + gap)
    b.append(text(mx + (3 * cw + 2 * gap) / 2, base + 24, "later tokens are masked", t["muted"], 13, "middle"))
    b.append(text(x0 + (3 * cw + 2 * gap) / 2, base + 24, "weights sum to 1", t["muted"], 13, "middle"))
    b.append(text(x0, 370, "output for “sat” = .10 · v(The) + .80 · v(cat) + .10 · v(sat)", t["ink"], 15))
    return svg(W, H, b, "Attention for the token “sat”: weight .10 on The, .80 on cat, .10 on sat; later tokens are masked.")


def roofline(t):
    """An H100's roofline (989.4 dense BF16 TFLOPS, 3.352 TB/s) and decode at batch 1 to 512."""
    peak, bw = 989.4, 3.352
    ridge = peak / bw
    X0, X1, Y0, Y1 = 78, 610, 330, 40
    lx0, lx1, ly0, ly1 = -1, 4, -1, math.log10(4000)
    X = lambda i: X0 + (math.log10(i) - lx0) / (lx1 - lx0) * (X1 - X0)
    Y = lambda f: Y0 - (math.log10(f) - ly0) / (ly1 - ly0) * (Y0 - Y1)
    b = [rect(X0, Y1, X(ridge) - X0, Y0 - Y1, t["blue_soft"], 0), rect(X(ridge), Y1, X1 - X(ridge), Y0 - Y1, t["orange_soft"], 0)]
    for v in (1, 10, 100, 1000):
        b.append(line(X0, Y(v), X1, Y(v), t["grid"]))
        b.append(text(X0 - 8, Y(v) + 4, f"{v:,}", t["muted"], 12, "end"))
    for v, lab in ((0.1, "0.1"), (1, "1"), (10, "10"), (100, "100"), (1000, "1,000"), (10000, "10,000")):
        b.append(text(X(v), Y0 + 18, lab, t["muted"], 12, "middle"))
    b.append(line(X0, Y0, X1, Y0, t["axis"]))
    xs = np.logspace(lx0, lx1, 200)
    b.append(poly([(X(i), Y(min(bw * i, peak))) for i in xs if bw * i > 10 ** ly0], t["ink"], 2.5))
    b.append(line(X(ridge), Y(peak), X(ridge), Y0, t["ink"], 1, "4 4"))
    b.append(text(X(ridge) + 6, Y0 - 10, f"ridge ≈ {ridge:.0f} FLOP/byte", t["ink"], 12))
    for batch in (1, 8, 64, 512):
        f = min(bw * batch, peak)
        b.append(circle(X(batch), Y(f), 6, t["blue"] if batch < ridge else t["orange"], t["on_fill"], 2))
        lab = f"batch {batch}" if batch == 1 else f"{batch}"
        if batch < ridge:
            b.append(text(X(batch) - 10, Y(f) - 10, lab, t["ink"], 13, "end", 600))
        else:
            b.append(text(X(batch) + 4, Y(f) + 24, lab, t["ink"], 13, "middle", 600))
    b.append(text(X0 + 12, Y1 + 22, "memory-bound", t["blue"], 14, weight=600))
    b.append(text(X0 + 12, Y1 + 40, "waiting on 3.35 TB/s of memory", t["muted"], 12))
    b.append(text(X1 - 12, Y(30), "compute-bound", t["orange"], 14, "end", 600))
    b.append(text(X1 - 12, Y(30) + 18, "at 989 TFLOPS", t["muted"], 12, "end"))
    b.append(text(X1 - 12, Y(30) + 34, "of BF16 math", t["muted"], 12, "end"))
    b.append(text((X0 + X1) / 2, Y0 + 40, "FLOP per byte read (log); decode reads every weight once per step", t["muted"], 12, "middle"))
    b.append(text(14, Y1 - 14, "TFLOPS (log)", t["muted"], 12))
    return svg(W, H, b, "Roofline of an H100: decode at batch 1, 8 and 64 is memory-bound; at 512 it reaches the compute roof.")


def rrf(t):
    """Reciprocal rank fusion of two ranked lists with k = 10."""
    k = 10
    kw, dn = ["A", "B", "C"], ["B", "C", "D"]
    score = {d: sum(1 / (k + lst.index(d) + 1) for lst in (kw, dn) if d in lst) for d in "ABCD"}
    b = [text(40, 60, "keyword", t["blue"], 14, weight=600), text(160, 60, "dense", t["orange"], 14, weight=600)]
    for i, (a, c) in enumerate(zip(kw, dn)):
        y = 78 + i * 50
        for x, d, col in ((40, a, t["blue"]), (160, c, t["orange"])):
            b.append(rect(x, y, 104, 38, "none", 9, col, 1.8))
            b.append(text(x + 13, y + 25, f"#{i + 1}", t["muted"], 13))
            b.append(text(x + 46, y + 25, d, t["ink"], 16, "middle", 600))
            b.append(text(x + 92, y + 25, f"1/{k + i + 1}", t["muted"], 12, "end"))
    b.append(arrow(280, 147, 318, 147, t["muted"]))
    b.append(text(338, 60, "fused", t["ink"], 14, weight=600))
    scale = 210 / max(score.values())
    for i, d in enumerate(sorted(score, key=score.get, reverse=True)):
        y = 74 + i * 46
        b.append(text(338, y + 22, d, t["ink"], 16, weight=600))
        x = 362
        for lst, col in ((kw, t["blue"]), (dn, t["orange"])):
            if d in lst:
                w = scale / (k + lst.index(d) + 1)
                b.append(rect(x, y + 6, w - 2, 24, col, 5))
                x += w
        b.append(text(x + 8, y + 23, f"{score[d]:.3f}", t["ink"], 14))
    b.append(text(40, 300, "each list adds 1 / (k + rank) for every document it holds; here k = 10", t["muted"], 13))
    b.append(text(40, 322, "B and C are in both lists, so they rise above A, the keyword list's first", t["muted"], 13))
    return svg(W, H, b, "Reciprocal rank fusion with k = 10: B scores 0.174, C 0.160, A 0.091, D 0.077.")


def tiling(t):
    """C = AB for 4 x 4 matrices: one 2 x 2 tile of C needs two rows of A and two columns of B."""
    cell, g = 30, 4
    b = []

    def grid(x0, y0, name, lit):
        b.append(text(x0 + 2 * (cell + g) - g / 2, y0 - 14, name, t["ink"], 15, "middle", 600))
        for r in range(4):
            for c in range(4):
                on = lit(r, c)
                b.append(rect(x0 + c * (cell + g), y0 + r * (cell + g), cell, cell, t["blue"] if on else t["card"], 6))

    grid(40, 60, "A", lambda r, c: r < 2)
    b.append(text(196, 130, "×", t["muted"], 22, "middle"))
    grid(222, 60, "B", lambda r, c: c < 2)
    b.append(text(378, 130, "=", t["muted"], 22, "middle"))
    grid(404, 60, "C = AB", lambda r, c: r < 2 and c < 2)
    b.append(text(40, 222, "one 2×2 tile of C loads 2 rows of A and 2 columns of B once, and uses each value twice", t["muted"], 13))
    for i, (lab, reads, col) in enumerate((("one output at a time", 128, t["orange"]), ("2×2 tiles", 64, t["blue"]))):
        y = 262 + i * 56
        b.append(text(40, y, lab, t["ink"], 14, weight=600))
        b.append(rect(40, y + 10, reads / 128 * 440, 22, col, 6))
        b.append(text(40 + reads / 128 * 440 + 10, y + 27, f"{reads} reads", t["ink"], 14))
    return svg(W, H, b, "Tiling a 4×4 matrix product: 128 reads one output at a time, 64 reads with 2×2 tiles.")


MAZE = ["###################",
        "#........#........#",
        "#.##.###.#.###.##.#",
        "#.................#",
        "#.##.#.#####.#.##.#",
        "#....#...#...#....#",
        "##.#####.#.#####.##",
        "#........#........#",
        "#.##.###...###.##.#",
        "#.................#",
        "###################"]


def maze(t):
    """Two drivers from the note's maze: written rules head for the dot as the crow flies; a value function goes around."""
    cols, rows, c = len(MAZE[0]), len(MAZE), 26
    x0, y0 = (W - cols * c) / 2, 26
    open_ = lambda x, y: 0 <= x < cols and 0 <= y < rows and MAZE[y][x] == "."
    start, goal = (1, 1), (8, 8)
    # value function, at its simplest: the shortest way round the walls
    prev, q = {start: None}, deque([start])
    while q:
        p = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dy)
            if open_(*n) and n not in prev:
                prev[n] = p
                q.append(n)
    path, p = [], goal
    while p:
        path.append(p)
        p = prev[p]
    path.reverse()
    # written rules: step along the longer axis toward the dot, else the shorter; stop where both are walls
    rules, p = [start], start
    while p != goal:
        dx, dy = goal[0] - p[0], goal[1] - p[1]
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        wish = [(sx, 0), (0, sy)] if abs(dx) > abs(dy) else [(0, sy), (sx, 0)]
        step = next(((a, b_) for a, b_ in wish if (a or b_) and open_(p[0] + a, p[1] + b_)), None)
        if not step or (p[0] + step[0], p[1] + step[1]) in rules:
            break
        p = (p[0] + step[0], p[1] + step[1])
        rules.append(p)
    P = lambda q_: (x0 + q_[0] * c + c / 2, y0 + q_[1] * c + c / 2)
    b = []
    for y in range(rows):
        for x in range(cols):
            if not open_(x, y):
                b.append(rect(x0 + x * c + 1.5, y0 + y * c + 1.5, c - 3, c - 3, t["wall"], 5))
    b.append(poly([P(q_) for q_ in path], t["blue"], 3.5))
    b.append(poly([P(q_) for q_ in rules], t["muted"], 3, "2 6"))
    end = P(rules[-1])
    b.append(line(end[0] - 6, end[1] - 6, end[0] + 6, end[1] + 6, t["orange"], 2.5))
    b.append(line(end[0] - 6, end[1] + 6, end[0] + 6, end[1] - 6, t["orange"], 2.5))
    b.append(circle(*P(start), 8, t["ink"]))
    b.append(circle(*P(goal), 8, t["orange"]))
    ly = y0 + rows * c + 26
    b.append(line(x0, ly - 4, x0 + 26, ly - 4, t["blue"], 3.5))
    b.append(text(x0 + 36, ly, "value function: follows the values round the walls", t["ink"], 13))
    b.append(line(x0, ly + 20, x0 + 26, ly + 20, t["muted"], 3, "2 6"))
    b.append(text(x0 + 36, ly + 24, "written rules: head for the dot as the crow flies, stuck where both ways are walls", t["ink"], 13))
    return svg(W, H, b, "One maze, two agents: rules heading straight for the dot stop at a wall; a value function finds the way round.")


def moe(t):
    """A token's router scores 8 experts and runs the top 2."""
    b = []
    ey = [48 + i * 38 for i in range(8)]
    top = {4, 6}
    b.append(rect(28, 172, 88, 40, t["card"], 10))
    b.append(text(72, 197, "token", t["ink"], 15, "middle", 600))
    b.append(arrow(118, 192, 156, 192, t["muted"]))
    b.append(rect(160, 164, 110, 56, t["ink"], 12))
    b.append(text(215, 189, "router", t["card"], 15, "middle", 600))
    b.append(text(215, 207, "scores all 8", t["card"], 12, "middle"))
    for i, y in enumerate(ey):
        on = i in top
        b.append(line(270, 192, 346, y + 14, t["orange"] if on else t["grid"], 2 if on else 1.2))
        b.append(rect(348, y, 92, 28, t["orange"] if on else t["card"], 8))
        b.append(text(394, y + 19, f"expert {i + 1}", t["on_fill"] if on else t["muted"], 13, "middle", 600 if on else 400))
        if on:
            b.append(line(440, y + 14, 500, 192, t["orange"], 2))
    b.append(circle(518, 192, 20, "none", t["ink"], 1.8))
    b.append(text(518, 198, "Σ", t["ink"], 17, "middle", 600))
    b.append(arrow(540, 192, 600, 192, t["muted"]))
    b.append(text(518, 160, "weighted sum", t["muted"], 12, "middle"))
    b.append(text(40, 372, "only the top 2 of 8 experts run for this token; the router's weights mix their outputs", t["muted"], 13))
    return svg(W, H, b, "Mixture of experts: the router scores 8 experts, keeps experts 5 and 7, and mixes their outputs.")


# ------------------------------------------------------------------------- phone versions
#
# Each figure also has a version drawn at about the size a phone shows it, 300 x 300, so no label is
# much under 12px on screen. The content is the same as the wide figure's; labels move from beside
# the marks to a key or a line of their own where the width runs out.

GW = 300


def rich(x, y, parts, size=13, anchor="start"):
    """One line of text in several colours: parts are (text, colour, weight)."""
    spans = "".join(f'<tspan fill="{c}" font-weight="{w}">{esc(s)}</tspan>' for s, c, w in parts)
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}">{spans}</text>'


def card(b: list[str], h: float, title: str) -> str:
    """A notes-card figure: the drawing, h tall, centred in a 300 x 300 square so all six share a size."""
    return svg(GW, GW, [f'<g transform="translate(0 {(GW - h) / 2:.1f})">'] + b + ["</g>"], title)


def attention_phone(t):
    words = ["The", "cat", "sat", "on", "the", "mat"]
    weights = [.10, .80, .10, None, None, None]
    cw, gap, x0 = 43, 6, 6
    b = [text(x0, 14, "“sat” weighs every token up to itself", t["muted"], 13)]
    base, top = 196, 92
    b.append(line(x0, base, x0 + 6 * cw + 5 * gap, base, t["axis"], 1))
    for i, (word, w) in enumerate(zip(words, weights)):
        x = x0 + i * (cw + gap)
        query = word == "sat"
        b.append(rect(x, 26, cw, 32, t["blue"] if query else t["card"], 8))
        b.append(text(x + cw / 2, 47, word, t["on_fill"] if query else t["ink"], 15, "middle", 600 if query else 400))
        if w is None:
            b.append(rect(x + 8, base - 24, cw - 16, 24, "none", 4, t["axis"], 1.2, "3 3"))
            continue
        hgt = w * (base - top)
        b.append(rect(x + 8, base - hgt, cw - 16, hgt, t["blue"], 4))
        b.append(text(x + cw / 2, base - hgt - 8, f"{w:.2f}".lstrip("0"), t["ink"], 14, "middle", 600))
    third = 3 * cw + 2 * gap
    b.append(text(x0 + third / 2, base + 20, "weights sum to 1", t["muted"], 12, "middle"))
    b.append(text(x0 + third + gap + third / 2, base + 20, "later tokens are masked", t["muted"], 12, "middle"))
    b.append(text(x0, base + 50, "output for “sat” =", t["ink"], 14))
    b.append(text(x0, base + 70, ".10 · v(The) + .80 · v(cat) + .10 · v(sat)", t["ink"], 13))
    return card(b, base + 76, "Attention for the token “sat”: weight .10 on The, .80 on cat, .10 on sat; later tokens are masked.")


def roofline_phone(t):
    peak, bw = 989.4, 3.352
    ridge = peak / bw
    X0, X1, Y0, Y1 = 40, 292, 196, 28
    lx0, lx1, ly0, ly1 = -1, 4, -1, math.log10(4000)
    X = lambda i: X0 + (math.log10(i) - lx0) / (lx1 - lx0) * (X1 - X0)
    Y = lambda f: Y0 - (math.log10(f) - ly0) / (ly1 - ly0) * (Y0 - Y1)
    b = [rect(X0, Y1, X(ridge) - X0, Y0 - Y1, t["blue_soft"], 0), rect(X(ridge), Y1, X1 - X(ridge), Y0 - Y1, t["orange_soft"], 0),
         text(4, 14, "TFLOPS (log)", t["muted"], 12)]
    for v in (1, 10, 100, 1000):
        b.append(line(X0, Y(v), X1, Y(v), t["grid"]))
        b.append(text(X0 - 6, Y(v) + 4, f"{v:,}", t["muted"], 12, "end"))
    for v, lab in ((0.1, "0.1"), (1, "1"), (10, "10"), (100, "100"), (1000, "1k"), (10000, "10k")):
        b.append(text(X(v), Y0 + 16, lab, t["muted"], 12, "end" if v == 10000 else "middle"))
    b.append(line(X0, Y0, X1, Y0, t["axis"]))
    xs = np.logspace(lx0, lx1, 200)
    b.append(poly([(X(i), Y(min(bw * i, peak))) for i in xs if bw * i > 10 ** ly0], t["ink"], 2.5))
    b.append(line(X(ridge), Y(peak), X(ridge), Y0, t["ink"], 1, "4 4"))
    b.append(text(X(ridge) - 6, Y0 - 8, f"ridge ≈ {ridge:.0f} FLOP/byte", t["ink"], 12, "end"))
    for batch in (1, 8, 64, 512):
        f = min(bw * batch, peak)
        b.append(circle(X(batch), Y(f), 5.5, t["blue"] if batch < ridge else t["orange"], t["on_fill"], 2))
        lab = f"batch {batch}" if batch == 1 else f"{batch}"
        if batch == 1:
            b.append(text(X(batch) + 8, Y(f) + 18, lab, t["ink"], 13, "start", 600))
        elif batch < ridge:
            b.append(text(X(batch) - 9, Y(f) - 9, lab, t["ink"], 13, "end", 600))
        else:
            b.append(text(X(batch) + 2, Y(f) + 22, lab, t["ink"], 13, "middle", 600))
    b.append(text((X0 + X1) / 2, Y0 + 34, "FLOP per byte read (log)", t["muted"], 12, "middle"))
    b.append(rich(4, Y0 + 60, [("memory-bound", t["blue"], 600), (" · waiting on 3.35 TB/s", t["muted"], 400)]))
    b.append(rich(4, Y0 + 80, [("compute-bound", t["orange"], 600), (" · at 989 TFLOPS of BF16", t["muted"], 400)]))
    return card(b, Y0 + 86, "Roofline of an H100: decode at batch 1, 8 and 64 is memory-bound; at 512 it reaches the compute roof.")


def rrf_phone(t):
    k = 10
    kw, dn = ["A", "B", "C"], ["B", "C", "D"]
    score = {d: sum(1 / (k + lst.index(d) + 1) for lst in (kw, dn) if d in lst) for d in "ABCD"}
    b = [text(6, 14, "keyword", t["blue"], 14, weight=600), text(156, 14, "dense", t["orange"], 14, weight=600)]
    for i, (a, c) in enumerate(zip(kw, dn)):
        y = 24 + i * 36
        for x, d, col in ((6, a, t["blue"]), (156, c, t["orange"])):
            b.append(rect(x, y, 138, 30, "none", 8, col, 1.6))
            b.append(text(x + 12, y + 20, f"#{i + 1}", t["muted"], 13))
            b.append(text(x + 62, y + 21, d, t["ink"], 16, "middle", 600))
            b.append(text(x + 126, y + 20, f"1/{k + i + 1}", t["muted"], 13, "end"))
    b.append(arrow(150, 134, 150, 154, t["muted"]))
    b.append(rich(6, 176, [("fused", t["ink"], 600), (" · each list adds 1/(k + rank), k = 10", t["muted"], 400)]))
    scale = 196 / max(score.values())
    for i, d in enumerate(sorted(score, key=score.get, reverse=True)):
        y = 186 + i * 28
        b.append(text(6, y + 16, d, t["ink"], 16, weight=600))
        x = 28
        for lst, col in ((kw, t["blue"]), (dn, t["orange"])):
            if d in lst:
                w = scale / (k + lst.index(d) + 1)
                b.append(rect(x, y + 2, w - 2, 20, col, 4))
                x += w
        b.append(text(x + 6, y + 17, f"{score[d]:.3f}", t["ink"], 13))
    return card(b, 296, "Reciprocal rank fusion with k = 10: B scores 0.174, C 0.160, A 0.091, D 0.077.")


def tiling_phone(t):
    cell, g = 17, 3
    side = 4 * cell + 3 * g
    b = []

    def grid(x0, name, lit):
        b.append(text(x0 + side / 2, 14, name, t["ink"], 14, "middle", 600))
        for r in range(4):
            for c in range(4):
                b.append(rect(x0 + c * (cell + g), 24 + r * (cell + g), cell, cell, t["blue"] if lit(r, c) else t["card"], 4))

    grid(4, "A", lambda r, c: r < 2)
    b.append(text(4 + side + 12, 24 + side / 2 + 7, "×", t["muted"], 20, "middle"))
    grid(105, "B", lambda r, c: c < 2)
    b.append(text(105 + side + 12, 24 + side / 2 + 7, "=", t["muted"], 20, "middle"))
    grid(206, "C = AB", lambda r, c: r < 2 and c < 2)
    for i, s in enumerate(("one 2×2 tile of C loads 2 rows of A and 2", "columns of B once, and uses each value twice")):
        b.append(text(4, 128 + i * 18, s, t["muted"], 13))
    for i, (lab, reads, col) in enumerate((("one output at a time", 128, t["orange"]), ("2×2 tiles", 64, t["blue"]))):
        y = 186 + i * 52
        b.append(text(4, y, lab, t["ink"], 14, weight=600))
        b.append(rect(4, y + 8, reads / 128 * 200, 20, col, 5))
        b.append(text(4 + reads / 128 * 200 + 8, y + 23, f"{reads} reads", t["ink"], 13))
    return card(b, 262, "Tiling a 4×4 matrix product: 128 reads one output at a time, 64 reads with 2×2 tiles.")


def maze_phone(t):
    cols, rows, c = len(MAZE[0]), len(MAZE), 15
    x0, y0 = (GW - cols * c) / 2, 4
    open_ = lambda x, y: 0 <= x < cols and 0 <= y < rows and MAZE[y][x] == "."
    start, goal = (1, 1), (8, 8)
    prev, q = {start: None}, deque([start])
    while q:
        p = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (p[0] + dx, p[1] + dy)
            if open_(*n) and n not in prev:
                prev[n] = p
                q.append(n)
    path, p = [], goal
    while p:
        path.append(p)
        p = prev[p]
    path.reverse()
    rules, p = [start], start
    while p != goal:
        dx, dy = goal[0] - p[0], goal[1] - p[1]
        sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        wish = [(sx, 0), (0, sy)] if abs(dx) > abs(dy) else [(0, sy), (sx, 0)]
        step = next(((a, b_) for a, b_ in wish if (a or b_) and open_(p[0] + a, p[1] + b_)), None)
        if not step or (p[0] + step[0], p[1] + step[1]) in rules:
            break
        p = (p[0] + step[0], p[1] + step[1])
        rules.append(p)
    P = lambda q_: (x0 + q_[0] * c + c / 2, y0 + q_[1] * c + c / 2)
    b = []
    for y in range(rows):
        for x in range(cols):
            if not open_(x, y):
                b.append(rect(x0 + x * c + 1, y0 + y * c + 1, c - 2, c - 2, t["wall"], 3))
    b.append(poly([P(q_) for q_ in path], t["blue"], 3))
    b.append(poly([P(q_) for q_ in rules], t["muted"], 2.5, "2 5"))
    end = P(rules[-1])
    b.append(line(end[0] - 5, end[1] - 5, end[0] + 5, end[1] + 5, t["orange"], 2.5))
    b.append(line(end[0] - 5, end[1] + 5, end[0] + 5, end[1] - 5, t["orange"], 2.5))
    b.append(circle(*P(start), 6, t["ink"]))
    b.append(circle(*P(goal), 6, t["orange"]))
    ly = y0 + rows * c + 24
    b.append(line(x0, ly - 5, x0 + 22, ly - 5, t["blue"], 3))
    b.append(text(x0 + 32, ly, "value function", t["ink"], 14, weight=600))
    b.append(text(x0 + 32, ly + 18, "follows the values round the walls", t["muted"], 13))
    b.append(line(x0, ly + 41, x0 + 22, ly + 41, t["muted"], 2.5, "2 5"))
    b.append(text(x0 + 32, ly + 46, "written rules", t["ink"], 14, weight=600))
    b.append(text(x0 + 32, ly + 64, "head for the dot as the crow flies,", t["muted"], 13))
    b.append(text(x0 + 32, ly + 81, "stuck where both ways are walls", t["muted"], 13))
    return card(b, ly + 87, "One maze, two agents: rules heading straight for the dot stop at a wall; a value function finds the way round.")


def moe_phone(t):
    on_ink = t["card"]
    b = [rect(110, 0, 80, 32, t["card"], 9), text(150, 21, "token", t["ink"], 15, "middle", 600),
         arrow(150, 34, 150, 56, t["muted"]),
         rect(90, 58, 120, 46, t["ink"], 11), text(150, 79, "router", on_ink, 15, "middle", 600),
         text(150, 96, "scores all 8", on_ink, 12, "middle")]
    top = {4, 6}
    for i in range(8):
        x, on = 8 + i * 36, i in top
        b.append(line(150, 104, x + 16, 140, t["orange"] if on else t["grid"], 2 if on else 1.2))
    for i in range(8):
        x, on = 8 + i * 36, i in top
        b.append(rect(x, 140, 32, 30, t["orange"] if on else t["card"], 7))
        b.append(text(x + 16, 160, str(i + 1), t["on_fill"] if on else t["muted"], 14, "middle", 600 if on else 400))
        if on:
            b.append(line(x + 16, 170, 150, 192, t["orange"], 2))
    b.append(circle(150, 208, 16, "none", t["ink"], 1.8))
    b.append(text(150, 214, "Σ", t["ink"], 16, "middle", 600))
    b.append(text(174, 213, "weighted sum", t["muted"], 12))
    b.append(arrow(150, 224, 150, 244, t["muted"]))
    b.append(text(6, 266, "only the top 2 of 8 experts run for this token;", t["muted"], 12))
    b.append(text(6, 283, "the router's weights mix their outputs", t["muted"], 12))
    return card(b, 288, "Mixture of experts: the router scores 8 experts, keeps experts 5 and 7, and mixes their outputs.")


def main() -> None:
    for name, draw in (("attention", attention), ("roofline", roofline), ("rrf", rrf), ("tiling", tiling), ("maze", maze), ("moe", moe)):
        write(NOTES, name, draw)
    for name, draw in (("attention", attention_phone), ("roofline", roofline_phone), ("rrf", rrf_phone), ("tiling", tiling_phone),
                       ("maze", maze_phone), ("moe", moe_phone)):
        write(NOTES, name + "-phone", draw)


if __name__ == "__main__":
    main()
