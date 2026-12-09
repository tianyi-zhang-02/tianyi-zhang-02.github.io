#!/usr/bin/env python3
"""Figures for the homepage's Cooking AGI card and for the blog post "Run the null first".

    python3 _figures/make.py

Each figure is drawn twice, for the light and the dark theme, in the style of the blog's other
figures: the system font, white or black ground, grey for structure, blue and orange for the two
things being compared. Every number comes from the note or post the figure illustrates; the
peeking curves are computed exactly here, with the definitions of "Run the null first".

Writes images/notes/<name>-<theme>.svg, _blog/posts/null-first/fig<N>-<theme>.svg and the featured card's
cover, _blog/posts/engine-forgets/cover-<theme>.svg (from data/engine-forgets-probe.json). Each also gets a
phone version, <name>-phone-<theme>.svg, shown below 500px; so do the five figures of "RL taught the model to
remember what the engine forgets", whose wide versions come from inference-numerics (numbers copied to
data/engine-forgets-figs.json). Needs numpy and scipy.
"""
from __future__ import annotations

import math
import pathlib
from collections import deque

import numpy as np
from scipy.stats import binom

SITE = pathlib.Path(__file__).resolve().parent.parent
NOTES = SITE / "images" / "notes"
NULL = SITE / "_blog" / "posts" / "null-first"

