#!/usr/bin/env python3
"""
Render the profile README's tactile sketchbook SVG spreads into cards/, and
refresh the card block in README.md.

Look: frameless digital scrapbook / zine aesthetic — torn parchment paper,
washi tape, polaroid project scraps, a dot-grid lab notebook, and die-cut
stickers floating on transparent SVGs. Hand-drawn text and doodles directly
on the transparent canvas flip ink between light (#2E2924) and dark (#FBF6D6)
themes via <picture> so nothing ever sinks into GitHub's background.

Every asset is a standalone SVG shown through <img>, so it uses only what
GitHub allows: inline CSS animations, SMIL, embedded SIL OFL WOFF fonts, and
embedded PNG data URIs (no scripts, no external requests).

Live numbers come from data/contributions.json (fetch_contributions.py).

    python scripts/render_cards.py
"""
import base64
import calendar
import datetime
import hashlib
import json
import math
import os
import random
import re
from html import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
ASSETS = os.path.join(ROOT, ".github", "assets")
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
README = os.path.join(ROOT, "README.md")

# ---- profile content (edit freely) ------------------------------------------
GREETING = "hey, i'm phat!"
FULL_NAME = "thinh phat ho"
ROLE_NOTE = "software engineering @ uit · hcmc"
TAGLINE = "builds machines that see"
BIO_LINES = [
    ("i'm phat — a ", "software engineering student", "mark-sage", " at uit in ho chi minh city,"),
    ("researching ", "ai / computer vision", "mark-coral", " & building reliable backend systems."),
    ("most good ideas (and worst bugs) happen ", "late at night", "mark-yellow", " —"),
    ("between cloud log transformers, drone vlm pipelines, and .net services."),
    ("always tinkering with tiny tools, ui details, and too much iced coffee."),
]
TOOL_STICKERS = [
    # Row 1: languages & ML (grounded in data/contributions.json + resume.pdf)
    [
        ("python", "Python", "#3B6E9C"),
        ("pytorch", "PyTorch", "#C85A3B"),
        ("typescript", "TypeScript", "#3178C6"),
        ("javascript", "JavaScript", "#8A6312"),
        ("swift", "Swift", "#C85A3B"),
        ("dotnet", "C# / .NET", "#5B6F4F"),
    ],
    # Row 2: AI agents, infra & data
    [
        ("antigravity", "Antigravity", "#2B7DE9"),
        ("claude", "Claude", "#C85A3B"),
        ("docker", "Docker", "#2C5D8A"),
        ("postgresql", "PostgreSQL", "#336791"),
        ("redis", "Redis", "#B84D30"),
        ("rabbitmq", "RabbitMQ", "#B86420"),
    ],
]
LINK_STAMPS = [
    ("thinhphatho.pages.dev", "https://thinhphatho.pages.dev/", "butter"),
    ("resume.pdf", "https://github.com/miyxotkem/miyxotkem/blob/HEAD/resume.pdf", "coral"),
    ("uit projects", "https://github.com/miyxotkem-uit", "sage"),
    ("mods", "https://github.com/miyxotkem-mods", "blue"),
    ("email", "mailto:hothinhphat06@gmail.com", "paper"),
    ("uit email", "mailto:24521293@gm.uit.edu.vn", "paper"),
]
# Kept for compatibility with external references
FOOTER_LINKS = [(lbl, url) for lbl, url, _ in LINK_STAMPS]
LINK_URL = "https://thinhphatho.pages.dev/"

# ---- palettes ---------------------------------------------------------------
# Paper, polaroids, and vinyl stickers stay warm & tactile in both themes,
# while bare ink drawn on the transparent canvas flips for contrast against
# GitHub Light (#ffffff) and GitHub Dark (#0d1117).
THEMES = {
    "light": dict(
        CANVAS_INK="#2E2924",
        CANVAS_MUTED="#5C5349",
        CANVAS_ACCENT="#B84D30",   # terracotta WCAG AA >= 4.5:1 on #fff
        CANVAS_SAGE="#4F6642",
        CANVAS_BLUE="#2C5D8A",
        CANVAS_HILITE="#E8BC4B",
        HALFTONE="#2E2924",
        HALFTONE_OP="0.09",
        SHADOW_COL="#2E2924",
        SHADOW_OP="0.18",
        STICKER_SHADOW_OP="0.28",
        # Tactile paper surface tokens (constant warm materiality)
        PAPER="#FAF8F2",
        PAPER_BUTTER="#FBF6D6",
        PAPER_WARM="#FFF6E6",
        PAPER_EDGE="#E6DEC9",
        RULE="#E8E1D1",
        DOT="#CEC5B2",
        INK="#2E2924",
        MUTED="#645B50",
        SAGE="#8A9A7B",
        SAGE_DEEP="#556B47",
        CORAL="#D97757",
        CORAL_DEEP="#B84D30",
        YELLOW="#F2D06B",
        YELLOW_DEEP="#9A6D14",
        BLUE="#3B6E9C",
        EMPTY="#E2DAC8",
        CHALK_BG="#2E2924",
        SAGE_WASH="#EAF0E6",
        BLUE_WASH="#E8EEF3",
        STAMP_RIM="#D7CEB9",
        COFFEE="#BFA07A",
        # Back-compat semantic aliases used by data helpers
        LEVELS=["#E2DAC8", "#F2D06B", "#D97757", "#6E8460", "#3B6E9C"],
    ),
    "dark": dict(
        CANVAS_INK="#FBF6D6",
        CANVAS_MUTED="#BDB4A4",
        CANVAS_ACCENT="#EE9B7B",
        CANVAS_SAGE="#A9BA9A",
        CANVAS_BLUE="#82B6E3",
        CANVAS_HILITE="#F2D06B",
        HALFTONE="#FBF6D6",
        HALFTONE_OP="0.08",
        SHADOW_COL="#000000",
        SHADOW_OP="0.46",
        STICKER_SHADOW_OP="0.50",
        PAPER="#FAF8F2",
        PAPER_BUTTER="#FBF6D6",
        PAPER_WARM="#FFF6E6",
        PAPER_EDGE="#E6DEC9",
        RULE="#E8E1D1",
        DOT="#CEC5B2",
        INK="#2E2924",
        MUTED="#645B50",
        SAGE="#8A9A7B",
        SAGE_DEEP="#556B47",
        CORAL="#D97757",
        CORAL_DEEP="#B84D30",
        YELLOW="#F2D06B",
        YELLOW_DEEP="#9A6D14",
        BLUE="#3B6E9C",
        EMPTY="#E2DAC8",
        CHALK_BG="#2E2924",
        SAGE_WASH="#EAF0E6",
        BLUE_WASH="#E8EEF3",
        STAMP_RIM="#D7CEB9",
        COFFEE="#BFA07A",
        LEVELS=["#E2DAC8", "#F2D06B", "#D97757", "#6E8460", "#3B6E9C"],
    ),
}
THEME = "light"


def use_theme(name):
    """Point module-level palette tokens at light or dark."""
    global THEME
    THEME = name
    globals().update(THEMES[name])


W = 880

# ---- typography (offline SIL OFL WOFF) --------------------------------------
BRUSH = "'Mansalva', 'Comic Sans MS', cursive"
HAND = "'Indie Flower', 'Segoe Print', cursive"
SCRIPT = "'Caveat', 'Indie Flower', cursive"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "mansalva": ("Mansalva", "normal", 400, "mansalva-latin-400-normal.woff"),
    "indie": ("Indie Flower", "normal", 400, "indie-flower-latin-400-normal.woff"),
    "caveat": ("Caveat", "normal", 600, "caveat-latin-600-normal.woff"),
    "mono": ("Geist Mono", "normal", 400, "geist-mono-latin-400-normal.woff"),
}

CSS = """
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes in{from{opacity:0}to{opacity:1}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes pop{0%{opacity:0;transform:scale(.82)}70%{opacity:1;transform:scale(1.03)}100%{opacity:1;transform:none}}
@keyframes bar{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes swipe{from{opacity:0;transform:scaleX(0)}to{opacity:1;transform:none}}
@keyframes bob{0%,100%{transform:translateY(0) rotate(0deg)}50%{transform:translateY(-4px) rotate(1.6deg)}}
@keyframes peekbob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3.5px)}}
@keyframes steam{0%{opacity:0;transform:translateY(4px)}35%{opacity:.75}100%{opacity:0;transform:translateY(-10px)}}
@keyframes bboxpulse{0%,100%{opacity:1}50%{opacity:.48}}
@keyframes drift{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
.u{opacity:0;animation:up .65s cubic-bezier(.2,.75,.2,1) both;transform-box:fill-box;transform-origin:center}
.i{opacity:0;animation:in .7s ease-out both}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.0s cubic-bezier(.35,.0,.2,1) both}
.pop{opacity:0;animation:pop .55s cubic-bezier(.2,.85,.3,1.12) both;transform-box:fill-box;transform-origin:center}
.b{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:bar .65s cubic-bezier(.2,.75,.2,1) both}
.swipe{opacity:0;transform-box:fill-box;transform-origin:left;animation:swipe .6s cubic-bezier(.2,.8,.2,1) both}
.bob{transform-box:fill-box;transform-origin:center;animation:bob 5.5s ease-in-out infinite}
.peekbob{transform-box:fill-box;transform-origin:bottom center;animation:peekbob 4.4s ease-in-out infinite}
.steam{transform-box:fill-box;transform-origin:center;animation:steam 3.2s ease-out infinite}
.bbox{animation:bboxpulse 2.8s ease-in-out infinite}
.drift{transform-box:fill-box;transform-origin:center;animation:drift 6.2s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){
  .u,.i,.draw,.pop,.b,.swipe,.bob,.peekbob,.steam,.bbox,.drift{
    animation:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important
  }
  .steam{opacity:.45!important}
}
"""

_font_cache = {}
_img_cache = {}


def font_css(keys):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        if fn not in _font_cache:
            with open(os.path.join(FONTS, fn), "rb") as f:
                _font_cache[fn] = base64.b64encode(f.read()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{_font_cache[fn]}) format('woff')}}"
        )
    return "".join(out)


def img_data_uri(filename):
    if filename not in _img_cache:
        with open(os.path.join(ASSETS, filename), "rb") as f:
            _img_cache[filename] = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    return _img_cache[filename]


def svg(w, h, body, fonts, label, css_extra=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" '
        f'viewBox="0 0 {w:g} {h:g}" role="img" aria-label="{escape(label)}">'
        f"<title>{escape(label)}</title>"
        f"<style>{font_css(fonts)}{CSS}{css_extra}</style>{body}</svg>"
    )


def at(s):
    return f' style="animation-delay:{s:.2f}s"'


# Stagger lower sections lightly so motion feels lively without hiding content.
START_OFFSET = {"about": 0.10, "projects": 0.22, "notebook": 0.34, "footer": 0.45}


def shift_start(content, off):
    content = re.sub(
        r'(style="[^"]*animation-delay:)([\d.]+)s',
        lambda m: f"{m[1]}{float(m[2]) + off:.2f}s",
        content,
    )
    return content


def write(name, content):
    key = name.split("-")[0].removesuffix(".svg")
    off = START_OFFSET.get(key, 0)
    if off:
        content = shift_start(content, off)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


def shadow_defs(prefix):
    return (
        f'<filter id="{prefix}-sh" x="-15%" y="-15%" width="132%" height="138%">'
        f'<feDropShadow dx="0" dy="6" stdDeviation="6.5" flood-color="{SHADOW_COL}" flood-opacity="{SHADOW_OP}"/>'
        f'<feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="{SHADOW_COL}" flood-opacity="0.10"/>'
        f"</filter>"
        f'<filter id="{prefix}-sh-sm" x="-22%" y="-22%" width="144%" height="150%">'
        f'<feDropShadow dx="0" dy="3.5" stdDeviation="3.5" flood-color="{SHADOW_COL}" flood-opacity="{STICKER_SHADOW_OP}"/>'
        f"</filter>"
    )


# ---- tactile drawing helpers (deterministic seeds for clean hourly diffs) ---
def torn_rect_path(x, y, w, h, seed=1, edges="all", amp=4.0, step=15.0):
    """Build a closed SVG path with organic torn-paper edges on chosen sides."""
    rng = random.Random(seed)
    pts = []

    def edge_points(x0, y0, x1, y1, nx, ny, jagged):
        dist = math.hypot(x1 - x0, y1 - y0)
        n = max(2, int(dist / step))
        res = []
        for i in range(n):
            t = i / n
            px = x0 + (x1 - x0) * t
            py = y0 + (y1 - y0) * t
            if jagged and 0 < i < n:
                # Two-frequency roughness feels ripped rather than saw-toothed
                jitter = (rng.uniform(-1, 1) * 0.72 + math.sin(i * 1.9 + seed) * 0.28) * amp
                px += nx * jitter
                py += ny * jitter
            res.append((round(px, 1), round(py, 1)))
        return res

    use = set(edges.split(",")) if edges != "all" else {"top", "right", "bottom", "left"}
    pts += edge_points(x, y, x + w, y, 0, -1, "top" in use)
    pts += edge_points(x + w, y, x + w, y + h, 1, 0, "right" in use)
    pts += edge_points(x + w, y + h, x, y + h, 0, 1, "bottom" in use)
    pts += edge_points(x, y + h, x, y, -1, 0, "left" in use)
    return "M" + " L".join(f"{px:g},{py:g}" for px, py in pts) + " Z"


def washi_tape(x, y, w, h, angle, color, seed=1, striped=False):
    """Translucent masking-tape strip with zig-zag torn left and right ends."""
    rng = random.Random(seed)
    teeth = 5
    pts = []
    # Top edge
    pts.append((0.0, 0.0))
    pts.append((w, 0.0))
    # Right torn zig-zag
    for i in range(1, teeth):
        pts.append((w + rng.uniform(-2.6, 2.0), h * i / teeth))
    pts.append((w, h))
    pts.append((0.0, h))
    # Left torn zig-zag
    for i in range(teeth - 1, 0, -1):
        pts.append((rng.uniform(-2.0, 2.6), h * i / teeth))
    d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + " Z"
    stripes = ""
    if striped:
        lines = []
        for sx in range(-int(h), int(w + h), 11):
            lines.append(
                f'<line x1="{sx}" y1="{h}" x2="{sx + h * 0.7:.1f}" y2="0" '
                f'stroke="#FFFFFF" stroke-opacity="0.34" stroke-width="4"/>'
            )
        stripes = (
            f'<clipPath id="wt-{seed}"><path d="{d}"/></clipPath>'
            f'<g clip-path="url(#wt-{seed})">{"".join(lines)}</g>'
        )
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
        f'<path d="{d}" fill="{color}" fill-opacity="0.72"/>'
        f"{stripes}"
        f'<path d="{d}" fill="none" stroke="{INK}" stroke-opacity="0.08" stroke-width="0.8"/>'
        f"</g>"
    )


def halftone_cluster(cx, cy, rings=5, max_r=64, color=None, opacity=None):
    """Risograph-style concentric halftone dot cluster."""
    col = color or HALFTONE
    op = opacity if opacity is not None else HALFTONE_OP
    out = []
    for r_i in range(1, rings + 1):
        rad = max_r * r_i / rings
        count = max(8, int(round(2 * math.pi * rad / 11.5)))
        dot_r = 2.6 - 1.5 * (r_i - 1) / max(1, rings - 1)
        for j in range(count):
            ang = 2 * math.pi * j / count + r_i * 0.25
            dx = cx + math.cos(ang) * rad
            dy = cy + math.sin(ang) * rad
            out.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{dot_r:.2f}" fill="{col}" fill-opacity="{op}"/>')
    return "".join(out)


def paper_specks(x, y, w, h, seed=7, count=50, color="#A8987D"):
    rng = random.Random(seed)
    parts = []
    for _ in range(count):
        sx = rng.uniform(x + 8, x + w - 8)
        sy = rng.uniform(y + 8, y + h - 8)
        sr = rng.uniform(0.55, 1.35)
        op = rng.uniform(0.08, 0.20)
        parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.2f}" fill="{color}" fill-opacity="{op:.2f}"/>')
    return "".join(parts)


def sketch_circle(cx, cy, rx, ry, color, sw=2.1, seed=1, delay=0.9):
    """Hand-drawn double-pass pen loop around a focal point."""
    rng = random.Random(seed)
    pts = []
    steps = 28
    turns = 1.12
    for i in range(steps + 1):
        t = i / steps
        ang = -math.pi * 0.42 + t * 2 * math.pi * turns
        wob = 1.0 + math.sin(t * 7.2 + seed) * 0.055 + rng.uniform(-0.025, 0.025)
        px = cx + math.cos(ang) * rx * wob
        py = cy + math.sin(ang) * ry * (wob + 0.02)
        pts.append(f"{px:.1f},{py:.1f}")
    d = "M" + " L".join(pts)
    return (
        f'<path class="draw"{at(delay)} pathLength="1" d="{d}" fill="none" '
        f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
    )


def wavy_underline(x1, x2, y, color, sw=2.4, amp=2.2, freq=0.14, seed=0, delay=0.55):
    pts = []
    n = max(10, int((x2 - x1) / 8))
    for i in range(n + 1):
        t = i / n
        px = x1 + (x2 - x1) * t
        py = y + math.sin((px - x1) * freq + seed) * amp
        pts.append(f"{px:.1f},{py:.1f}")
    d = "M" + " L".join(pts)
    return (
        f'<path class="draw"{at(delay)} pathLength="1" d="{d}" fill="none" '
        f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>'
    )


def highlighter_swipe(x, y, w, h, color, angle=-0.8, opacity=0.42, delay=0.45):
    """Translucent marker swipe with angled chisel tips."""
    slant = h * 0.24
    d = f"M{slant:.1f},0 L{w:.1f},0 L{w - slant:.1f},{h:.1f} L0,{h:.1f} Z"
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
        f'<path class="swipe"{at(delay)} d="{d}" fill="{color}" fill-opacity="{opacity}"/>'
        f"</g>"
    )


def pushpin(cx, cy, color):
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f})">'
        f'<ellipse cx="2" cy="5.5" rx="7.5" ry="4" fill="#2E2924" fill-opacity="0.22"/>'
        f'<circle cx="0" cy="0" r="8" fill="{color}" stroke="{INK}" stroke-opacity="0.28" stroke-width="1.2"/>'
        f'<circle cx="-2.4" cy="-2.4" r="2.6" fill="#FFFFFF" fill-opacity="0.45"/>'
        f'<circle cx="0" cy="0" r="2.2" fill="{INK}" fill-opacity="0.22"/>'
        f"</g>"
    )


def paperclip(x, y, angle=-14):
    """Minimal sketched wire paperclip resting on the top edge of a card."""
    d = (
        "M8,22 L8,8 C8,2.5 16,2.5 16,8 L16,28 C16,32.5 9.5,32.5 9.5,28 "
        "L9.5,12 C9.5,9 14,9 14,12 L14,24"
    )
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle})">'
        f'<path d="{d}" fill="none" stroke="#2E2924" stroke-opacity="0.20" stroke-width="3.2" stroke-linecap="round" transform="translate(1.2 1.8)"/>'
        f'<path d="{d}" fill="none" stroke="#7A766E" stroke-width="2.1" stroke-linecap="round"/>'
        f'<path d="{d}" fill="none" stroke="#CFCBC2" stroke-width="0.7" stroke-linecap="round"/>'
        f"</g>"
    )


def sparkle(cx, cy, r, color, rot=0):
    k = r * 0.28
    d = f"M0,{-r} Q{k},{-k} {r},0 Q{k},{k} 0,{r} Q{-k},{k} {-r},0 Q{-k},{-k} 0,{-r} Z"
    return f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({rot})"><path d="{d}" fill="{color}"/></g>'