THEMES = {
    "light": dict(ink="#1d1d1f", muted="#6e6e73", faint="#aeaeb2", grid="#e5e5ea", axis="#c7c7cc", card="#f5f5f7",
                  wall="#e8e8ed", blue="#0071e3", blue_soft="#eef5fd", orange="#e8590c", orange_soft="#fdf1ea", on_fill="#ffffff"),
    "dark": dict(ink="#f5f5f7", muted="#a1a1a6", faint="#636366", grid="#2c2c2e", axis="#48484a", card="#1c1c1e",
                 wall="#2c2c2e", blue="#2997ff", blue_soft="#0b1a2c", orange="#e76624", orange_soft="#26150b", on_fill="#ffffff"),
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
    b.append(text(215, 189, "router", t["card"] if t is THEMES["light"] else "#1d1d1f", 15, "middle", 600))
    b.append(text(215, 207, "scores all 8", t["card"] if t is THEMES["light"] else "#1d1d1f", 12, "middle"))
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


# ------------------------------------------------- the blog's featured card: the engine-forgets result

ENGINE = SITE / "_blog" / "posts" / "engine-forgets"


def engine_cover(t):
    """The post's key result at card size: the tail-replay gap on a fixed probe grows only under the shortcut."""
    import json
    d = json.loads((pathlib.Path(__file__).parent / "data" / "engine-forgets-probe.json").read_text())
    X0, X1, Y0, Y1 = 64, 400, 330, 56
    lo, hi = math.log10(.01), math.log10(30)
    X = lambda s_: X0 + s_ / 200 * (X1 - X0)
    Y = lambda v: Y0 - (math.log10(v) - lo) / (hi - lo) * (Y0 - Y1)
    b = [text(X0 - 40, 30, "gap between engine and trainer, nats per token (log)", t["muted"], 13)]
    for v, lab in ((.01, "0.01"), (.1, "0.1"), (1, "1"), (10, "10")):
        b.append(line(X0, Y(v), X1, Y(v), t["grid"] if v > .01 else t["axis"]))
        b.append(text(X0 - 8, Y(v) + 4, lab, t["muted"], 12, "end"))
    for s_ in (0, 100, 200):
        b.append(text(X(s_), Y0 + 20, str(s_), t["muted"], 12, "middle"))
    b.append(text(X1, Y0 + 40, "training step", t["muted"], 12, "end"))
    c = d["collapse_step"]
    b.append(line(X(c), Y1, X(c), Y0, t["axis"], 1, "3 4"))
    b.append(text(X(c) + 6, Y(.013), f"collapse, step {c}", t["muted"], 12))
    f = [(X(s_), Y(v)) for s_, v in d["weight_offset"]]
    r = [(X(s_), Y(v)) for s_, v in d["tail_replay"]]
    b.append(poly(f, t["faint"], 2.5))
    b.append(poly(r, t["orange"], 3))
    ring = "#ffffff" if t is THEMES["light"] else "#000000"
    s0, v0 = d["tail_replay"][0]
    b.append(circle(X(s0), Y(v0), 5, t["ink"], ring, 2))
    b.append(text(X(s0) + 8, Y(v0) + 20, f"all start at {v0:.3f}", t["ink"], 13))
    se, ve = d["exact_final"]
    b.append(circle(X(se), Y(ve), 6, t["blue"], ring, 2))
    labels = (("trained through the shortcut", f"{d['tail_replay'][-1][1]:.1f} at step {d['tail_replay'][-1][0]}", r[-1][1], t["orange"]),
              ("trained through a weight offset", "0.028–0.046 through step 130", f[-1][1], t["muted"]),
              ("trained exactly", f"{ve:.3f} at step {se}", Y(ve), t["blue"]))
    for title, sub, y, col in labels:
        b.append(text(X1 + 18, y - 2, title, col, 14, weight=600))
        b.append(text(X1 + 18, y + 15, sub, t["muted"], 12))
    return svg(W, H, b, "The tail-replay gap on a fixed probe: it grows to 13.7 nats per token only in the run trained through the "
                        "shortcut, stays flat under a weight offset until step 130, and ends at 0.020 under exact training.")


def engine_cover_phone(t):
    """The same chart for a phone-wide card: drawn at about the size it is shown, with the run labels in a key below
    the plot instead of beside the line ends, so no text is smaller than 12px on screen."""
    import json
    d = json.loads((pathlib.Path(__file__).parent / "data" / "engine-forgets-probe.json").read_text())
    PW = 330
    X0, X1, Y0, Y1 = 38, 316, 196, 40
    lo, hi = math.log10(.01), math.log10(30)
    X = lambda s_: X0 + s_ / 200 * (X1 - X0)
    Y = lambda v: Y0 - (math.log10(v) - lo) / (hi - lo) * (Y0 - Y1)
    b = [text(4, 16, "gap between engine and trainer (log)", t["muted"], 13)]
    for v, lab in ((.01, "0.01"), (.1, "0.1"), (1, "1"), (10, "10")):
        b.append(line(X0, Y(v), X1, Y(v), t["grid"] if v > .01 else t["axis"]))
        b.append(text(X0 - 6, Y(v) + 4, lab, t["muted"], 12, "end"))
    for s_ in (0, 100, 200):
        b.append(text(X(s_), Y0 + 18, str(s_), t["muted"], 12, "middle" if s_ < 200 else "end"))
    b.append(text(X(100) + 18, Y0 + 18, "training step", t["muted"], 12))
    c = d["collapse_step"]
    b.append(line(X(c), Y1 - 8, X(c), Y0, t["axis"], 1, "3 4"))
    b.append(text(X(c) - 6, Y1 + 4, f"collapse, step {c}", t["muted"], 12, "end"))
    f = [(X(s_), Y(v)) for s_, v in d["weight_offset"]]
    r = [(X(s_), Y(v)) for s_, v in d["tail_replay"]]
    b.append(poly(f, t["faint"], 2.5))
    b.append(poly(r, t["orange"], 3))
    ring = "#ffffff" if t is THEMES["light"] else "#000000"
    s0, v0 = d["tail_replay"][0]
    b.append(circle(X(s0), Y(v0), 4.5, t["ink"], ring, 2))
    b.append(text(X(s0) + 8, Y(v0) + 18, f"all start at {v0:.3f}", t["ink"], 12))
    se, ve = d["exact_final"]
    b.append(circle(X(se), Y(ve), 5.5, t["blue"], ring, 2))
    y = Y0 + 54
    keys = (("trained through the shortcut", f"{d['tail_replay'][-1][1]:.1f} at step {d['tail_replay'][-1][0]}", t["orange"], "line"),
            ("trained through a weight offset", "0.028–0.046 through step 130", t["faint"], "line"),
            ("trained exactly", f"{ve:.3f} at step {se}", t["blue"], "dot"))
    for title, sub, col, mark in keys:
        b.append(line(6, y - 5, 24, y - 5, col, 3) if mark == "line" else circle(15, y - 5, 5.5, col))
        b.append(text(34, y, title, t["orange"] if col == t["orange"] else t["blue"] if col == t["blue"] else t["ink"], 14, weight=600))
        b.append(text(34, y + 18, sub, t["muted"], 13))
        y += 46
    return svg(PW, int(y - 20), b, "The tail-replay gap on a fixed probe: it grows to 13.7 nats per token only in the run trained through "
                                  "the shortcut, stays flat under a weight offset until step 130, and ends at 0.020 under exact training.")


# --------------------------------------------------------------- "Run the null first": four figures

FW = 680


def bars(t, groups, title, note, width=FW, x=290, bar=250):
    """Horizontal bars in groups: (group label, top of scale, [(label, value, colour key, value text)])."""
    b, y = [], 40
    for glabel, top, rows in groups:
        b.append(text(40, y, glabel, t["ink"], 14, weight=600))
        y += 14
        for label, v, col, shown in rows:
            b.append(text(40, y + 19, label, t["muted"], 13))
            w = max(v / top * bar, 2 if v == 0 else 0)
            b.append(rect(x, y + 4, bar, 22, t["card"], 5))
            if w:
                b.append(rect(x, y + 4, w, 22, t[col], 5))
            b.append(text(x + bar + 10, y + 20, shown, t["ink"], 14, weight=600))
            y += 32
        y += 22
    if note:
        b.append(text(40, y, note, t["muted"], 13))
        y += 12
    return svg(width, int(y + 16), b, title)


def null1(t):
    return bars(t, [
        ("Notations identical: the answer is no", 100, [
            ("first rule", 94, "orange", "94%"),
            ("replacement", 0, "blue", "0%")]),
        ("One notation really works: the answer is yes", 100, [
            ("first rule, 100 songs", 3, "orange", "3%"),
            ("replacement, 100 songs", 94, "blue", "94%"),
            ("replacement, 16 songs", 2, "blue", "2%")]),
    ], "How often each rule says mixing notations helps: the first rule 94% with identical notations and 3% with a real effect; "
       "the replacement 0% and 94%.", "how often the rule says “mixing helps”, on made-up tables")


def wrong_yes(horizon: int, first_look: int = 10, lam: float = .4, alpha: float = .05):
    """Chance of a wrong yes by each item, for a model that passes exactly half: checking an exact one-sided
    5% test after every item from the 10th, and a bet that says yes once its wealth reaches 1/alpha."""
    # need[n]: the fewest passes out of n that the exact one-sided test calls significant, P(X >= k) <= alpha
    need = np.zeros(horizon + 1, dtype=int)
    for n in range(1, horizon + 1):
        k = np.arange(n + 2)
        need[n] = int(np.argmax(binom.sf(k - 1, n, .5) <= alpha))
    out = {}
    for rule in ("peek", "bet"):
        alive, said, curve = np.array([1.0]), 0.0, [0.0]
        for n in range(1, horizon + 1):
            nxt = np.zeros(n + 1)
            nxt[:-1] += .5 * alive
            nxt[1:] += .5 * alive
            k = np.arange(n + 1)
            if rule == "peek":
                stop = (k >= need[n]) & (n >= first_look)
            else:
                stop = k * math.log1p(lam / 2) + (n - k) * math.log1p(-lam / 2) >= math.log(1 / alpha)
            said += nxt[stop].sum()
            nxt[stop] = 0.0
            alive = nxt
            curve.append(said)
        out[rule] = np.array(curve)
    return out


CURVES = None


def null2(t):
    global CURVES
    if CURVES is None:
        CURVES = wrong_yes(5000)
        for n, peek, bet in ((100, .184, .019), (1000, .325, .046), (5000, .410, .046)):
            assert abs(CURVES["peek"][n] - peek) < .0006 and abs(CURVES["bet"][n] - bet) < .0006, (n, CURVES["peek"][n], CURVES["bet"][n])
    X0, X1, Y0, Y1 = 70, 600, 290, 34
    X = lambda n: X0 + (math.log10(n) - 1) / (math.log10(5000) - 1) * (X1 - X0)
    Y = lambda p: Y0 - p / .45 * (Y0 - Y1)
    b = []
    for p in (0, .1, .2, .3, .4):
        b.append(line(X0, Y(p), X1, Y(p), t["grid"] if p else t["axis"]))
        b.append(text(X0 - 8, Y(p) + 4, f"{p:.0%}", t["muted"], 12, "end"))
    for n in (10, 100, 1000, 5000):
        b.append(text(X(n), Y0 + 20, f"{n:,}", t["muted"], 12, "middle"))
    b.append(text((X0 + X1) / 2, Y0 + 42, "items answered (log)", t["muted"], 12, "middle"))
    b.append(line(X0, Y(.05), X1, Y(.05), t["ink"], 1, "4 4"))
    b.append(text(X1, Y(.05) - 7, "5%, what the test promises", t["muted"], 12, "end"))
    ns = np.unique(np.round(np.logspace(1, math.log10(5000), 240)).astype(int))
    b.append(poly([(X(n), Y(CURVES["peek"][n])) for n in ns], t["orange"], 2.5))
    b.append(poly([(X(n), Y(CURVES["bet"][n])) for n in ns], t["blue"], 2.5))
    for n in (100, 5000):
        p = CURVES["peek"][n]
        b.append(circle(X(n), Y(p), 5, t["orange"], t["on_fill"] if t is THEMES["light"] else "#000", 2))
        b.append(text(X(n) - 8, Y(p) - 10, f"{p:.0%} by item {n:,}", t["ink"], 13, "end", 600))
    b.append(text(X(1000), Y(.30) - 40, "an exact 5% test, checked after every item", t["orange"], 13, "end", 600))
    b.append(text(X1, Y(0) - 8, "a bet that stops at 20× (λ = 0.4)", t["blue"], 13, "end", 600))
    return svg(FW, 350, b, "Chance of a wrong yes when the answer is no: an exact 5% test checked after every item reaches 18% by item 100 "
                           "and 41% by item 5,000; a betting test stays under 5%.")


def null3(t):
    return bars(t, [
        ("Made-up vectors with no length in them", 100, [
            ("before the correction", 26, "blue", "26%"),
            ("after regressing length out", 56, "orange", "56%")]),
        ("Qwen3 8B and Llama 3.2 3B", 100, [
            ("across notations", 14.4, "blue", "at most 14.4%"),
            ("same notation, other layout", 98.5, "blue", "98.5–100%")]),
    ], "The length correction raised a 26% score to 56% on vectors with no length in them. In the real models, at most 14.4% of "
       "arrangements find their partner across notations, against 98.5–100% for the same notation in another layout.",
       "share of arrangements whose partner is found", width=FW)


def null4(t):
    return bars(t, [
        ("Qwen3 8B on 600 multiplications", 100, [
            ("stated confidence, 597 of 600", 100, "faint", "100%"),
            ("right, all 600", 41.8, "blue", "41.8%"),
            ("right, two-digit factors", 96.7, "blue", "96.7%"),
            ("right, four-digit factors", 0, "blue", "0%")]),
        ("Brier score, lower is better", .6, [
            ("the model's stated confidence", .570, "orange", "0.570"),
            ("a forecaster that never reads the question", .249, "blue", "0.249")]),
    ], "Qwen3 8B wrote 100% confidence on 597 of 600 multiplications and was right 41.8% of the time; its Brier score was "
       "0.570, against 0.249 for a forecaster that never reads the question.", None, x=340, bar=210)


# ------------------------------------------------------------------------- phone versions
#
# Below 500px the pages swap each figure for a version drawn at about the size a phone shows it, so
# no label is much under 12px on screen: the Cooking AGI notes at 300 x 300 (the card shows them at
# about 294px), the posts' figures at 360 wide (a post's figures run edge to edge, about 390px).
# The content is the same as the wide figure's; labels move from beside the marks to a key or a
# line of their own where the width runs out.

GW = 300            # the notes card
PW = 360            # a post's figures


def rich(x, y, parts, size=13, anchor="start"):
    """One line of text in several colours: parts are (text, colour, weight)."""
    spans = "".join(f'<tspan fill="{c}" font-weight="{w}">{esc(s)}</tspan>' for s, c, w in parts)
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}">{spans}</text>'