def tool_icon(key):
    """Simple, consistent 16x16 vector emblems for tool stickers (no emoji)."""
    if key == "antigravity":
        return (
            '<g transform="scale(0.1416)">'
            '<path fill="url(#agy-grad)" d="M89.6992 93.695C94.3659 97.195 101.366 94.8617 94.9492 88.445'
            'C75.6992 69.7783 79.7825 18.445 55.8659 18.445C31.9492 18.445 36.0325 69.7783 16.7825 88.445'
            'C9.78251 95.445 17.3658 97.195 22.0325 93.695C40.1159 81.445 38.9492 59.8617 55.8659 59.8617'
            'C72.7825 59.8617 71.6159 81.445 89.6992 93.695Z"/>'
            "</g>"
        )
    if key == "python":
        return (
            '<path d="M8,1.5 C5,1.5 5,3 5,4.5 L5,6 L9.5,6 L9.5,7 L4,7 C2.2,7 1.5,8.2 1.5,10 '
            'C1.5,11.8 2.2,13 4,13 L5.2,13 L5.2,11.3 C5.2,9.8 6.4,8.6 8,8.6 L11,8.6 '
            'C12.2,8.6 13,7.8 13,6.6 L13,4.2 C13,2.5 11.4,1.5 8,1.5 Z" fill="#3B6E9C"/>'
            '<circle cx="6.7" cy="3.7" r="0.9" fill="#FAF8F2"/>'
            '<path d="M8,14.5 C11,14.5 11,13 11,11.5 L11,10 L6.5,10 L6.5,9 L12,9 C13.8,9 14.5,7.8 14.5,6 '
            'C14.5,4.2 13.8,3 12,3 L10.8,3 L10.8,4.7 C10.8,6.2 9.6,7.4 8,7.4 L5,7.4 '
            'C3.8,7.4 3,8.2 3,9.4 L3,11.8 C3,13.5 4.6,14.5 8,14.5 Z" fill="#D9A63A" opacity="0.92"/>'
            '<circle cx="9.3" cy="12.3" r="0.9" fill="#FAF8F2"/>'
        )
    if key == "pytorch":
        return (
            '<path d="M8.6,1.6 L10.6,3.6 L7.5,6.7 A4.6,4.6 0 1,0 12.1,7.8 L13.8,6.1 '
            'A6.8,6.8 0 1,1 5.9,4.3 Z" fill="#C85A3B"/>'
            '<circle cx="10.7" cy="4.8" r="1.25" fill="#C85A3B"/>'
        )
    if key == "typescript":
        return (
            '<rect x="1.5" y="1.5" width="13" height="13" rx="2.5" fill="#3178C6"/>'
            f'<text x="8" y="11.6" text-anchor="middle" font-family="{MONO}" font-size="7.4" fill="#FAF8F2" font-weight="600">TS</text>'
        )
    if key == "javascript":
        return (
            '<rect x="1.5" y="1.5" width="13" height="13" rx="2.5" fill="#F2D06B" stroke="#2E2924" stroke-width="0.9" stroke-opacity="0.25"/>'
            f'<text x="8" y="11.6" text-anchor="middle" font-family="{MONO}" font-size="7.4" fill="#2E2924" font-weight="600">JS</text>'
        )
    if key == "swift":
        return (
            '<rect x="1.5" y="1.5" width="13" height="13" rx="3" fill="#D97757"/>'
            '<path d="M4.2,9.8 C6.4,10.5 8.2,9.8 9.2,8.5 C7.6,7.6 5.9,6 4.8,4.2 C6.4,5.4 8,6.3 9.4,7 '
            'C8.7,5.7 7.8,4.4 7,3.4 C8.8,4.8 10.6,6.8 11.4,8.6 C12.4,9.8 12.2,11.2 11.8,11.9 '
            'C10.9,11.2 10.2,10.8 9.4,11.1 C7.8,12 5.4,11.5 4.2,9.8 Z" fill="#FAF8F2"/>'
        )
    if key == "dotnet":
        return (
            '<rect x="1.5" y="1.5" width="13" height="13" rx="2.5" fill="#5B6F4F"/>'
            f'<text x="8" y="11.2" text-anchor="middle" font-family="{MONO}" font-size="6.6" fill="#FAF8F2">C#</text>'
        )
    if key == "docker":
        boxes = "".join(
            f'<rect x="{bx}" y="{by}" width="2.4" height="2.2" rx="0.3" fill="#3B6E9C"/>'
            for bx, by in ((3.2, 6.2), (6.0, 6.2), (8.8, 6.2), (6.0, 3.6), (8.8, 3.6))
        )
        return boxes + '<path d="M1.8,9.0 L13.8,9.0 C13.5,12.2 10.8,13.6 7.4,13.6 C4.1,13.6 2.0,11.9 1.8,9.0 Z" fill="#3B6E9C"/>'
    if key == "postgresql":
        return (
            '<ellipse cx="8" cy="4.4" rx="5.2" ry="2.2" fill="none" stroke="#336791" stroke-width="1.4"/>'
            '<path d="M2.8,4.4 L2.8,11.6 C2.8,12.8 5.1,13.8 8,13.8 C10.9,13.8 13.2,12.8 13.2,11.6 L13.2,4.4" '
            'fill="none" stroke="#336791" stroke-width="1.4"/>'
            '<path d="M2.8,8 C2.8,9.2 5.1,10.2 8,10.2 C10.9,10.2 13.2,9.2 13.2,8" fill="none" stroke="#336791" stroke-width="1.2"/>'
        )
    if key == "redis":
        return (
            '<polygon points="8,2.2 14,5 8,7.8 2,5" fill="#C85A3B"/>'
            '<polyline points="2,8 8,10.8 14,8" fill="none" stroke="#B84D30" stroke-width="1.5" stroke-linejoin="round"/>'
            '<polyline points="2,10.9 8,13.7 14,10.9" fill="none" stroke="#D97757" stroke-width="1.5" stroke-linejoin="round"/>'
        )
    if key == "rabbitmq":
        return (
            '<path d="M3,2.5 L5.6,2.5 L5.6,7.2 L7.6,7.2 L7.6,2.5 L10.2,2.5 L10.2,7.2 L12.6,7.2 '
            'C13.3,7.2 13.8,7.7 13.8,8.4 L13.8,12.6 C13.8,13.3 13.3,13.8 12.6,13.8 L3.8,13.8 '
            'C3.1,13.8 2.6,13.3 2.6,12.6 L2.6,3.1 C2.6,2.8 2.8,2.5 3,2.5 Z" fill="#C9742A"/>'
            '<circle cx="10.8" cy="10.4" r="1.2" fill="#FAF8F2"/>'
        )
    # claude starburst
    rays = []
    for k in range(8):
        ang = k * math.pi / 4
        r2 = 6.2 if k % 2 == 0 else 4.9
        rays.append(
            f'<line x1="8" y1="8" x2="{8 + math.cos(ang) * r2:.1f}" y2="{8 + math.sin(ang) * r2:.1f}" '
            f'stroke="#C85A3B" stroke-width="1.85" stroke-linecap="round"/>'
        )
    return "".join(rays)


# ---- section 1: frameless header + die-cut portrait sticker -----------------
def header_svg(data):
    h = 278
    year = (data.get("days") or [{}])[-1].get("date", str(datetime.date.today().year))[:4]
    stats = data.get("stats") or {}
    streak = stats.get("current_streak", 0)
    total = year_total(data)

    b = [
        f"<defs>{shadow_defs('hdr')}</defs>",
        # Subtle risograph halftone dots floating on transparent background
        f'<g class="i"{at(0.10)}>',
        halftone_cluster(74, 186, rings=5, max_r=66),
        halftone_cluster(806, 86, rings=4, max_r=54),
        "</g>",
        # Subtle hand-drawn sparkles & curls
        f'<g class="i"{at(0.32)}>',
        sparkle(566, 56, 7.5, CANVAS_HILITE, rot=14),
        sparkle(76, 74, 5.5, CANVAS_SAGE, rot=30),
        sparkle(832, 208, 6.0, CANVAS_ACCENT, rot=22),
        # Sketchy tiny arrow from greeting toward portrait sticker
        f'<path class="draw"{at(0.38)} pathLength="1" d="M558,132 C580,122 601,123 619,133" '
        f'fill="none" stroke="{CANVAS_SAGE}" stroke-width="2.1" stroke-linecap="round"/>',
        f'<path class="draw"{at(0.55)} pathLength="1" d="M610,126 L620,134 L609,137" '
        f'fill="none" stroke="{CANVAS_SAGE}" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"/>',
        "</g>",
        # Handwritten top annotation
        f'<text class="u"{at(0.04)} x="76" y="54" font-family="{MONO}" font-size="11.5" '
        f'letter-spacing="1.2" fill="{CANVAS_MUTED}">{escape(ROLE_NOTE.upper())} · {escape(year)}</text>',
        # Big brush greeting
        f'<text class="u"{at(0.08)} x="74" y="140" font-family="{BRUSH}" font-size="78" '
        f'fill="{CANVAS_INK}">{escape(GREETING)}</text>',
        # Secondary handwritten name + tagline with highlighter swipe + wavy ink underline
        highlighter_swipe(230, 175, 298, 22, YELLOW, angle=-0.8, opacity=0.40 if THEME == "light" else 0.25, delay=0.34),
        f'<text class="u"{at(0.18)} x="80" y="196" font-family="{HAND}" font-size="22" '
        f'fill="{CANVAS_MUTED}">{escape(FULL_NAME)} — </text>',
        f'<text class="u"{at(0.24)} x="236" y="197" font-family="{SCRIPT}" font-size="31" font-weight="600" '
        f'fill="{CANVAS_ACCENT}">{escape(TAGLINE)}</text>',
        wavy_underline(234, 520, 207, CANVAS_ACCENT, sw=2.1, amp=1.9, freq=0.18, seed=1, delay=0.40),
        # Die-cut mini stat note on transparent canvas (no box)
        f'<text class="i"{at(0.42)} x="82" y="238" font-family="{HAND}" font-size="15.5" fill="{CANVAS_MUTED}">'
        f'currently {total:,} contributions in {escape(year)} · {streak}-day streak</text>',
        # Die-cut portrait sticker on the right (real alpha-dilated vinyl rim!)
        f'<g transform="translate(626 22) rotate(3.2)">',
        f'<g class="pop"{at(0.18)}><g class="bob"{at(0.95)}>',
        f'<image href="{img_data_uri("portrait-sticker.png")}" width="210" height="206" filter="url(#hdr-sh-sm)"/>',
        "</g></g></g>",
        # Tiny handwritten side note cleanly below the sticker (never touching the sigh puff)
        f'<g transform="translate(668 250) rotate(-3)">',
        f'<text class="i"{at(0.55)} x="0" y="0" font-family="{HAND}" font-size="13.5" fill="{CANVAS_MUTED}">*compiling...*</text>',
        "</g>",
    ]
    label = f"{GREETING} {FULL_NAME}, {TAGLINE}. {ROLE_NOTE}. {total:,} contributions, {streak}-day streak."
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- section 1b: clickable postage / tape link stamps -----------------------
def stamp_svg(text, style_key):
    """Small hand-cut postage/label stamp used as a clickable link in README."""
    pad_x = 16
    txt_w = len(text) * 7.1
    w = max(92, round(txt_w + pad_x * 2 + 16))
    h = 34
    fills = {
        "butter": (PAPER_BUTTER, INK, YELLOW_DEEP),
        "coral": ("#F9E6DE", INK, CORAL_DEEP),
        "sage": ("#E7EDE2", INK, SAGE_DEEP),
        "blue": ("#E6EEF5", INK, BLUE),
        "paper": (PAPER, INK, MUTED),
    }
    bg, fg, acc = fills.get(style_key, fills["paper"])
    b = [
        f'<defs><filter id="st-sh" x="-12%" y="-18%" width="124%" height="146%">'
        f'<feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="{SHADOW_COL}" flood-opacity="{0.18 if THEME == "light" else 0.44}"/>'
        f"</filter></defs>",
        f'<rect x="3" y="3" width="{w - 6}" height="{h - 6}" rx="4" fill="{bg}" '
        f'stroke="{INK}" stroke-opacity="0.24" stroke-width="1.1" stroke-dasharray="3 2.5" filter="url(#st-sh)"/>',
        f'<text x="{w / 2 - 7:.1f}" y="21.5" text-anchor="middle" font-family="{MONO}" '
        f'font-size="11.5" fill="{fg}">{escape(text)}</text>',
        # Crisp drawn diagonal arrow (no unicode/emoji variance)
        f'<path d="M{w - 20:.1f},20.5 L{w - 13.5:.1f},14 M{w - 18.5:.1f},14 L{w - 13.5:.1f},14 L{w - 13.5:.1f},19" '
        f'fill="none" stroke="{acc}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
    ]
    return svg(w, h, "".join(b), ["mono"], text)