def card(b: list[str], h: float, title: str) -> str:
    """A notes-card figure: the drawing, h tall, centred in a 300 x 300 square so all six share a size."""
    return svg(GW, GW, [f'<g transform="translate(0 {(GW - h) / 2:.1f})">'] + b + ["</g>"], title)


def ring(t):
    return "#ffffff" if t is THEMES["light"] else "#000000"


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
    on_ink = t["card"] if t is THEMES["light"] else "#1d1d1f"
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


def bars_phone(t, groups, title, note):
    """The posts' bar figures at phone width: each label on its own line above its bar."""
    x, track = 8, 250
    b, y = [], 20
    for glabel, top, rows in groups:
        b.append(text(x, y, glabel, t["ink"], 14, weight=600))
        y += 10
        for label, v, col, shown in rows:
            b.append(text(x, y + 16, label, t["muted"], 13))
            w = max(v / top * track, 2 if v == 0 else 0)
            b.append(rect(x, y + 23, track, 18, t["card"], 4))
            if w:
                b.append(rect(x, y + 23, w, 18, t[col], 4))
            b.append(text(x + track + 8, y + 37, shown, t["ink"], 13, weight=600))
            y += 46
        y += 26
    for s in note or ():
        b.append(text(x, y, s, t["muted"], 13))
        y += 18
    return svg(PW, int(y), b, title)


def null1_phone(t):
    return bars_phone(t, [
        ("Notations identical: the answer is no", 100, [
            ("first rule", 94, "orange", "94%"),
            ("replacement", 0, "blue", "0%")]),
        ("One notation works: the answer is yes", 100, [
            ("first rule, 100 songs", 3, "orange", "3%"),
            ("replacement, 100 songs", 94, "blue", "94%"),
            ("replacement, 16 songs", 2, "blue", "2%")]),
    ], "How often each rule says mixing notations helps: the first rule 94% with identical notations and 3% with a real effect; "
       "the replacement 0% and 94%.", ("how often the rule says “mixing helps”,", "on made-up tables"))


def null2_phone(t):
    global CURVES
    if CURVES is None:
        CURVES = wrong_yes(5000)
    X0, X1, Y0, Y1 = 40, 348, 200, 26
    X = lambda n: X0 + (math.log10(n) - 1) / (math.log10(5000) - 1) * (X1 - X0)
    Y = lambda p: Y0 - p / .45 * (Y0 - Y1)
    b = []
    for p in (0, .1, .2, .3, .4):
        b.append(line(X0, Y(p), X1, Y(p), t["grid"] if p else t["axis"]))
        b.append(text(X0 - 6, Y(p) + 4, f"{p:.0%}", t["muted"], 12, "end"))
    for n in (10, 100, 1000, 5000):
        b.append(text(X(n), Y0 + 18, f"{n:,}", t["muted"], 12, "end" if n == 5000 else "middle"))
    b.append(text((X0 + X1) / 2, Y0 + 36, "items answered (log)", t["muted"], 12, "middle"))
    b.append(line(X0, Y(.05), X1, Y(.05), t["ink"], 1, "4 4"))
    b.append(text(X1, Y(.05) - 6, "5%, what the test promises", t["muted"], 12, "end"))
    ns = np.unique(np.round(np.logspace(1, math.log10(5000), 240)).astype(int))
    b.append(poly([(X(n), Y(CURVES["peek"][n])) for n in ns], t["orange"], 2.5))
    b.append(poly([(X(n), Y(CURVES["bet"][n])) for n in ns], t["blue"], 2.5))
    for n in (100, 5000):
        p = CURVES["peek"][n]
        b.append(circle(X(n), Y(p), 4.5, t["orange"], ring(t), 2))
        b.append(text(X(n) - 8, Y(p) - 9, f"{p:.0%} by item {n:,}", t["ink"], 13, "end", 600))
    ly = Y0 + 64
    b.append(line(8, ly - 5, 28, ly - 5, t["orange"], 2.5))
    b.append(text(36, ly, "an exact 5% test, checked after every item", t["orange"], 13, weight=600))
    b.append(line(8, ly + 17, 28, ly + 17, t["blue"], 2.5))
    b.append(text(36, ly + 22, "a bet that stops at 20× (λ = 0.4)", t["blue"], 13, weight=600))
    return svg(PW, ly + 30, b, "Chance of a wrong yes when the answer is no: an exact 5% test checked after every item reaches 18% by "
                               "item 100 and 41% by item 5,000; a betting test stays under 5%.")