# ---- section 2: torn-paper field note + die-cut tool stickers ---------------
def about_svg(data):
    h = 398
    note_x, note_y, note_w, note_h = 54, 84, 772, 186
    paper_path = torn_rect_path(note_x, note_y, note_w, note_h, seed=19, edges="all", amp=4.6, step=16)

    # Ruled notebook lines inside the torn paper
    rules = "".join(
        f'<line x1="{note_x + 22}" y1="{note_y + 48 + i * 28}" x2="{note_x + note_w - 22}" y2="{note_y + 48 + i * 28}" '
        f'stroke="{RULE}" stroke-width="1.1"/>'
        for i in range(5)
    )
    # Soft red-coral margin line
    margin = (
        f'<line x1="{note_x + 54}" y1="{note_y + 10}" x2="{note_x + 54}" y2="{note_y + note_h - 10}" '
        f'stroke="{CORAL}" stroke-opacity="0.30" stroke-width="1.3"/>'
    )

    # Handwritten bio copy with highlighter swipes
    tx = note_x + 70
    line_ys = [note_y + 44 + i * 28 for i in range(5)]
    bio_svg = []
    # Highlight swipes behind key phrases
    bio_svg.append(highlighter_swipe(tx + 96, line_ys[0] - 15, 224, 21, SAGE, angle=-0.5, opacity=0.28, delay=0.22))
    bio_svg.append(highlighter_swipe(tx + 85, line_ys[1] - 15, 170, 21, CORAL, angle=0.4, opacity=0.24, delay=0.30))
    bio_svg.append(highlighter_swipe(tx + 324, line_ys[2] - 15, 86, 21, YELLOW, angle=-0.7, opacity=0.44, delay=0.38))

    plain_lines = [
        f'i\'m phat — a <tspan fill="{SAGE_DEEP}">software engineering student</tspan> at uit in ho chi minh city,',
        f'researching <tspan fill="{CORAL_DEEP}">ai / computer vision</tspan> &amp; building reliable backend systems.',
        f'most good ideas (and worst bugs) happen <tspan fill="{INK}">late at night</tspan> —',
        'between cloud log transformers, drone vlm pipelines, and .net services.',
        'always tinkering with tiny tools, ui details, and too much iced coffee.',
    ]
    for i, markup in enumerate(plain_lines):
        bio_svg.append(
            f'<text class="i"{at(0.16 + i * 0.05)} x="{tx}" y="{line_ys[i]}" '
            f'font-family="{HAND}" font-size="18.2" fill="{INK}">{markup}</text>'
        )

    # Stamp note on bottom-right edge of the torn parchment
    stamp_note = (
        f'<g transform="translate({note_x + note_w - 142} {note_y + note_h - 32}) rotate(-5)">'
        f'<rect width="108" height="22" rx="3" fill="none" stroke="{CORAL_DEEP}" stroke-opacity="0.58" '
        f'stroke-width="1.2" stroke-dasharray="3 2"/>'
        f'<text x="54" y="14.5" text-anchor="middle" font-family="{MONO}" font-size="9.5" '
        f'letter-spacing="0.8" fill="{CORAL_DEEP}" opacity="0.88">EST. 2024 · UIT</text>'
        f"</g>"
    )

    # Die-cut vinyl tool stickers below the torn paper
    sticker_els = []
    for row_i, row in enumerate(TOOL_STICKERS):
        widths = [round(36 + len(label) * 7.4 + 14) for _, label, _ in row]
        gap = 12
        total_w = sum(widths) + gap * (len(row) - 1)
        cur_x = (W - total_w) / 2
        row_y = 308 + row_i * 46
        rng = random.Random(42 + row_i * 13)
        for j, (key, label, accent) in enumerate(row):
            sw = widths[j]
            sh = 34
            ang = rng.uniform(-2.4, 2.4)
            cx = cur_x + sw / 2
            cy = row_y + sh / 2
            delay = 0.25 + (row_i * 6 + j) * 0.03
            sticker_els.append(
                f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({ang:.1f})">'
                f'<g class="pop"{at(delay)}>'
                f'<rect x="{-sw / 2:.1f}" y="{-sh / 2:.1f}" width="{sw}" height="{sh}" rx="17" '
                f'fill="{PAPER}" stroke="{PAPER}" stroke-width="4" filter="url(#abt-sh-sm)"/>'
                f'<rect x="{-sw / 2:.1f}" y="{-sh / 2:.1f}" width="{sw}" height="{sh}" rx="17" '
                f'fill="{PAPER}" stroke="{INK}" stroke-opacity="0.16" stroke-width="1"/>'
                f'<g transform="translate({-sw / 2 + 10:.1f} -8)">{tool_icon(key)}</g>'
                f'<text x="{-sw / 2 + 32:.1f}" y="4.5" font-family="{MONO}" font-size="11.2" fill="{INK}">{escape(label)}</text>'
                f"</g></g>"
            )
            cur_x += sw + gap

    agy_grad = (
        '<linearGradient id="agy-grad" x1="15%" y1="10%" x2="85%" y2="90%">'
        '<stop offset="0%" stop-color="#34A853"/>'
        '<stop offset="28%" stop-color="#FBBC04"/>'
        '<stop offset="52%" stop-color="#EA4335"/>'
        '<stop offset="82%" stop-color="#2B7DE9"/>'
        "</linearGradient>"
    )
    b = [
        f"<defs>{shadow_defs('abt')}{agy_grad}<clipPath id='note-clip'><path d='{paper_path}'/></clipPath></defs>",
        # Subtle halftone dots peeking out behind top-right and bottom-left of note
        f'<g class="i"{at(0.06)}>',
        halftone_cluster(812, 110, rings=4, max_r=52),
        halftone_cluster(64, 268, rings=4, max_r=46),
        "</g>",
        # Handwritten section label on transparent canvas (generous clearance above tape)
        f'<text class="u"{at(0.04)} x="62" y="38" font-family="{BRUSH}" font-size="30" fill="{CANVAS_INK}">a little field note</text>',
        f'<path class="draw"{at(0.16)} pathLength="1" d="M300,32 C318,32 322,48 316,66" fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.8" stroke-linecap="round"/>',
        f'<path class="draw"{at(0.24)} pathLength="1" d="M310,60 L316,68 L323,61" fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
        # Torn parchment sheet
        f'<g class="u"{at(0.08)}>',
        f'<path d="{paper_path}" fill="{PAPER}" filter="url(#abt-sh)"/>',
        f'<g clip-path="url(#note-clip)">{rules}{margin}{paper_specks(note_x, note_y, note_w, note_h, seed=31, count=64)}</g>',
        f'<path d="{paper_path}" fill="none" stroke="{PAPER_EDGE}" stroke-width="0.9"/>',
        "".join(bio_svg),
        stamp_note,
        # Washi tape strips holding the torn sheet down
        washi_tape(note_x - 10, note_y - 10, 86, 20, -20, SAGE, seed=101, striped=True),
        washi_tape(note_x + note_w - 72, note_y - 9, 86, 20, 18, YELLOW, seed=202, striped=True),
        "</g>",
        # Small label above stickers
        f'<text class="i"{at(0.24)} x="{W / 2}" y="297" text-anchor="middle" font-family="{HAND}" font-size="16" fill="{CANVAS_MUTED}">tools &amp; stack i reach for</text>',
        "".join(sticker_els),
    ]
    label = "A little field note: Software engineering student at UIT in Ho Chi Minh City, researching AI/computer vision and building backend systems. Tools: Python, PyTorch, TypeScript, JavaScript, Swift, C#/.NET, Antigravity, Claude, Docker, PostgreSQL, Redis, RabbitMQ."
    return svg(W, h, "".join(b), ["mansalva", "indie", "mono"], label)


# ---- section 3: pinned project scraps / polaroids ---------------------------
def _doodle_logtrans():
    """Chalkboard terminal window with hand-drawn log waveform + anomaly spike."""
    bars = []
    heights = [12, 18, 10, 22, 15, 19, 11, 26, 16, 14, 58, 24, 15, 20, 12, 18, 14, 16]
    for i, bh in enumerate(heights):
        bx = 16 + i * 11.4
        col = YELLOW if i == 10 else "#7F8B78" if i % 3 == 0 else "#C9C0AE"
        op = "1" if i == 10 else "0.62"
        bars.append(f'<rect x="{bx:.1f}" y="{94 - bh}" width="6.2" height="{bh}" rx="1.8" fill="{col}" opacity="{op}"/>')
    return (
        f'<rect x="0" y="0" width="228" height="114" rx="4" fill="{CHALK_BG}"/>'
        f'<text x="12" y="18" font-family="{MONO}" font-size="9" fill="#BFB6A5">HDFS · 500k logs</text>'
        f'<circle cx="204" cy="14" r="3" fill="{CORAL}"/>'
        f'<circle cx="214" cy="14" r="3" fill="{YELLOW}"/>'
        # Self-attention arcs
        f'<path d="M40,56 Q86,20 132,34" fill="none" stroke="#82B6E3" stroke-width="1.2" stroke-dasharray="3 2.5" opacity="0.75"/>'
        f'<path d="M74,60 Q104,28 132,34" fill="none" stroke="{YELLOW}" stroke-width="1.1" opacity="0.6"/>'
        + "".join(bars)
        + f'<line x1="12" y1="95" x2="216" y2="95" stroke="#5B5349" stroke-width="1"/>'
        + sketch_circle(133, 39, 16, 13, CORAL, sw=2.0, seed=7, delay=0.75)
        + f'<text x="155" y="34" font-family="{HAND}" font-size="11.5" fill="{YELLOW}">spike!</text>'
    )