def null3_phone(t):
    return bars_phone(t, [
        ("Made-up vectors with no length in them", 100, [
            ("before the correction", 26, "blue", "26%"),
            ("after regressing length out", 56, "orange", "56%")]),
        ("Qwen3 8B and Llama 3.2 3B", 100, [
            ("across notations", 14.4, "blue", "at most 14.4%"),
            ("same notation, other layout", 98.5, "blue", "98.5–100%")]),
    ], "The length correction raised a 26% score to 56% on vectors with no length in them. In the real models, at most 14.4% of "
       "arrangements find their partner across notations, against 98.5–100% for the same notation in another layout.",
       ("share of arrangements whose partner is found",))


def null4_phone(t):
    return bars_phone(t, [
        ("Qwen3 8B on 600 multiplications", 100, [
            ("stated confidence, 597 of 600", 100, "faint", "100%"),
            ("right, all 600", 41.8, "blue", "41.8%"),
            ("right, two-digit factors", 96.7, "blue", "96.7%"),
            ("right, four-digit factors", 0, "blue", "0%")]),
        ("Brier score, lower is better", .6, [
            ("the model's stated confidence", .570, "orange", "0.570"),
            ("a forecaster that never reads the question", .249, "blue", "0.249")]),
    ], "Qwen3 8B wrote 100% confidence on 597 of 600 multiplications and was right 41.8% of the time; its Brier score was "
       "0.570, against 0.249 for a forecaster that never reads the question.", None)


# "RL taught the model to remember what the engine forgets": its five figures were drawn by
# inference-numerics' blog/make_figures.py; these phone versions read the same numbers, copied to
# data/engine-forgets-probe.json (figure 2) and data/engine-forgets-figs.json (figures 3 and 5).

GRAY = "#8e8e93"


def ef_dot(x, y, c, t, r=4.5, square=False):
    if square:
        s = r * 1.8
        return f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:.1f}" height="{s:.1f}" rx="1.5" fill="{c}" stroke="{ring(t)}" stroke-width="2"/>'
    return circle(x, y, r, c, ring(t), 2)


def ef_data():
    import json
    here = pathlib.Path(__file__).parent / "data"
    return (json.loads((here / "engine-forgets-probe.json").read_text()), json.loads((here / "engine-forgets-figs.json").read_text()))


def ef1_phone(t):
    x0, xw, xe, xr = 8, 208, 268, 352
    yE, yR = 58, 126
    b = [text(xr, 14, "window: last 10% of the prompt, about 254 tokens", t["muted"], 12, "end"),
         rect(xw, 22, xe - xw, 140, t["card"], 8)]
    for y, start in ((yE, x0), (yR, xw)):
        for i in range(41):
            x = x0 + i * (xe - x0) / 40
            if x >= start - .5:
                b.append(line(x, y - 4, x, y + 4, t["axis"], 1))
        b.append(line(xe, y, xr, y, t["grid"], 6))
    b.append(text((xe + xr) / 2, yE - 14, "response", t["muted"], 12, "middle"))
    b.append(rich(x0, 40, [("Trainer", t["ink"], 600), ("  exact prefill", t["muted"], 400)], 14))
    b.append(line(x0, yE, xe, yE, t["ink"], 2.5))
    b.append(text(x0, yE + 22, "the GDN state runs from the first token", t["muted"], 12))
    b.append(rich(x0, yR - 18, [("Engine", t["ink"], 600), ("  tail replay", t["muted"], 400)], 14))
    b.append(text(x0, yR + 4, "skipped", t["muted"], 12))
    b.append(line(xw, yR, xe, yR, t["orange"], 2.5))
    b.append(circle(xw, yR, 5, ring(t), t["orange"], 2))
    b.append(text(xw - 10, yR + 4, "starts from zero here", t["muted"], 12, "end"))
    b.append(circle(xe, yE, 5, t["ink"], ring(t), 2))
    b.append(circle(xe, yR, 5, t["orange"], ring(t), 2))
    b.append(line(xe, yR + 8, xe, 176, t["ink"], 1))
    b.append(text(xe + 6, 190, "states differ by", t["ink"], 12, "end"))
    b.append(text(xe + 6, 206, "what survives the window", t["ink"], 12, "end"))
    return svg(PW, 214, b, "Tail replay: the engine rebuilds each GDN state from zero over the last 10% of the prompt; the trainer runs "
                           "it over the whole prompt.")


def ef2_phone(t):
    d, _ = ef_data()
    X0, X1, Y0, Y1 = 40, 348, 210, 30
    lo, hi = math.log10(.01), math.log10(20)
    X = lambda s: X0 + (X1 - X0) * s / 200
    Y = lambda v: Y0 - (Y0 - Y1) * (math.log10(v) - lo) / (hi - lo)
    b = [text(4, 14, "nats per token, log scale", t["muted"], 12)]
    for v, lab in ((.01, "0.01"), (.1, "0.1"), (1, "1"), (10, "10")):
        b.append(line(X0, Y(v), X1, Y(v), t["grid"]))
        b.append(text(X0 - 6, Y(v) + 4, lab, t["muted"], 12, "end"))
    for s in range(0, 201, 50):
        b.append(text(X(s), Y0 + 18, str(s), t["muted"], 12, "end" if s == 200 else "middle"))
    b.append(line(X0, Y0, X1, Y0, t["axis"]))
    b.append(text(X1, Y0 + 36, "training step", t["muted"], 12, "end"))
    c = d["collapse_step"]
    b.append(line(X(c), Y1, X(c), Y0, t["grid"], 1))
    b.append(text(X(c) - 6, Y(.0125), f"(b) collapses at step {c}", t["muted"], 12, "end"))
    pb, pf = d["tail_replay"], d["weight_offset"]
    b.append(poly([(X(s), Y(v)) for s, v in pf], GRAY))
    b.append(poly([(X(s), Y(v)) for s, v in pb], t["orange"]))
    b.append(ef_dot(X(pb[-1][0]), Y(pb[-1][1]), t["orange"], t))
    b.append(ef_dot(X(pf[-1][0]), Y(pf[-1][1]), GRAY, t))
    b.append(ef_dot(X(0), Y(pb[0][1]), GRAY, t))
    se, ve = d["exact_final"]
    b.append(ef_dot(X(se), Y(ve), t["blue"], t))
    ly = Y0 + 64
    for i, (lab, col) in enumerate((("(b) trained through tail replay", t["orange"]), ("(f) trained through a weight offset", GRAY),
                                     ("(a) trained exactly, measured at the end", t["blue"]))):
        y = ly + i * 22
        b.append(ef_dot(18, y - 5, col, t) if i == 2 else line(8, y - 5, 28, y - 5, col, 2.5))
        b.append(text(36, y, lab, t["ink"], 13))
    return svg(PW, ly + 52, b, "The tail-replay gap on a fixed probe, measured on each run's current weights. It grows only in the run "
                               "trained through tail replay.")