def _doodle_uav():
    """Sage blueprint window with sketched drone + dashed bounding box 'drone 0.98'."""
    grid = "".join(
        f'<line x1="{gx}" y1="0" x2="{gx}" y2="122" stroke="#8A9A7B" stroke-opacity="0.16" stroke-width="0.9"/>'
        for gx in range(20, 240, 22)
    ) + "".join(
        f'<line x1="0" y1="{gy}" x2="246" y2="{gy}" stroke="#8A9A7B" stroke-opacity="0.16" stroke-width="0.9"/>'
        for gy in range(20, 122, 22)
    )
    return (
        f'<rect x="0" y="0" width="246" height="122" rx="4" fill="{SAGE_WASH}"/>'
        + grid
        # Ground horizon & tiny tree/road hint
        + f'<path d="M6,102 Q70,96 130,104 T240,98" fill="none" stroke="#6E8460" stroke-opacity="0.45" stroke-width="1.3"/>'
        # Sketched quadcopter drone
        + '<g transform="translate(123 62) rotate(-5)">'
        + f'<line x1="-42" y1="-10" x2="42" y2="10" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
        + f'<line x1="-40" y1="12" x2="40" y2="-12" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
        # Rotors (spinning oval hints)
        + f'<ellipse cx="-41" cy="-12" rx="18" ry="4.5" fill="{INK}" fill-opacity="0.10" stroke="{INK}" stroke-width="1.5"/>'
        + f'<ellipse cx="41" cy="11" rx="18" ry="4.5" fill="{INK}" fill-opacity="0.10" stroke="{INK}" stroke-width="1.5"/>'
        + f'<ellipse cx="-39" cy="12" rx="15" ry="3.8" fill="{INK}" fill-opacity="0.08" stroke="{INK}" stroke-width="1.3"/>'
        + f'<ellipse cx="39" cy="-13" rx="15" ry="3.8" fill="{INK}" fill-opacity="0.08" stroke="{INK}" stroke-width="1.3"/>'
        # Body capsule & camera eye
        + f'<rect x="-15" y="-8" width="30" height="16" rx="7" fill="{PAPER}" stroke="{INK}" stroke-width="2.2"/>'
        + f'<circle cx="0" cy="1" r="4" fill="{BLUE}"/>'
        + f'<circle cx="-1.2" cy="-0.2" r="1.3" fill="#FAF8F2"/>'
        + "</g>"
        # Hand-drawn dashed bounding box + corner brackets + label tag
        + f'<g class="bbox"{at(1.2)}>'
        + f'<rect x="52" y="26" width="142" height="72" rx="3" fill="none" stroke="{CORAL_DEEP}" stroke-width="1.6" stroke-dasharray="5 3.5"/>'
        + f'<path d="M52,38 L52,26 L64,26 M182,26 L194,26 L194,38 M52,86 L52,98 L64,98 M182,98 L194,98 L194,86" fill="none" stroke="{CORAL_DEEP}" stroke-width="2.8" stroke-linecap="round"/>'
        + f'<rect x="52" y="8" width="76" height="18" rx="3" fill="{CORAL_DEEP}"/>'
        + f'<text x="90" y="20.5" text-anchor="middle" font-family="{MONO}" font-size="10.2" fill="#FAF8F2">drone 0.98</text>'
        + "</g>"
        + f'<rect x="6" y="102" width="136" height="15" rx="3" fill="{SAGE_WASH}" fill-opacity="0.88"/>'
        + f'<text x="10" y="113" font-family="{MONO}" font-size="8.6" fill="{SAGE_DEEP}">Qwen · Gemma · InternVL</text>'
    )


def _doodle_smartedu():
    """Blueprint window with sketched 7-microservice YARP + RabbitMQ + Redis diagram."""
    svcs = [(142, 16, "course"), (142, 39, "auth"), (142, 62, "pay"), (142, 85, "+4 svcs")]
    lines = "".join(
        f'<path d="M68,54 C102,54 106,{sy + 9} 140,{sy + 9}" fill="none" stroke="{BLUE}" stroke-width="1.35" stroke-opacity="0.72"/>'
        for _, sy, _ in svcs
    )
    boxes = "".join(
        f'<rect x="{sx}" y="{sy}" width="72" height="18" rx="4" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>'
        f'<text x="{sx + 36}" y="{sy + 12.2}" text-anchor="middle" font-family="{MONO}" font-size="8.8" fill="{INK}">{lbl}</text>'
        for sx, sy, lbl in svcs
    )
    return (
        f'<rect x="0" y="0" width="228" height="114" rx="4" fill="{BLUE_WASH}"/>'
        # Dashed docker container frame around services
        f'<rect x="132" y="8" width="88" height="101" rx="6" fill="none" stroke="{BLUE}" stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="4 3"/>'
        + lines
        # YARP gateway box
        + f'<rect x="12" y="33" width="56" height="42" rx="5" fill="{PAPER_BUTTER}" stroke="{INK}" stroke-width="1.5"/>'
        + f'<text x="40" y="51" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{INK}">YARP</text>'
        + f'<text x="40" y="65" text-anchor="middle" font-family="{HAND}" font-size="10.5" fill="{MUTED}">gateway</text>'
        # RabbitMQ & Redis mini tags
        + f'<rect x="16" y="84" width="50" height="18" rx="4" fill="#F8E2D8" stroke="{CORAL_DEEP}" stroke-width="1"/>'
        + f'<text x="41" y="96.2" text-anchor="middle" font-family="{MONO}" font-size="8.2" fill="{CORAL_DEEP}">MQ</text>'
        + f'<rect x="74" y="84" width="48" height="18" rx="4" fill="#EFE8D4" stroke="{YELLOW_DEEP}" stroke-width="1"/>'
        + f'<text x="98" y="96.2" text-anchor="middle" font-family="{MONO}" font-size="8.2" fill="{YELLOW_DEEP}">Redis</text>'
        + f'<path d="M68,93 L74,93 M42,74 L42,84" fill="none" stroke="{MUTED}" stroke-width="1.1"/>'
        + boxes
        + f'<text x="16" y="18" font-family="{MONO}" font-size="8.8" fill="{BLUE}">docker compose</text>'
    )


def projects_svg(data):
    h = 412
    systems_n = data.get("systems") or 5

    # Card 1: LogTransAD polaroid (left, tilted -2.4 deg, sage pushpin)
    p1 = (
        f'<g transform="translate(26 94) rotate(-2.2)">'
        f'<g class="pop"{at(0.10)}><g class="drift"{at(1.1)}>'
        f'<rect width="256" height="270" rx="4" fill="#FFFDF8" stroke="{PAPER_EDGE}" stroke-width="1" filter="url(#prj-sh)"/>'
        f'<g transform="translate(14 14)">{_doodle_logtrans()}</g>'
        f'<g transform="translate(146 138) rotate(3)">'
        f'<rect width="98" height="20" rx="3" fill="{YELLOW}" fill-opacity="0.88"/>'
        f'<text x="49" y="13.5" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{INK}">IEEE ISWTA 2026</text>'
        f"</g>"
        f'<text x="15" y="160" font-family="{SCRIPT}" font-size="25" font-weight="600" fill="{INK}">LogTransAD</text>'
        f'<text x="15" y="184" font-family="{HAND}" font-size="13.4" fill="{MUTED}">transformer log anomaly detection</text>'
        f'<text x="15" y="203" font-family="{HAND}" font-size="13.4" fill="{MUTED}">for cloud logs (Drain + TLS + ATK)</text>'
        f'<line x1="15" y1="220" x2="241" y2="220" stroke="{RULE}" stroke-width="1.1"/>'
        f'<text x="15" y="244" font-family="{MONO}" font-size="11.5" fill="{BLUE}">0.804 F1 · 0.995 recall</text>'
        + pushpin(128, 2, SAGE)
        + "</g></g></g>"
    )

    # Card 2: Multi-VLM UAV Auto-Labeling (center hero, slightly raised, butter cardstock + crossed washi)
    p2 = (
        f'<g transform="translate(302 72) rotate(1.2)">'
        f'<g class="pop"{at(0.18)}><g class="drift"{at(1.7)}>'
        f'<rect width="276" height="284" rx="4" fill="{PAPER_BUTTER}" stroke="{PAPER_EDGE}" stroke-width="1" filter="url(#prj-sh)"/>'
        f'<g transform="translate(15 15)">{_doodle_uav()}</g>'
        f'<text x="16" y="166" font-family="{SCRIPT}" font-size="22.8" font-weight="600" fill="{INK}">Multi-VLM UAV Auto-Labeling</text>'
        f'<text x="16" y="191" font-family="{HAND}" font-size="13.5" fill="{MUTED}">3-model 4-bit ensemble + judge router</text>'
        f'<text x="16" y="210" font-family="{HAND}" font-size="13.5" fill="{MUTED}">on Slurm HPC · DOTA &amp; VisDrone</text>'
        f'<line x1="16" y1="229" x2="260" y2="229" stroke="#E0D8B6" stroke-width="1.1"/>'
        f'<text x="16" y="254" font-family="{MONO}" font-size="11.5" fill="{SAGE_DEEP}">4-bit NF4 · Slurm HPC</text>'
        f'<text x="260" y="254" text-anchor="end" font-family="{HAND}" font-size="13.5" fill="{CORAL_DEEP}">active</text>'
        + washi_tape(-16, 12, 66, 17, -34, CORAL, seed=303)
        + washi_tape(220, -2, 66, 17, 26, SAGE, seed=404)
        + "</g></g></g>"
    )

    # Card 3: SmartEdu Microservices (right, tilted -1.8 deg, torn bottom ticket + paperclip)
    t_path = torn_rect_path(0, 0, 256, 268, seed=55, edges="bottom", amp=3.5, step=14)
    p3 = (
        f'<g transform="translate(598 100) rotate(-1.8)">'
        f'<g class="pop"{at(0.26)}><g class="drift"{at(2.3)}>'
        f'<path d="{t_path}" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1" filter="url(#prj-sh)"/>'
        f'<g transform="translate(14 14)">{_doodle_smartedu()}</g>'
        f'<g transform="translate(194 141) rotate(-3)">'
        f'<rect width="46" height="19" rx="3" fill="{BLUE_WASH}" stroke="{BLUE}" stroke-opacity="0.45" stroke-width="1"/>'
        f'<text x="23" y="13" text-anchor="middle" font-family="{MONO}" font-size="9" fill="{BLUE}">SE361</text>'
        f"</g>"
        f'<text x="15" y="160" font-family="{SCRIPT}" font-size="24" font-weight="600" fill="{INK}">SmartEdu Backend</text>'
        f'<text x="15" y="184" font-family="{HAND}" font-size="13.4" fill="{MUTED}">7 C# ASP.NET Core microservices</text>'
        f'<text x="15" y="203" font-family="{HAND}" font-size="13.4" fill="{MUTED}">with YARP, RabbitMQ, Redis, Docker</text>'
        f'<line x1="15" y1="220" x2="241" y2="220" stroke="{RULE}" stroke-width="1.1"/>'
        f'<text x="15" y="244" font-family="{MONO}" font-size="11.5" fill="{CORAL_DEEP}">7 services · .NET</text>'
        + paperclip(28, -14, angle=-12)
        + "</g></g></g>"
    )

    b = [
        f"<defs>{shadow_defs('prj')}</defs>",
        f'<g class="i"{at(0.08)}>',
        halftone_cluster(824, 326, rings=4, max_r=48),
        "</g>",
        f'<text class="u"{at(0.06)} x="48" y="38" font-family="{BRUSH}" font-size="30" fill="{CANVAS_INK}">pinned scraps &amp; papers</text>',
        f'<text class="i"{at(0.22)} x="372" y="36" font-family="{HAND}" font-size="16" fill="{CANVAS_MUTED}">(3 highlights from the desk · {systems_n} public systems)</text>',
        p1,
        p2,
        p3,
    ]
    label = (
        "Pinned projects: LogTransAD (IEEE ISWTA 2026, 0.804 F1, 0.995 recall), "
        "Multi-VLM UAV Auto-Labeling (3-model 4-bit ensemble on Slurm HPC), "
        "SmartEdu Microservices (7 C# ASP.NET Core services with YARP, RabbitMQ, Redis, Docker)."
    )
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- section 4: hand-drawn dot-grid lab & habit notebook --------------------
def _dot_grid_pattern(pid):
    return (
        f'<pattern id="{pid}" width="18" height="18" patternUnits="userSpaceOnUse">'
        f'<circle cx="9" cy="9" r="1.05" fill="{DOT}" fill-opacity="0.78"/>'
        f"</pattern>"
    )