def ef3_phone(t):
    _, f = ef_data()
    heads = f["fig3_heads"]
    b = []
    keys = ((GRAY, "start"), (t["blue"], "after 200 exact steps (a)"), (t["orange"], "after 30 tail-replay steps (b, re-run)"))
    for i, (c, lab) in enumerate(keys):
        b.append(ef_dot(13, 14 + i * 20 - 4, c, t))
        b.append(text(26, 14 + i * 20, lab, t["ink"], 13))
    top, row = 92, 26
    L, R = 100, 348
    X = lambda v: L + (R - L) * v
    bottom = top + row * len(heads)
    for v in (0, .25, .5, .75, 1):
        b.append(line(X(v), top - 12, X(v), bottom - 8, t["grid"]))
        b.append(text(X(v), bottom + 10, f"{int(v * 100)}%", t["muted"], 12, "end" if v == 1 else "middle"))
    b.append(text(R, bottom + 30, "share of the earlier state left after the window", t["muted"], 12, "end"))
    for k, h in enumerate(heads):
        y = top + row * k
        b.append(text(4, y + 4, f"layer {h['layer']}, head {h['head']}", t["ink"], 12))
        b.append(line(X(h["start"]), y, X(h["exact"]), y, t["blue"], 2, "round"))
        b.append(line(X(h["start"]), y, X(h["replay"]), y, t["orange"], 2, "round"))
        b.append(ef_dot(X(h["exact"]), y, t["blue"], t))
        b.append(ef_dot(X(h["replay"]), y, t["orange"], t))
        b.append(ef_dot(X(h["start"]), y, GRAY, t))
    return svg(PW, bottom + 38, b, "For the ten heads with the most state error at the start, exact training shortened the memory of nearly all "
                                   "of them and tail-replay training lengthened it.")


def ef4_phone(t):
    x, w, h = 80, 272, 76
    boxes = ((0, ["Worse answers carry more mismatch", "below the group mean: 0.035 vs 0.028", "nats per token, and 113 vs 89 tokens"], None),
             (112, ["GRPO's c part pushes the trainer", "away from the engine", "+0.84 of the +1.37 total push at step 0"], t["orange"]),
             (236, ["The slow heads' memory lengthens", "on the trainer's side; the rebuild", "cannot follow"], None),
             (348, ["The rebuild drops more state", "state error ×1.6–1.7 by step 10,", "and the gap D rises"], None))
    b = []
    for y, lines_, accent in boxes:
        b.append(rect(x, y, w, h, t["card"], 12))
        if accent:
            b.append(rect(x, y + 12, 3, h - 24, accent, 1.5))
        for k, s in enumerate(lines_):
            b.append(text(x + 14, y + 24 + 18 * k, s, t["ink"] if k == 0 else t["muted"], 13 if k == 0 else 12, weight=600 if k == 0 else 400))
    ax = x + 22
    for (y0, y1), labels in (((h, 112), ["measured"]), ((188, 236), ["needed: without c, the memory", "test read unchanged (10 steps)"]),
                             ((312, 348), ["measured"])):
        b.append(arrow(ax, y0 + 6, ax, y1 - 6, t["muted"]))
        mid = (y0 + y1) / 2 + 4 - 8 * (len(labels) - 1)
        for k, s in enumerate(labels):
            b.append(text(ax + 12, mid + 16 * k, s, t["muted"], 12))
    b.append(poly([(x - 2, 348 + h / 2), (66, 348 + h / 2), (66, h / 2)], t["muted"], 1.5))
    b.append(arrow(66, h / 2, x - 4, h / 2, t["muted"]))
    for k, s in enumerate(("closes", "the loop", "(inferred)")):
        b.append(text(58, 198 + 16 * k, s, t["muted"], 12, "end"))
    return svg(PW, 348 + h, b, "The loop: worse answers carry more mismatch; GRPO's c part pushes the trainer away from the engine; the slow "
                               "heads remember longer; the rebuild drops more state.")