def _smooth_curve(pts):
    """Catmull-Rom-like quadratic/cubic path giving a soft fountain-pen stroke."""
    if len(pts) < 2:
        return ""
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        mx = (x0 + x1) / 2
        d.append(f"C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
    return " ".join(d)


def notebook_svg(data):
    """Dot-grid lab notebook rendering 100% live data from contributions.json."""
    h = 622
    sx, sy, sw, sh = 38, 70, 804, 520
    sheet_path = torn_rect_path(sx, sy, sw, sh, seed=88, edges="bottom,right", amp=4.0, step=16)

    days = data.get("days") or []
    ref = datetime.date.fromisoformat(days[-1]["date"]) if days else datetime.date.today()
    year = ref.year
    ym = ref.strftime("%Y-%m")
    mname = ref.strftime("%B")
    mshort = ref.strftime("%b")
    ndays = calendar.monthrange(ref.year, ref.month)[1]

    stats = data.get("stats") or {}
    total = year_total(data)
    streak = stats.get("current_streak", 0)
    active_days = stats.get("active_days")
    if active_days is None:
        active_days = sum(1 for d in days if d["date"][:4] == str(year) and (d.get("count") or 0) > 0)
    best_day = stats.get("best_day") or {}
    tz_off = data.get("tz_offset", 7)
    tzs = f"UTC{'+' if tz_off >= 0 else '-'}{abs(tz_off)}"

    updated_raw = (data.get("updated") or "").strip()
    upd_note = f"updated · {tzs}"
    if updated_raw:
        try:
            utc_dt = datetime.datetime.strptime(updated_raw.replace(" UTC", ""), "%Y-%m-%d %H:%M")
            local_dt = utc_dt + datetime.timedelta(hours=tz_off)
            upd_note = f"updated {local_dt:%b %d, %H:%M} {tzs}"
        except ValueError:
            pass

    # --- Top-left: 12-month hand-drawn journey ---
    mcounts = [0] * ref.month
    for d in days:
        if d["date"][:4] == str(year):
            idx = int(d["date"][5:7]) - 1
            if 0 <= idx < ref.month:
                mcounts[idx] += d.get("count") or 0
    max_m = max(mcounts) if mcounts else 0
    # Highlight the latest tied peak month so Dec/current month stays legible
    peak_i = max((i for i, c in enumerate(mcounts) if c == max_m), default=-1) if max_m > 0 else -1

    mx0, mw = sx + 48, 396
    my_base, m_plot_h = sy + 212, 102
    slot = mw / 12
    rng = random.Random(1206)

    month_els = []
    curve_pts = []
    for i in range(12):
        cx = mx0 + i * slot + slot / 2
        lbl_col = BLUE if i == ref.month - 1 else MUTED
        lbl_op = ' opacity="0.38"' if i >= ref.month else ""
        month_els.append(
            f'<text x="{cx:.1f}" y="{my_base + 19}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="10.5" fill="{lbl_col}"{lbl_op}>{"JFMAMJJASOND"[i]}</text>'
        )
        if i >= ref.month:
            continue
        c = mcounts[i]
        if c == 0:
            month_els.append(f'<circle cx="{cx:.1f}" cy="{my_base - 2}" r="2.2" fill="{EMPTY}"/>')
            curve_pts.append((cx, my_base - 2.0))
        else:
            bh = max(6.0, c / (max_m or 1) * (m_plot_h - 8))
            bw = slot * 0.56
            fill = BLUE if i == ref.month - 1 else CORAL if i == peak_i else YELLOW
            tilt = rng.uniform(-1.8, 1.8)
            month_els.append(
                f'<g transform="translate({cx:.1f} {my_base}) rotate({tilt:.1f})">'
                f'<rect class="b"{at(0.18 + i * 0.025)} x="{-bw / 2:.1f}" y="{-bh:.1f}" width="{bw:.1f}" '
                f'height="{bh:.1f}" rx="3" fill="{fill}" fill-opacity="0.72">'
                f'<title>{c:,} in {datetime.date(year, i + 1, 1):%B}</title></rect></g>'
            )
            curve_pts.append((cx, my_base - bh + rng.uniform(-1.5, 1.5)))

    month_curve = ""
    if len(curve_pts) >= 2:
        month_curve = (
            f'<path class="draw"{at(0.42)} pathLength="1" d="{_smooth_curve(curve_pts)}" '
            f'fill="none" stroke="{INK}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        for px, py in curve_pts:
            month_curve += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.4" fill="{INK}"/>'
    elif len(curve_pts) == 1:
        px, py = curve_pts[0]
        month_curve = f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="{INK}"/>'

    # Red-pen hand-drawn loop around peak month + best day callout
    peak_note = ""
    if peak_i >= 0:
        px, py = curve_pts[peak_i]
        pm_name = datetime.date(year, peak_i + 1, 1).strftime("%b")
        peak_note += sketch_circle(px, py + 2, 16, 14, CORAL_DEEP, sw=2.0, seed=11, delay=0.68)
        lbl_x = min(mx0 + mw - 14, max(mx0 + 52, px - 58))
        peak_note += (
            f'<text class="i"{at(0.72)} x="{lbl_x:.1f}" y="{my_base - m_plot_h - 6}" text-anchor="middle" '
            f'font-family="{HAND}" font-size="13.5" fill="{CORAL_DEEP}">peak {pm_name.lower()} ({max_m:,})</text>'
        )

    best_day_note = ""
    if best_day.get("date") and best_day.get("count"):
        try:
            bd = datetime.date.fromisoformat(best_day["date"])
            bd_txt = f"best day: {bd:%b %d} ({best_day['count']:,}!)"
        except ValueError:
            bd_txt = f"best day: {best_day['date']} ({best_day['count']:,}!)"
        best_day_note = (
            f'<g transform="translate({mx0} {my_base + 42})"><g class="i"{at(0.78)}>'
            f'<path d="M0,-4 L10,-4 M6,-8 L11,-4 L6,0" fill="none" stroke="{CORAL_DEEP}" stroke-width="1.5" stroke-linecap="round"/>'
            f'<text x="16" y="0" font-family="{HAND}" font-size="14.5" fill="{CORAL_DEEP}">{escape(bd_txt)}</text>'
            f"</g></g>"
        )

    # --- Top-right: this month daily sketched tally bars ---
    rx, rw = sx + 482, 282
    mdays = {d["date"]: d.get("count") or 0 for d in days if d["date"].startswith(ym)}
    m_total = sum(mdays.values())
    tz = datetime.timezone(datetime.timedelta(hours=tz_off))
    ev_map = {"commit": "commits", "pr": "pull_requests", "review": "reviews", "issue": "issues", "repo": "repos", "other": "other"}
    ym_events = [e for e in (data.get("month_events") or []) if _local_date(e[0], tz).startswith(ym)]
    m_cfg = data.get("month") or {}
    raw_counts = dict(m_cfg["counts"]) if m_cfg.get("month") == ym else None
    if raw_counts is not None:
        known = sum(raw_counts.get(k, 0) for k in ("commits", "pull_requests", "reviews", "issues", "repos"))
        raw_counts["other"] = max(0, m_total - known)
        leg_counts = raw_counts
    else:
        by_t = type_counts({**data, "month_events": ym_events}, ym, m_total)
        leg_counts = {ev_map[k]: v for k, v in by_t.items() if k in ev_map}

    ev_by_day = {}
    for stamp, kind in ym_events:
        ds = _local_date(stamp, tz)
        fk = ev_map.get(kind, "other")
        ev_by_day.setdefault(ds, {})[fk] = ev_by_day.get(ds, {}).get(fk, 0) + 1

    kind_cols = {
        "commits": BLUE,
        "pull_requests": SAGE_DEEP,
        "reviews": YELLOW,
        "issues": CORAL,
        "repos": MUTED,
        "other": EMPTY,
    }
    dslot = rw / ndays
    dw = max(2.8, dslot * 0.68)
    d_peak = max(list(mdays.values()) + [1])
    day_bars = []
    for i in range(ndays):
        ds = f"{ym}-{i + 1:02d}"
        dx = rx + i * dslot + (dslot - dw) / 2
        c = mdays.get(ds, 0)
        if c == 0:
            op = ' opacity="0.35"' if ds not in mdays else ""
            day_bars.append(f'<rect x="{dx:.1f}" y="{my_base - 2.5}" width="{dw:.1f}" height="2.5" rx="1.2" fill="{EMPTY}"{op}/>')
            continue
        col_h = max(5.0, c / d_peak * (m_plot_h - 14))
        dm = dict(ev_by_day.get(ds) or {})
        ds_sum = sum(dm.values())
        if ds_sum == 0:
            dm = {"other": c}
            ds_sum = c
        elif ds_sum < c:
            dm["other"] = dm.get("other", 0) + (c - ds_sum)
            ds_sum = c
        cur_y = float(my_base)
        segs = []
        for fk in ("commits", "pull_requests", "reviews", "issues", "repos", "other"):
            sc = dm.get(fk, 0)
            if sc <= 0:
                continue
            sh_i = sc / ds_sum * col_h
            segs.append(
                f'<rect x="{dx:.1f}" y="{cur_y - sh_i:.1f}" width="{dw:.1f}" height="{max(1.2, sh_i):.1f}" rx="1.1" fill="{kind_cols[fk]}"/>'
            )
            cur_y -= sh_i
        day_bars.append(f'<g class="b"{at(0.24 + i * 0.012)}>{"".join(segs)}<title>{c} on {ds}</title></g>')

    day_ticks = "".join(
        f'<text x="{rx + (d - 1) * dslot + dslot / 2:.1f}" y="{my_base + 19}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="9.5" fill="{MUTED}">{d}</text>'
        for d in range(1, ndays + 1, 5)
    )
    monthly_list = {x["month"]: x["count"] for x in (stats.get("monthly") or [])}
    prev_ym = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    prev_name = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%b")
    prev_tot = monthly_list.get(prev_ym)
    parts_txt = []
    for k, lbl in (("commits", "commits"), ("pull_requests", "PRs"), ("issues", "issues"), ("reviews", "reviews")):
        val = leg_counts.get(k, 0)
        if val > 0:
            parts_txt.append(f"{val:,} {lbl}")
    month_summary = " · ".join(parts_txt) if parts_txt else f"quiet month in {mname.lower()} so far"
    prev_note = f"  (vs {prev_tot:,} in {prev_name})" if prev_tot is not None else ""

    # --- Bottom-left: 24h clock ruler with highlighter swipe ---
    hours = list(data.get("hours") or [])
    if sum(hours) == 0 and data.get("week_hours"):
        hours = [sum(row[hr] for row in data["week_hours"]) for hr in range(24)]
    if len(hours) < 24:
        hours = (hours + [0] * 24)[:24]
    total_hr = sum(hours)
    part = busiest_part({"hours": hours}) if total_hr > 0 else "late nights"

    grid, _, _ = week_grid(data) if (data.get("week_hours") or days) else ([[0] * 24 for _ in range(7)], "", "")
    bwd, bhr = max(((wd, hr) for wd in range(7) for hr in range(24)), key=lambda wh: grid[wh[0]][wh[1]])

    hx0, hw = sx + 48, 396
    h_base, h_plot_h = sy + 422, 68
    h_slot = hw / 24

    # Highlighter swipe covering busiest contiguous part of day (columns 6am -> 6am)
    part_cols = sorted((hr - 6) % 24 for hr in PARTS[part])
    c0, c1 = _contiguous_run(part_cols)
    hi_x = hx0 + c0 * h_slot - 2
    hi_w = (c1 - c0 + 1) * h_slot + 4
    hi_swipe = ""
    if total_hr > 0:
        hi_swipe = (
            highlighter_swipe(hi_x, h_base - h_plot_h - 6, hi_w, h_plot_h + 12, YELLOW, angle=-0.4, opacity=0.40, delay=0.55)
            + f'<text class="i"{at(0.68)} x="{hi_x + hi_w / 2:.1f}" y="{h_base - h_plot_h - 12}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{YELLOW_DEEP}">{escape(part.upper())}</text>'
        )

    # Sketchy vertical ink needles with tiny ink beads showing each hour's activity
    max_hr = max(hours) or 1
    hr_marks = []
    for col in range(24):
        hr = (col + 6) % 24
        cnt = hours[hr]
        cx = hx0 + col * h_slot + h_slot / 2
        if cnt == 0:
            hr_marks.append(f'<circle cx="{cx:.1f}" cy="{h_base - 2}" r="1.4" fill="{EMPTY}"/>')
            continue
        lh = max(5.0, cnt / max_hr * (h_plot_h - 6))
        is_part = hr in PARTS[part]
        stroke_c = BLUE if is_part else INK
        stroke_op = "0.95" if is_part else "0.52"
        hr_marks.append(
            f'<g class="b"{at(0.32 + col * 0.015)}>'
            f'<line x1="{cx:.1f}" y1="{h_base}" x2="{cx:.1f}" y2="{h_base - lh:.1f}" '
            f'stroke="{stroke_c}" stroke-opacity="{stroke_op}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<circle cx="{cx:.1f}" cy="{h_base - lh:.1f}" r="2.6" fill="{CORAL_DEEP if hr == bhr else stroke_c}"/>'
            f'<title>{cnt:,} at {hour_label(hr)}</title></g>'
        )

    ruler_ticks = "".join(
        f'<line x1="{hx0 + idx * h_slot:.1f}" y1="{h_base}" x2="{hx0 + idx * h_slot:.1f}" y2="{h_base + 5}" stroke="{INK}" stroke-width="1.2"/>'
        f'<text x="{hx0 + idx * h_slot:.1f}" y="{h_base + 19}" text-anchor="{anch}" font-family="{MONO}" font-size="10" fill="{MUTED}">{lbl}</text>'
        for idx, lbl, anch in ((0, "6am", "start"), (6, "noon", "middle"), (12, "6pm", "middle"), (18, "midnight", "middle"), (24, "6am", "end"))
    )
    if total_hr > 0:
        awake_note = f"mostly {part} · peak {WEEKDAYS[bwd][:3].lower()} {hour_label(bhr)} ({tzs})"
    else:
        awake_note = f"no timed contributions yet ({tzs})"

    # --- Bottom-right: pinned sticky note for top commit words ---
    wn_x, wn_y, wn_w, wn_h = sx + 480, sy + 286, 286, 184
    words_sorted = _clean_words(data.get("words") or [])
    word_colors = (INK, BLUE, CORAL_DEEP, SAGE_DEEP, YELLOW_DEEP)
    word_els = []
    if words_sorted:
        mx_w = words_sorted[0][1] or 1
        wx_cur, wy_cur = 18.0, 64.0
        placed = []
        for w_txt, cnt in words_sorted[:14]:
            fs = round(16 + 15 * (cnt / mx_w))
            w_px = _word_w(w_txt, fs) + 7
            if wx_cur + w_px > wn_w - 14:
                wx_cur = 18.0
                wy_cur += 27.0
                if wy_cur > wn_h - 28:
                    break
            placed.append((w_txt, fs, wx_cur, wy_cur, word_colors[len(placed) % len(word_colors)], w_px))
            wx_cur += w_px + 9
        for idx, (w_txt, fs, wx, wy, wcol, w_px) in enumerate(placed):
            word_els.append(
                f'<text class="i"{at(0.50 + idx * 0.04)} x="{wx:.1f}" y="{wy:.1f}" '
                f'font-family="{SCRIPT if idx < 3 else HAND}" font-size="{fs}" font-weight="600" fill="{wcol}">{escape(w_txt)}</text>'
            )
            if idx == 0:
                word_els.append(sketch_circle(wx + (w_px - 8) / 2, wy - fs * 0.28, w_px * 0.56, fs * 0.56, CORAL_DEEP, sw=1.7, seed=91, delay=0.75))
            elif idx == 1:
                word_els.append(wavy_underline(wx, wx + w_px - 10, wy + 5, BLUE, sw=1.6, amp=1.6, freq=0.22, seed=4, delay=0.82))
    else:
        word_els.append(
            f'<text x="18" y="88" font-family="{HAND}" font-size="18" fill="{MUTED}">no commit words yet</text>'
        )

    sticky_note = (
        f'<g transform="translate({wn_x} {wn_y}) rotate(2.1)">'
        f'<rect width="{wn_w}" height="{wn_h}" rx="3" fill="{PAPER_BUTTER}" stroke="#E3DAAC" stroke-width="1" filter="url(#nb-sh-sm)"/>'
        + washi_tape(wn_w / 2 - 34, -9, 68, 17, -4, CORAL, seed=505)
        + f'<text x="18" y="30" font-family="{MONO}" font-size="9.5" letter-spacing="1.1" fill="{MUTED}">COMMIT SCRATCH NOTES</text>'
        + "".join(word_els)
        + f'<text x="18" y="{wn_h - 14}" font-family="{HAND}" font-size="12.5" fill="{MUTED}">(this month · bigger = more often)</text>'
        + "</g>"
    )

    # Coffee cup ring stain (ultra subtle, adds tactile desk realism!)
    coffee_ring = (
        f'<g transform="translate({sx + 738} {sy + 148})" opacity="0.11">'
        f'<circle cx="0" cy="0" r="36" fill="none" stroke="{COFFEE}" stroke-width="4.5"/>'
        f'<circle cx="2" cy="-1.5" r="34" fill="none" stroke="{COFFEE}" stroke-width="1.6"/>'
        f'<path d="M-24,-26 A36,36 0 0,1 18,-31" fill="none" stroke="{COFFEE}" stroke-width="6.5" stroke-linecap="round"/>'
        f"</g>"
    )

    # Top-right stat stamps on the sheet
    stat_stamps = (
        f'<g transform="translate({sx + 432} {sy + 26}) rotate(-2.2)">'
        f'<rect width="114" height="44" rx="5" fill="{SAGE_WASH}" stroke="{SAGE_DEEP}" stroke-width="1.3" stroke-dasharray="3 2"/>'
        f'<text x="57" y="23" text-anchor="middle" font-family="{SCRIPT}" font-size="23" font-weight="600" fill="{SAGE_DEEP}">{total:,}</text>'
        f'<text x="57" y="36" text-anchor="middle" font-family="{MONO}" font-size="8.2" letter-spacing="0.8" fill="{SAGE_DEEP}">CONTRIBUTIONS</text>'
        f"</g>"
        f'<g transform="translate({sx + 558} {sy + 30}) rotate(2.0)">'
        f'<rect width="102" height="44" rx="5" fill="#F9E6DE" stroke="{CORAL_DEEP}" stroke-width="1.3"/>'
        f'<text x="51" y="23" text-anchor="middle" font-family="{SCRIPT}" font-size="23" font-weight="600" fill="{CORAL_DEEP}">{streak}d</text>'
        f'<text x="51" y="36" text-anchor="middle" font-family="{MONO}" font-size="8.2" letter-spacing="0.8" fill="{CORAL_DEEP}">STREAK</text>'
        f"</g>"
        f'<g transform="translate({sx + 672} {sy + 24}) rotate(-1.5)">'
        f'<rect width="104" height="44" rx="5" fill="{PAPER_BUTTER}" stroke="{YELLOW_DEEP}" stroke-width="1.3"/>'
        f'<text x="52" y="23" text-anchor="middle" font-family="{SCRIPT}" font-size="23" font-weight="600" fill="{YELLOW_DEEP}">{active_days}</text>'
        f'<text x="52" y="36" text-anchor="middle" font-family="{MONO}" font-size="8.2" letter-spacing="0.8" fill="{YELLOW_DEEP}">ACTIVE DAYS</text>'
        f"</g>"
    )

    b = [
        f"<defs>{shadow_defs('nb')}{_dot_grid_pattern('nb-dots')}<clipPath id='nb-clip'><path d='{sheet_path}'/></clipPath></defs>",
        # Subtle halftone behind bottom-left of sheet
        f'<g class="i"{at(0.06)}>',
        halftone_cluster(54, 552, rings=4, max_r=54),
        "</g>",
        # Section heading on transparent canvas (generous clearance above washi tape)
        f'<text class="u"{at(0.04)} x="46" y="34" font-family="{BRUSH}" font-size="29" fill="{CANVAS_INK}">the lab notebook</text>',
        f'<text class="i"{at(0.12)} x="836" y="33" text-anchor="end" font-family="{MONO}" font-size="10.2" fill="{CANVAS_MUTED}">{escape(upd_note)}</text>',
        # Slightly rotated physical dot-grid sheet
        f'<g transform="translate({W / 2} {sy + sh / 2}) rotate(-0.4) translate({-W / 2} {-(sy + sh / 2)})">',
        f'<path d="{sheet_path}" fill="{PAPER}" filter="url(#nb-sh)"/>',
        f'<g clip-path="url(#nb-clip)">',
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#nb-dots)"/>',
        coffee_ring,
        f'<line x1="{sx + 28}" y1="{sy}" x2="{sx + 28}" y2="{sy + sh}" stroke="{CORAL}" stroke-opacity="0.28" stroke-width="1.2"/>',
        paper_specks(sx, sy, sw, sh, seed=77, count=65),
        "</g>",
        f'<path d="{sheet_path}" fill="none" stroke="{PAPER_EDGE}" stroke-width="1"/>',
        # Washi tape holding the sheet
        washi_tape(sx - 10, sy - 10, 86, 20, -21, SAGE, seed=606, striped=True),
        washi_tape(sx + sw - 74, sy - 11, 86, 20, 17, YELLOW, seed=707, striped=True),
        # Sheet header & live stamps
        f'<text x="{sx + 48}" y="{sy + 50}" font-family="{BRUSH}" font-size="33" fill="{INK}">lab log · {year}</text>',
        f'<text x="{sx + 48}" y="{sy + 72}" font-family="{HAND}" font-size="15.5" fill="{MUTED}">every commit &amp; late-night debug, sketched by hand</text>',
        stat_stamps,
        # Divider rule
        f'<line x1="{sx + 44}" y1="{sy + 86}" x2="{sx + sw - 34}" y2="{sy + 86}" stroke="{MUTED}" stroke-opacity="0.26" stroke-width="1" stroke-dasharray="4 4"/>',
        # Top-left: 12-month rhythm
        f'<text x="{mx0}" y="{sy + 106}" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{MUTED}">MONTH BY MONTH · {year}</text>',
        f'<line x1="{mx0}" y1="{my_base}" x2="{mx0 + mw}" y2="{my_base}" stroke="{INK}" stroke-opacity="0.32" stroke-width="1.3"/>',
        "".join(month_els),
        month_curve,
        peak_note,
        best_day_note,
        # Top-right: this month daily
        f'<text x="{rx}" y="{sy + 106}" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{MUTED}">THIS MONTH · {escape(mname.upper())} ({m_total:,})</text>',
        f'<line x1="{rx}" y1="{my_base}" x2="{rx + rw}" y2="{my_base}" stroke="{INK}" stroke-opacity="0.32" stroke-width="1.3"/>',
        "".join(day_bars),
        day_ticks,
        f'<text x="{rx}" y="{my_base + 42}" font-family="{HAND}" font-size="13.8" fill="{INK}">{escape(month_summary)}</text>',
        (f'<text x="{rx}" y="{my_base + 58}" font-family="{MONO}" font-size="9.5" fill="{MUTED}">{escape(prev_note.strip())}</text>' if prev_note else ""),
        # Horizontal dashed divider between upper & lower notebook sections
        f'<line x1="{sx + 44}" y1="{sy + 286}" x2="{sx + 454}" y2="{sy + 286}" stroke="{MUTED}" stroke-opacity="0.24" stroke-width="1" stroke-dasharray="4 4"/>',
        # Bottom-left: 24h ruler + highlighter swipe
        f'<text x="{hx0}" y="{sy + 314}" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{MUTED}">WHEN I\'M USUALLY AWAKE</text>',
        hi_swipe,
        f'<line x1="{hx0}" y1="{h_base}" x2="{hx0 + hw}" y2="{h_base}" stroke="{INK}" stroke-opacity="0.45" stroke-width="1.4"/>',
        "".join(hr_marks),
        ruler_ticks,
        f'<text x="{hx0}" y="{h_base + 44}" font-family="{HAND}" font-size="15.2" fill="{INK}">{escape(awake_note)}</text>',
        # Bottom-right: pinned commit word sticky note
        sticky_note,
        "</g>",
    ]
    label = (
        f"The lab notebook {year}: {total:,} contributions, {streak}-day streak, "
        f"{active_days} active days. This month ({mname}): {m_total:,}. "
        f"Mostly {part} ({tzs})."
    )
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- section 5: footer with peeking die-cut character -----------------------
def footer_svg(data):
    h = 160
    b = [
        f"<defs>{shadow_defs('ftr')}</defs>",
        # Halftone dot arc behind the peeking character
        f'<g class="i"{at(0.10)}>',
        halftone_cluster(726, 152, rings=5, max_r=82),
        "</g>",
        # Handwritten sign-off (ink adapts automatically for light & dark mode!)
        f'<text class="u"{at(0.05)} x="86" y="76" font-family="{BRUSH}" font-size="38" fill="{CANVAS_INK}">thanks for stopping by!</text>',
        f'<text class="i"{at(0.14)} x="88" y="108" font-family="{HAND}" font-size="18.5" fill="{CANVAS_MUTED}">'
        f"built with python, svg &amp; too many iced coffees · hcmc</text>",
        # Little hand-drawn coffee cup doodle with animated steam curl
        f'<g transform="translate(520 84)">',
        f'<path class="steam"{at(0.2)} d="M5,-2 C3,-6 8,-9 6,-13" fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.3" stroke-linecap="round"/>',
        f'<path class="steam"{at(1.2)} d="M11,-1 C9,-5 14,-8 12,-12" fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.3" stroke-linecap="round"/>',
        f'<rect x="0" y="2" width="16" height="17" rx="3" fill="none" stroke="{CANVAS_INK}" stroke-width="1.8"/>',
        f'<path d="M16,6 C22,6 22,15 16,15" fill="none" stroke="{CANVAS_INK}" stroke-width="1.8"/>',
        f'<line x1="-2" y1="21" x2="18" y2="21" stroke="{CANVAS_MUTED}" stroke-width="1.4" stroke-linecap="round"/>',
        "</g>",
        # Peeking die-cut portrait flush with the bottom baseline
        f'<g transform="translate(646 {h - 125})">',
        f'<g class="peekbob"{at(0.4)}>',
        f'<image href="{img_data_uri("portrait-peek.png")}" width="174" height="126" filter="url(#ftr-sh-sm)"/>',
        "</g></g>",
    ]
    label = "Thanks for stopping by! Built with Python, SVG, and too many iced coffees in Ho Chi Minh City."
    return svg(W, h, "".join(b), ["mansalva", "indie", "mono"], label)


# ---- shared data helpers ----------------------------------------------------
def _local_date(stamp, tz):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz).date().isoformat()


def _word_w(word, fs):
    return sum(0.30 if ch in "ilfjrt.,-!" else 0.66 if ch in "mwMW" else 0.48 for ch in word) * fs


def _clean_words(raw_words):
    """Keep ASCII words so Latin-only bundled WOFF fonts never fall back."""
    return sorted(((w, c) for w, c in raw_words if w and w.isascii()), key=lambda kv: -kv[1])


def _contiguous_run(cols):
    best = cur = [cols[0]]
    for c in cols[1:]:
        cur = cur + [c] if c == cur[-1] + 1 else [c]
        if len(cur) > len(best):
            best = cur
    return best[0], best[-1]


def year_total(data):
    """Contributions in the calendar year of the latest day."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else ""
    return sum(d["count"] or 0 for d in days if d["date"][:4] == year)


def year_days(data):
    """This calendar year, Jan 1 to Dec 31."""
    known = {d["date"]: d["count"] for d in data["days"]}
    today = datetime.date.fromisoformat(data["days"][-1]["date"])
    day = datetime.date(today.year, 1, 1)
    out = []
    while day.year == today.year:
        out.append({"date": day.isoformat(), "count": known.get(day.isoformat(), 0) if day <= today else None})
        day += datetime.timedelta(days=1)
    return out, today


def type_counts(data, ym, total):
    ev = (data.get("month_events") or [])[:total]
    counts = {}
    for _, k in ev:
        counts[k] = counts.get(k, 0) + 1
    if total > len(ev):
        counts["other"] = counts.get("other", 0) + total - len(ev)
    return counts


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PARTS = {
    "late nights": [22, 23, 0, 1, 2, 3, 4],
    "mornings": [5, 6, 7, 8, 9, 10, 11],
    "afternoons": [12, 13, 14, 15, 16, 17],
    "evenings": [18, 19, 20, 21],
}


def busiest_part(data):
    hours = data.get("hours") or [0] * 24
    return max(PARTS, key=lambda p: sum(hours[h] for h in PARTS[p] if h < len(hours)) / len(PARTS[p]))


def hour_label(h):
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


def week_grid(data):
    if data.get("week_hours"):
        return data["week_hours"], "PAST YEAR", "in the last year"
    tz = datetime.timezone(datetime.timedelta(hours=data.get("tz_offset", 7)))
    ym = data["days"][-1]["date"][:7]
    grid = [[0] * 24 for _ in range(7)]
    for stamp, _ in data.get("month_events") or []:
        t = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz)
        if t.strftime("%Y-%m") == ym:
            grid[t.weekday()][t.hour] += 1
    mname = datetime.date.fromisoformat(ym + "-01").strftime("%B")
    return grid, mname.upper(), f"in {mname} so far"


# ---- README block -----------------------------------------------------------
def card_url(name):
    with open(os.path.join(OUT, name), "rb") as f:
        return f"./cards/{name}?v={hashlib.sha1(f.read()).hexdigest()[:8]}"


def stamp_slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")


def readme_block(data):
    def pic(src, alt, width="100%"):
        dark = src.replace(".svg", "-dark.svg")
        w_attr = f' width="{width}"' if width else ""
        return (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="{card_url(dark)}" />'
            f'<img src="{card_url(src)}"{w_attr} alt="{escape(alt)}" /></picture>'
        )

    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total = year_total(data)
    streak = stats.get("current_streak", 0)

    stamp_html = "&nbsp;".join(
        f'<a href="{url}">{pic(f"stamp-{stamp_slug(lbl)}.svg", lbl, width=None)}</a>'
        for lbl, url, _ in LINK_STAMPS
    )
    lines = [
        "<!-- cards:start (generated by scripts/render_cards.py; edit the script, not this block) -->",
        '<div align="center">',
        pic("header.svg", f"{GREETING} {FULL_NAME}, {TAGLINE}. {ROLE_NOTE}. {total:,} contributions, {streak}-day streak.") + "<br>",
        f'<p align="center">{stamp_html}</p>',
        "<br>",
        pic("about.svg", "A little field note about Thinh Phat Ho and tools: Python, PyTorch, TypeScript, JavaScript, Swift, C#/.NET, Antigravity, Claude, Docker, PostgreSQL, Redis, RabbitMQ.") + "<br>",
        "<br>",
        pic("projects.svg", "Pinned projects: LogTransAD (IEEE ISWTA 2026), Multi-VLM UAV Auto-Labeling on Slurm HPC, and SmartEdu Microservices.") + "<br>",
        "<br>",
        pic("notebook.svg", f"The lab notebook {year}: {total:,} contributions, {streak}-day streak, monthly rhythm, late-night hours, and top commit words.") + "<br>",
        pic("footer.svg", "Thanks for stopping by! Built with Python, SVG, and too many iced coffees in Ho Chi Minh City."),
        "</div>",
        "<!-- cards:end -->",
    ]
    block = "\n".join(lines)
    with open(README, encoding="utf-8") as f:
        text = f.read()
    new = re.sub(r"<!-- cards:start.*?<!-- cards:end -->", lambda _: block, text, flags=re.S)
    if "<!-- cards:start" not in text:
        new = block + "\n\n" + text
    with open(README, "w", encoding="utf-8") as f:
        f.write(new)
    print("updated README.md card block")


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    for old in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if old.endswith(".svg"):
            os.remove(os.path.join(OUT, old))
    for theme in THEMES:
        use_theme(theme)
        sfx = "" if theme == "light" else f"-{theme}"
        write(f"header{sfx}.svg", header_svg(data))
        write(f"about{sfx}.svg", about_svg(data))
        write(f"projects{sfx}.svg", projects_svg(data))
        write(f"notebook{sfx}.svg", notebook_svg(data))
        write(f"footer{sfx}.svg", footer_svg(data))
        for lbl, _, skey in LINK_STAMPS:
            write(f"stamp-{stamp_slug(lbl)}{sfx}.svg", stamp_svg(lbl, skey))
    readme_block(data)


use_theme("light")

if __name__ == "__main__":
    main()