def ef5_phone(t):
    _, f = ef_data()
    style = {"with c, run 1": (t["orange"], False), "with c, run 2": (t["orange"], True), "without c": (t["blue"], False)}
    b, lx = [], 8
    for k, (c, sq) in style.items():
        b.append(ef_dot(lx + 5, 10, c, t, square=sq))
        b.append(text(lx + 15, 14, k, t["ink"], 13))
        lx += 15 + 6.6 * len(k) + 22

    def panel(top, title, lo, hi, ticks, fmt, xmax, xticks, series, first_gray):
        X0, X1, Y1, Y0 = 52, 348, top + 18, top + 138
        X = lambda s: X0 + (X1 - X0) * s / xmax
        Y = lambda v: Y0 - (Y0 - Y1) * (v - lo) / (hi - lo)
        b.append(text(4, top, title, t["ink"], 14, weight=600))
        for v in ticks:
            b.append(line(X0, Y(v), X1, Y(v), t["grid"]))
            b.append(text(X0 - 6, Y(v) + 4, fmt(v), t["muted"], 12, "end"))
        for s in xticks:
            b.append(text(X(s), Y0 + 18, str(s), t["muted"], 12, "end" if s == xmax else "middle"))
        b.append(text(X1, Y0 + 36, "training step", t["muted"], 12, "end"))
        for k, pts in series.items():
            b.append(poly([(X(s), Y(v)) for s, v in pts], style[k][0]))
        for k, pts in series.items():
            c, sq = style[k]
            for s, v in (pts[1:] if first_gray else pts[-1:]):
                b.append(ef_dot(X(s), Y(v), c, t, square=sq))
        if first_gray:
            b.append(ef_dot(X(0), Y(next(iter(series.values()))[0][1]), GRAY, t))
        return Y0 + 36

    end = panel(52, "State error E at the window's end", 800, 1600, range(800, 1601, 200), lambda v: f"{v:,}", 10, (0, 5, 10), f["fig5_E"], True)
    end = panel(end + 44, "Gap D on each training batch", .03, .055, [.03 + .005 * i for i in range(6)], lambda v: f"{v:.3f}", 9, (0, 3, 6, 9),
                f["fig5_D"], False)
    return svg(PW, int(end + 8), b, "Removing GRPO's c part: with it, the state error and the training gap rise in both runs; without it, the "
                                    "gap stays flat and the state error rises far less.")


def main() -> None:
    for name, draw in (("attention", attention), ("roofline", roofline), ("rrf", rrf), ("tiling", tiling), ("maze", maze), ("moe", moe)):
        write(NOTES, name, draw)
    for name, draw in (("attention", attention_phone), ("roofline", roofline_phone), ("rrf", rrf_phone), ("tiling", tiling_phone),
                       ("maze", maze_phone), ("moe", moe_phone)):
        write(NOTES, name + "-phone", draw)
    for name, draw in (("fig1", null1), ("fig2", null2), ("fig3", null3), ("fig4", null4)):
        write(NULL, name, draw)
    for name, draw in (("fig1", null1_phone), ("fig2", null2_phone), ("fig3", null3_phone), ("fig4", null4_phone)):
        write(NULL, name + "-phone", draw)
    for name, draw in (("fig1", ef1_phone), ("fig2", ef2_phone), ("fig3", ef3_phone), ("fig4", ef4_phone), ("fig5", ef5_phone)):
        write(ENGINE, name + "-phone", draw)
    write(ENGINE, "cover", engine_cover)
    write(ENGINE, "cover-phone", engine_cover_phone)
    print("peeking check:", {n: (round(CURVES['peek'][n], 3), round(CURVES['bet'][n], 3)) for n in (20, 100, 1000, 5000)})


if __name__ == "__main__":
    main()
