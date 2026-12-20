#!/usr/bin/env python3
"""
Render the profile README's tactile zine & field-notebook SVG spreads into
cards/, and refresh the card block in README.md.

Design language: asymmetric vision-researcher desk collage — kraft ID tag with
die-cut portrait sticker, torn ruled note, scattered vinyl sticker sheet
(including Google Antigravity), 2+1 research dossier scraps, spiral-punched
dot-grid field log (pen-hatched elevation trail, 7-column calendar habit stamp
grid, 24h circadian highlighter dial, kraft library stamp card, pinned commit
tally note), and a sketched paper-plane sign-off on transparent SVGs.

Every asset is a standalone SVG shown through <img>, using only inline CSS
animations, embedded SIL OFL WOFF fonts, and embedded PNG data URIs (no
scripts, no external requests). Bare canvas ink adapts automatically between
GitHub Light (#ffffff) and GitHub Dark (#0d1117) via <picture>.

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
DISPLAY_NAME = "thinh phat ho"
HANDLE = "@miyxotkem"
SUBTITLE = "ai / computer vision researcher & backend builder · hcmc"
TAGLINE = "builds machines that see"

# (key, label, shape_style, x, y, angle)
STICKER_BOMB = [
    ("antigravity", "Antigravity", "butter", 104, 66, -3.4),
    ("claude", "Claude", "coral", 242, 58, 2.6),
    ("python", "Python", "paper", 362, 68, -2.0),
    ("pytorch", "PyTorch", "paper", 488, 56, 3.1),
    ("typescript", "TypeScript", "blue", 626, 66, -2.5),
    ("javascript", "JavaScript", "butter", 768, 58, 2.8),
    ("dotnet", "C# / .NET", "sage", 142, 124, 2.4),
    ("swift", "Swift", "coral", 272, 130, -3.1),
    ("docker", "Docker", "blue", 394, 120, 1.9),
    ("postgresql", "PostgreSQL", "paper", 530, 128, -2.2),
    ("redis", "Redis", "paper", 662, 120, 3.0),
    ("rabbitmq", "RabbitMQ", "butter", 784, 128, -2.6),
]

LINK_STAMPS = [
    ("thinhphatho.pages.dev", "https://thinhphatho.pages.dev/", "butter"),
    ("resume.pdf", "https://github.com/miyxotkem/miyxotkem/blob/HEAD/resume.pdf", "coral"),
    ("uit projects", "https://github.com/miyxotkem-uit", "sage"),
    ("mods", "https://github.com/miyxotkem-mods", "blue"),
    ("email", "mailto:hothinhphat06@gmail.com", "paper"),
    ("uit email", "mailto:24521293@gm.uit.edu.vn", "paper"),
]
FOOTER_LINKS = [(lbl, url) for lbl, url, _ in LINK_STAMPS]
LINK_URL = "https://thinhphatho.pages.dev/"

# ---- palettes ---------------------------------------------------------------
THEMES = {
    "light": dict(
        CANVAS_INK="#2E2924",
        CANVAS_MUTED="#5C5349",
        CANVAS_ACCENT="#B84D30",
        CANVAS_SAGE="#4F6642",
        CANVAS_BLUE="#2C5D8A",
        CANVAS_HILITE="#E8BC4B",
        SHADOW_COL="#2E2924",
        SHADOW_OP="0.18",
        STICKER_SHADOW_OP="0.26",
        # Tactile paper surface tokens (constant warm materiality across themes)
        PAPER="#FAF8F2",
        PAPER_BUTTER="#FBF6D6",
        PAPER_KRAFT="#F2E8D5",
        PAPER_EDGE="#E3D9C3",
        RULE="#E7DFCE",
        DOT="#CCC2AE",
        INK="#2E2924",
        MUTED="#645B50",
        SAGE="#8A9A7B",
        SAGE_DEEP="#4E6441",
        CORAL="#D97757",
        CORAL_DEEP="#B84D30",
        YELLOW="#F2D06B",
        YELLOW_DEEP="#946810",
        BLUE="#3B6E9C",
        EMPTY="#E2DAC8",
        CHALK_BG="#2B2723",
        SAGE_WASH="#EAF0E6",
        BLUE_WASH="#E9F0F6",
        CORAL_WASH="#F9E6DE",
        COFFEE="#BFA07A",
        LEVELS=["#E2DAC8", "#F2D06B", "#D97757", "#6E8460", "#3B6E9C"],
    ),
    "dark": dict(
        CANVAS_INK="#FBF6D6",
        CANVAS_MUTED="#C2B9A7",
        CANVAS_ACCENT="#F09E7E",
        CANVAS_SAGE="#ABC09B",
        CANVAS_BLUE="#85B9E6",
        CANVAS_HILITE="#F2D06B",
        SHADOW_COL="#000000",
        SHADOW_OP="0.48",
        STICKER_SHADOW_OP="0.52",
        PAPER="#FAF8F2",
        PAPER_BUTTER="#FBF6D6",
        PAPER_KRAFT="#F2E8D5",
        PAPER_EDGE="#E3D9C3",
        RULE="#E7DFCE",
        DOT="#CCC2AE",
        INK="#2E2924",
        MUTED="#645B50",
        SAGE="#8A9A7B",
        SAGE_DEEP="#4E6441",
        CORAL="#D97757",
        CORAL_DEEP="#B84D30",
        YELLOW="#F2D06B",
        YELLOW_DEEP="#946810",
        BLUE="#3B6E9C",
        EMPTY="#E2DAC8",
        CHALK_BG="#2B2723",
        SAGE_WASH="#EAF0E6",
        BLUE_WASH="#E9F0F6",
        CORAL_WASH="#F9E6DE",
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
@keyframes pop{0%{opacity:0;transform:scale(.84)}70%{opacity:1;transform:scale(1.03)}100%{opacity:1;transform:none}}
@keyframes swipe{from{opacity:0;transform:scaleX(0)}to{opacity:1;transform:none}}
@keyframes bob{0%,100%{transform:translateY(0) rotate(0deg)}50%{transform:translateY(-3.5px) rotate(1.4deg)}}
@keyframes bboxpulse{0%,100%{opacity:1}50%{opacity:.48}}
@keyframes drift{0%,100%{transform:translateY(0)}50%{transform:translateY(-2.8px)}}
@keyframes glide{0%,100%{transform:translate(0,0) rotate(0deg)}50%{transform:translate(5px,-3px) rotate(-2deg)}}
.u{opacity:0;animation:up .6s cubic-bezier(.2,.75,.2,1) both;transform-box:fill-box;transform-origin:center}
.i{opacity:0;animation:in .65s ease-out both}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw .95s cubic-bezier(.35,0,.2,1) both}
.pop{opacity:0;animation:pop .5s cubic-bezier(.2,.85,.3,1.12) both;transform-box:fill-box;transform-origin:center}
.swipe{opacity:0;transform-box:fill-box;transform-origin:left;animation:swipe .55s cubic-bezier(.2,.8,.2,1) both}
.bob{transform-box:fill-box;transform-origin:center;animation:bob 5.6s ease-in-out infinite}
.bbox{animation:bboxpulse 2.8s ease-in-out infinite}
.drift{transform-box:fill-box;transform-origin:center;animation:drift 6.4s ease-in-out infinite}
.glide{transform-box:fill-box;transform-origin:center;animation:glide 4.8s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){
  .u,.i,.draw,.pop,.swipe,.bob,.bbox,.drift,.glide{
    animation:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important
  }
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


def svg(w, h, body, fonts, label):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" '
        f'viewBox="0 0 {w:g} {h:g}" role="img" aria-label="{escape(label)}">'
        f"<title>{escape(label)}</title>"
        f"<style>{font_css(fonts)}{CSS}</style>{body}</svg>"
    )


def at(s):
    return f' style="animation-delay:{s:.2f}s"'


START_OFFSET = {"toolbox": 0.08, "projects": 0.16, "notebook": 0.24, "footer": 0.32}


def shift_start(content, off):
    return re.sub(
        r'(style="[^"]*animation-delay:)([\d.]+)s',
        lambda m: f"{m[1]}{float(m[2]) + off:.2f}s",
        content,
    )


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
        f'<feDropShadow dx="0" dy="3.5" stdDeviation="3.2" flood-color="{SHADOW_COL}" flood-opacity="{STICKER_SHADOW_OP}"/>'
        f"</filter>"
    )


# ---- tactile drawing helpers (seeded for byte-deterministic hourly runs) ----
def torn_rect_path(x, y, w, h, seed=1, edges="all", amp=4.0, step=15.0):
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


def tape_strip_path(w, h, seed=1, teeth=5):
    rng = random.Random(seed)
    pts = [(0.0, 0.0), (float(w), 0.0)]
    for i in range(1, teeth):
        pts.append((w + rng.uniform(-2.8, 2.2), h * i / teeth))
    pts.extend([(float(w), float(h)), (0.0, float(h))])
    for i in range(teeth - 1, 0, -1):
        pts.append((rng.uniform(-2.2, 2.8), h * i / teeth))
    return "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + " Z"


def washi_tape(x, y, w, h, angle, color, seed=1, striped=False, opacity=0.74):
    d = tape_strip_path(w, h, seed=seed, teeth=5)
    stripes = ""
    if striped:
        lines = [
            f'<line x1="{sx}" y1="{h}" x2="{sx + h * 0.7:.1f}" y2="0" '
            f'stroke="#FFFFFF" stroke-opacity="0.34" stroke-width="4"/>'
            for sx in range(-int(h), int(w + h), 11)
        ]
        stripes = (
            f'<clipPath id="wt-{seed}"><path d="{d}"/></clipPath>'
            f'<g clip-path="url(#wt-{seed})">{"".join(lines)}</g>'
        )
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
        f'<path d="{d}" fill="{color}" fill-opacity="{opacity}"/>'
        f"{stripes}"
        f'<path d="{d}" fill="none" stroke="{INK}" stroke-opacity="0.09" stroke-width="0.8"/>'
        f"</g>"
    )


def reg_mark(cx, cy, size=6, color=None, op="0.28"):
    """ Editorial / CV camera registration cross (+) instead of halftone rings."""
    c = color or CANVAS_MUTED
    return (
        f'<g opacity="{op}">'
        f'<line x1="{cx - size}" y1="{cy}" x2="{cx + size}" y2="{cy}" stroke="{c}" stroke-width="1.2" stroke-linecap="round"/>'
        f'<line x1="{cx}" y1="{cy - size}" x2="{cx}" y2="{cy + size}" stroke="{c}" stroke-width="1.2" stroke-linecap="round"/>'
        f"</g>"
    )


def viewfinder_corners(x, y, w, h, arm=12, color=None, op="0.34"):
    c = color or CANVAS_ACCENT
    d = (
        f"M{x},{y + arm} L{x},{y} L{x + arm},{y} "
        f"M{x + w - arm},{y} L{x + w},{y} L{x + w},{y + arm} "
        f"M{x},{y + h - arm} L{x},{y + h} L{x + arm},{y + h} "
        f"M{x + w - arm},{y + h} L{x + w},{y + h} L{x + w},{y + h - arm}"
    )
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-opacity="{op}" stroke-width="1.8" stroke-linecap="round"/>'


def paper_specks(x, y, w, h, seed=7, count=48, color="#A8987D"):
    rng = random.Random(seed)
    return "".join(
        f'<circle cx="{rng.uniform(x + 8, x + w - 8):.1f}" cy="{rng.uniform(y + 8, y + h - 8):.1f}" '
        f'r="{rng.uniform(0.55, 1.35):.2f}" fill="{color}" fill-opacity="{rng.uniform(0.08, 0.19):.2f}"/>'
        for _ in range(count)
    )


def sketch_circle(cx, cy, rx, ry, color, sw=2.0, seed=1, delay=0.55):
    rng = random.Random(seed)
    pts = []
    steps = 28
    for i in range(steps + 1):
        t = i / steps
        ang = -math.pi * 0.42 + t * 2 * math.pi * 1.12
        wob = 1.0 + math.sin(t * 7.2 + seed) * 0.055 + rng.uniform(-0.025, 0.025)
        pts.append(f"{cx + math.cos(ang) * rx * wob:.1f},{cy + math.sin(ang) * ry * (wob + 0.02):.1f}")
    return (
        f'<path class="draw"{at(delay)} pathLength="1" d="M{" L".join(pts)}" fill="none" '
        f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
    )


def wavy_underline(x1, x2, y, color, sw=2.2, amp=1.9, freq=0.17, seed=0, delay=0.35):
    n = max(10, int((x2 - x1) / 8))
    pts = [f"{x1 + (x2 - x1) * i / n:.1f},{y + math.sin(((x2 - x1) * i / n) * freq + seed) * amp:.1f}" for i in range(n + 1)]
    return (
        f'<path class="draw"{at(delay)} pathLength="1" d="M{" L".join(pts)}" fill="none" '
        f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>'
    )


def highlighter_swipe(x, y, w, h, color, angle=-0.6, opacity=0.38, delay=0.25):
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
        f'<circle cx="0" cy="0" r="7.8" fill="{color}" stroke="{INK}" stroke-opacity="0.28" stroke-width="1.2"/>'
        f'<circle cx="-2.3" cy="-2.3" r="2.5" fill="#FFFFFF" fill-opacity="0.45"/>'
        f'<circle cx="0" cy="0" r="2.1" fill="{INK}" fill-opacity="0.22"/>'
        f"</g>"
    )


def paperclip(x, y, angle=-14):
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


def tool_icon(key):
    """Consistent 16x16 vector emblems for tool stickers (including official Antigravity arch)."""
    if key == "antigravity":
        # Official Google Antigravity arch path scaled from viewBox 0 0 113 113 -> 16x16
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
    rays = [
        f'<line x1="8" y1="8" x2="{8 + math.cos(k * math.pi / 4) * (6.2 if k % 2 == 0 else 4.9):.1f}" '
        f'y2="{8 + math.sin(k * math.pi / 4) * (6.2 if k % 2 == 0 else 4.9):.1f}" '
        f'stroke="#C85A3B" stroke-width="1.85" stroke-linecap="round"/>'
        for k in range(8)
    ]
    return "".join(rays)


# ---- spread 1: asymmetric ID tag + portrait left, brush name + torn note right
def intro_svg(data):
    h = 358
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)

    # Left: Kraft student/researcher luggage tag + portrait die-cut sticker
    tag_d = "M22,0 L186,0 L208,22 L208,248 C208,253 204,257 199,257 L9,257 C4,257 0,253 0,248 L0,22 Z"
    id_cluster = (
        f'<g transform="translate(42 36) rotate(-3.4)">'
        f'<g class="pop"{at(0.08)}>'
        f'<path d="{tag_d}" fill="{PAPER_KRAFT}" stroke="#D9CCB4" stroke-width="1.2" filter="url(#int-sh)"/>'
        # Twine loop + brass grommet hole at top center of luggage tag
        f'<path d="M104,-20 C90,-26 88,-6 104,14 C118,-4 118,-22 104,-20" fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.8" stroke-linecap="round"/>'
        f'<circle cx="104" cy="17" r="7.5" fill="#D5C4A6" stroke="{INK}" stroke-opacity="0.28" stroke-width="1.2"/>'
        f'<circle cx="104" cy="17" r="3.8" fill="{INK}" fill-opacity="0.65"/>'
        f'<line x1="16" y1="36" x2="192" y2="36" stroke="{INK}" stroke-opacity="0.16" stroke-width="1" stroke-dasharray="3 3"/>'
        f'<text x="16" y="52" font-family="{MONO}" font-size="9.2" letter-spacing="0.9" fill="{MUTED}">LAB PASS · UIT HCMC</text>'
        f'<text x="192" y="52" text-anchor="end" font-family="{MONO}" font-size="9.2" fill="{CORAL_DEEP}">SE \'24</text>'
        # Die-cut portrait sticker stuck onto the tag and overhanging its edge
        f'<g transform="translate(14 56) rotate(4.2)"><g class="bob"{at(0.9)}>'
        f'<image href="{img_data_uri("portrait-sticker.png")}" width="184" height="180" filter="url(#int-sh-sm)"/>'
        f"</g></g>"
        f'<text x="16" y="244" font-family="{MONO}" font-size="8.8" fill="{MUTED}">UTC+7 · VISION &amp; SYSTEMS</text>'
        f"</g></g>"
        # Overlapping butter-yellow sticky label with tagline at bottom-left
        f'<g transform="translate(36 286) rotate(1.8)">'
        f'<g class="pop"{at(0.22)}>'
        f'<path d="{tape_strip_path(236, 40, seed=17)}" fill="{PAPER_BUTTER}" filter="url(#int-sh-sm)"/>'
        f'<text x="118" y="25.5" text-anchor="middle" font-family="{SCRIPT}" font-size="24" font-weight="600" fill="{CORAL_DEEP}">{escape(TAGLINE)}</text>'
        + wavy_underline(22, 214, 31, CORAL_DEEP, sw=1.5, amp=1.3, freq=0.22, seed=2, delay=0.45)
        + "</g></g>"
    )

    # Right: Big hand-brushed display name + CV viewfinder brackets + asymmetric torn ruled note
    nx, ny, nw, nh = 298, 148, 542, 178
    note_d = torn_rect_path(nx, ny, nw, nh, seed=37, edges="all", amp=4.2, step=15)
    rules = "".join(
        f'<line x1="{nx + 18}" y1="{ny + 44 + i * 30}" x2="{nx + nw - 18}" y2="{ny + 44 + i * 30}" stroke="{RULE}" stroke-width="1.1"/>'
        for i in range(4)
    )
    tx = nx + 54
    lys = [ny + 40 + i * 30 for i in range(4)]

    right_cluster = (
        # Viewfinder brackets + registration marks (vision motif, distinct from halftone rings)
        f'<g class="i"{at(0.12)}>'
        + viewfinder_corners(298, 26, 386, 76, arm=11, color=CANVAS_SAGE, op="0.45")
        + reg_mark(826, 44, size=6)
        + reg_mark(282, 128, size=5)
        + reg_mark(852, 326, size=5)
        + "</g>"
        # Brush headline + tilted handle
        + f'<text class="u"{at(0.06)} x="314" y="92" font-family="{BRUSH}" font-size="60" fill="{CANVAS_INK}">{escape(DISPLAY_NAME)}</text>'
        + f'<g transform="translate(716 64) rotate(5.5)"><text class="i"{at(0.20)} x="0" y="0" font-family="{SCRIPT}" font-size="25" font-weight="600" fill="{CANVAS_ACCENT}">{escape(HANDLE)}</text></g>'
        + f'<text class="u"{at(0.14)} x="316" y="127" font-family="{HAND}" font-size="17.5" fill="{CANVAS_MUTED}">{escape(SUBTITLE)}</text>'
        # Slightly tilted torn ruled field card
        + f'<g transform="translate({nx + nw / 2:.1f} {ny + nh / 2:.1f}) rotate(0.7) translate({-(nx + nw / 2):.1f} {-(ny + nh / 2):.1f})">'
        + f'<g class="u"{at(0.18)}>'
        + f'<path d="{note_d}" fill="{PAPER}" filter="url(#int-sh)"/>'
        + f'<g clip-path="url(#int-note-clip)">{rules}'
        + f'<line x1="{nx + 40}" y1="{ny + 8}" x2="{nx + 40}" y2="{ny + nh - 8}" stroke="{CORAL}" stroke-opacity="0.32" stroke-width="1.2"/>'
        + paper_specks(nx, ny, nw, nh, seed=41, count=48)
        + "</g>"
        + f'<path d="{note_d}" fill="none" stroke="{PAPER_EDGE}" stroke-width="0.9"/>'
        # Highlighter swipes behind key phrases
        + highlighter_swipe(tx + 202, lys[0] - 15, 236, 20, SAGE, angle=-0.4, opacity=0.28, delay=0.30)
        + highlighter_swipe(tx + 258, lys[1] - 15, 178, 20, CORAL, angle=0.4, opacity=0.24, delay=0.36)
        + highlighter_swipe(tx + 24, lys[2] - 15, 106, 20, YELLOW, angle=-0.5, opacity=0.44, delay=0.42)
        # 4 concise lowercase lines
        + f'<text x="{tx}" y="{lys[0]}" font-family="{HAND}" font-size="16.8" fill="{INK}">undergrad @ uit researching <tspan fill="{SAGE_DEEP}">deep learning &amp; reliable systems</tspan>.</text>'
        + f'<text x="{tx}" y="{lys[1]}" font-family="{HAND}" font-size="16.8" fill="{INK}">i train transformers on cloud logs, run <tspan fill="{CORAL_DEEP}">4-bit vlm ensembles</tspan></text>'
        + f'<text x="{tx}" y="{lys[2]}" font-family="{HAND}" font-size="16.8" fill="{INK}">on <tspan fill="{INK}">drone imagery</tspan>, and wire up c# / .net microservices.</text>'
        + f'<text x="{tx}" y="{lys[3]}" font-family="{HAND}" font-size="16.8" fill="{MUTED}">usually shipping late-night commits with agents &amp; cold brew.</text>'
        # Rubber corner stamp + top washi strip + top-right paperclip clear of text
        + f'<g transform="translate({nx + nw - 126} {ny + nh - 29}) rotate(-4)">'
        + f'<rect width="106" height="19" rx="2.5" fill="none" stroke="{BLUE}" stroke-opacity="0.55" stroke-width="1.1" stroke-dasharray="3 2"/>'
        + f'<text x="53" y="13" text-anchor="middle" font-family="{MONO}" font-size="8.6" letter-spacing="0.7" fill="{BLUE}">HCMC · 2024–{escape(year)}</text>'
        + "</g>"
        + washi_tape(nx + nw / 2 - 46, ny - 10, 92, 19, -3.5, SAGE, seed=111, striped=True)
        + paperclip(nx + nw - 44, ny - 13, angle=8)
        + "</g></g>"
    )

    b = [
        f"<defs>{shadow_defs('int')}<clipPath id='int-note-clip'><path d='{note_d}'/></clipPath></defs>",
        id_cluster,
        right_cluster,
    ]
    label = f"{DISPLAY_NAME} ({HANDLE}), {TAGLINE}. {SUBTITLE}."
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- spread 1b: torn masking-tape clickable link labels ---------------------
def stamp_svg(text, style_key):
    """Torn masking-tape strip used as a clickable link in README.md."""
    pad_x = 16
    w = max(92, round(len(text) * 7.1 + pad_x * 2 + 16))
    h = 34
    fills = {
        "butter": (PAPER_BUTTER, INK, YELLOW_DEEP),
        "coral": (CORAL_WASH, INK, CORAL_DEEP),
        "sage": (SAGE_WASH, INK, SAGE_DEEP),
        "blue": (BLUE_WASH, INK, BLUE),
        "paper": (PAPER, INK, MUTED),
    }
    bg, fg, acc = fills.get(style_key, fills["paper"])
    seed = sum(ord(c) for c in text)
    d = tape_strip_path(w - 8, h - 8, seed=seed, teeth=4)
    b = [
        f'<defs><filter id="st-sh" x="-12%" y="-18%" width="124%" height="146%">'
        f'<feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="{SHADOW_COL}" flood-opacity="{0.20 if THEME == "light" else 0.46}"/>'
        f"</filter></defs>",
        f'<g transform="translate(4 4)">'
        f'<path d="{d}" fill="{bg}" stroke="{INK}" stroke-opacity="0.18" stroke-width="1" filter="url(#st-sh)"/>'
        f"</g>",
        f'<text x="{w / 2 - 7:.1f}" y="21.5" text-anchor="middle" font-family="{MONO}" font-size="11.4" fill="{fg}">{escape(text)}</text>',
        f'<path d="M{w - 20:.1f},20.5 L{w - 13.5:.1f},14 M{w - 18.5:.1f},14 L{w - 13.5:.1f},14 L{w - 13.5:.1f},19" '
        f'fill="none" stroke="{acc}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
    ]
    return svg(w, h, "".join(b), ["mono"], text)


# ---- spread 2: freeform laptop-lid die-cut sticker collage (with Antigravity)
def toolbox_svg(data):
    h = 172
    agy_grad = (
        '<linearGradient id="agy-grad" x1="15%" y1="10%" x2="85%" y2="90%">'
        '<stop offset="0%" stop-color="#34A853"/>'
        '<stop offset="28%" stop-color="#FBBC04"/>'
        '<stop offset="52%" stop-color="#EA4335"/>'
        '<stop offset="82%" stop-color="#2B7DE9"/>'
        "</linearGradient>"
    )
    tints = {
        "butter": (PAPER_BUTTER, YELLOW_DEEP),
        "coral": (CORAL_WASH, CORAL_DEEP),
        "sage": (SAGE_WASH, SAGE_DEEP),
        "blue": (BLUE_WASH, BLUE),
        "paper": (PAPER, INK),
    }

    stickers = []
    for idx, (key, label, skey, cx, cy, ang) in enumerate(STICKER_BOMB):
        bg, rim = tints[skey]
        is_hero = key == "antigravity"
        sw = round(38 + len(label) * 7.4 + (16 if is_hero else 12))
        sh = 36 if is_hero else 33
        rx = 8 if idx % 3 == 0 else 16.5
        delay = 0.06 + idx * 0.03
        stickers.append(
            f'<g transform="translate({cx} {cy}) rotate({ang})">'
            f'<g class="pop"{at(delay)}>'
            # Thick warm-white vinyl die-cut backing rim
            f'<rect x="{-sw / 2:.1f}" y="{-sh / 2:.1f}" width="{sw}" height="{sh}" rx="{rx + 2}" '
            f'fill="{PAPER}" stroke="{PAPER}" stroke-width="4.5" filter="url(#tb-sh-sm)"/>'
            f'<rect x="{-sw / 2:.1f}" y="{-sh / 2:.1f}" width="{sw}" height="{sh}" rx="{rx}" '
            f'fill="{bg}" stroke="{rim}" stroke-opacity="{0.42 if is_hero else 0.22}" stroke-width="{1.3 if is_hero else 1}"/>'
            f'<g transform="translate({-sw / 2 + 11:.1f} -8)">{tool_icon(key)}</g>'
            f'<text x="{-sw / 2 + 33:.1f}" y="4.3" font-family="{MONO}" font-size="11.2" '
            f'font-weight="{"600" if is_hero else "400"}" fill="{INK}">{escape(label)}</text>'
            f"</g></g>"
        )

    b = [
        f"<defs>{shadow_defs('tb')}{agy_grad}</defs>",
        f'<text class="i"{at(0.04)} x="46" y="25" font-family="{HAND}" font-size="16.5" fill="{CANVAS_MUTED}">stickers on the lid — agents, vision &amp; backend kit</text>',
        f'<path class="draw"{at(0.12)} pathLength="1" d="M380,21 C404,20 418,27 426,37" fill="none" stroke="{CANVAS_SAGE}" stroke-width="1.6" stroke-linecap="round"/>',
        reg_mark(832, 24, size=5),
        reg_mark(48, 152, size=4.5),
        "".join(stickers),
    ]
    label = "Tools and stack stickers: Antigravity, Claude, Python, PyTorch, TypeScript, JavaScript, C#/.NET, Swift, Docker, PostgreSQL, Redis, RabbitMQ."
    return svg(W, h, "".join(b), ["indie", "mono"], label)


# ---- spread 3: asymmetric 2+1 research dossier ------------------------------
def _doodle_logtrans_wide():
    bars = []
    heights = [10, 15, 9, 18, 13, 16, 10, 21, 14, 12, 54, 20, 13, 17, 11, 14]
    for i, bh in enumerate(heights):
        bx = 14 + i * 10.2
        col = YELLOW if i == 10 else "#7F8B78" if i % 3 == 0 else "#C9C0AE"
        bars.append(f'<rect x="{bx:.1f}" y="{126 - bh}" width="5.8" height="{bh}" rx="1.6" fill="{col}" opacity="{"1" if i == 10 else "0.62"}"/>')
    return (
        f'<rect width="188" height="154" rx="4" fill="{CHALK_BG}"/>'
        f'<text x="12" y="19" font-family="{MONO}" font-size="8.6" fill="#BFB6A5">HDFS · 500k lines</text>'
        f'<circle cx="164" cy="15" r="2.8" fill="{CORAL}"/>'
        f'<circle cx="174" cy="15" r="2.8" fill="{YELLOW}"/>'
        f'<path d="M32,88 Q74,42 118,64" fill="none" stroke="#82B6E3" stroke-width="1.2" stroke-dasharray="3 2.5" opacity="0.78"/>'
        f'<path d="M62,94 Q92,52 118,64" fill="none" stroke="{YELLOW}" stroke-width="1.1" opacity="0.62"/>'
        + "".join(bars)
        + f'<line x1="10" y1="127" x2="178" y2="127" stroke="#5B5349" stroke-width="1"/>'
        + sketch_circle(119, 71, 15, 13, CORAL, sw=1.9, seed=7, delay=0.45)
        + f'<text x="136" y="64" font-family="{HAND}" font-size="11.5" fill="{YELLOW}">spike!</text>'
        + f'<text x="12" y="144" font-family="{MONO}" font-size="8.2" fill="#9E9585">Drain -&gt; TLS -&gt; ATK</text>'
    )


def _doodle_smartedu_blueprint():
    svcs = [(134, 12, "course"), (134, 34, "identity"), (134, 56, "payment"), (134, 78, "+4 svcs")]
    lines = "".join(
        f'<path d="M62,50 C96,50 98,{sy + 9} 132,{sy + 9}" fill="none" stroke="{BLUE}" stroke-width="1.3" stroke-opacity="0.72"/>'
        for _, sy, _ in svcs
    )
    boxes = "".join(
        f'<rect x="{sx}" y="{sy}" width="70" height="17" rx="3.5" fill="{PAPER}" stroke="{BLUE}" stroke-width="1.2"/>'
        f'<text x="{sx + 35}" y="{sy + 11.8}" text-anchor="middle" font-family="{MONO}" font-size="8.4" fill="{INK}">{lbl}</text>'
        for sx, sy, lbl in svcs
    )
    return (
        f'<g transform="translate(238 26)">'
        f'<rect x="126" y="4" width="86" height="98" rx="5" fill="none" stroke="{BLUE}" stroke-opacity="0.45" stroke-width="1.2" stroke-dasharray="4 3"/>'
        + lines
        + f'<rect x="6" y="29" width="56" height="42" rx="4.5" fill="{PAPER_BUTTER}" stroke="{INK}" stroke-width="1.4"/>'
        + f'<text x="34" y="47" text-anchor="middle" font-family="{MONO}" font-size="9.2" fill="{INK}">YARP</text>'
        + f'<text x="34" y="61" text-anchor="middle" font-family="{HAND}" font-size="10.2" fill="{MUTED}">gateway</text>'
        + f'<rect x="6" y="80" width="52" height="18" rx="3.5" fill="{CORAL_WASH}" stroke="{CORAL_DEEP}" stroke-width="1"/>'
        + f'<text x="32" y="92" text-anchor="middle" font-family="{MONO}" font-size="8" fill="{CORAL_DEEP}">RabbitMQ</text>'
        + f'<rect x="66" y="80" width="50" height="18" rx="3.5" fill="{PAPER_BUTTER}" stroke="{YELLOW_DEEP}" stroke-width="1"/>'
        + f'<text x="91" y="92" text-anchor="middle" font-family="{MONO}" font-size="8" fill="{YELLOW_DEEP}">Redis</text>'
        + f'<path d="M34,71 L34,80 M58,89 L66,89" fill="none" stroke="{BLUE}" stroke-width="1.1"/>'
        + boxes
        + "</g>"
    )


def _doodle_uav_contact():
    grid = "".join(
        f'<line x1="{gx}" y1="0" x2="{gx}" y2="146" stroke="#8A9A7B" stroke-opacity="0.16" stroke-width="0.9"/>'
        for gx in range(22, 268, 22)
    ) + "".join(
        f'<line x1="0" y1="{gy}" x2="268" y2="{gy}" stroke="#8A9A7B" stroke-opacity="0.16" stroke-width="0.9"/>'
        for gy in range(22, 146, 22)
    )
    return (
        f'<rect width="268" height="146" rx="4" fill="{SAGE_WASH}"/>'
        + grid
        + f'<path d="M8,124 Q82,115 152,126 T260,118" fill="none" stroke="#6E8460" stroke-opacity="0.45" stroke-width="1.3"/>'
        + '<g transform="translate(136 78) rotate(-5)">'
        + f'<line x1="-46" y1="-11" x2="46" y2="11" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
        + f'<line x1="-44" y1="13" x2="44" y2="-13" stroke="{INK}" stroke-width="2.6" stroke-linecap="round"/>'
        + f'<ellipse cx="-45" cy="-13" rx="19" ry="4.6" fill="{INK}" fill-opacity="0.10" stroke="{INK}" stroke-width="1.5"/>'
        + f'<ellipse cx="45" cy="12" rx="19" ry="4.6" fill="{INK}" fill-opacity="0.10" stroke="{INK}" stroke-width="1.5"/>'
        + f'<ellipse cx="-43" cy="13" rx="16" ry="4.0" fill="{INK}" fill-opacity="0.08" stroke="{INK}" stroke-width="1.3"/>'
        + f'<ellipse cx="43" cy="-14" rx="16" ry="4.0" fill="{INK}" fill-opacity="0.08" stroke="{INK}" stroke-width="1.3"/>'
        + f'<rect x="-16" y="-8.5" width="32" height="17" rx="7.5" fill="{PAPER}" stroke="{INK}" stroke-width="2.2"/>'
        + f'<circle cx="0" cy="1" r="4.2" fill="{BLUE}"/>'
        + f'<circle cx="-1.3" cy="-0.3" r="1.3" fill="#FAF8F2"/>'
        + "</g>"
        + f'<g class="bbox"{at(0.9)}>'
        + f'<rect x="58" y="36" width="156" height="80" rx="3" fill="none" stroke="{CORAL_DEEP}" stroke-width="1.6" stroke-dasharray="5 3.5"/>'
        + f'<path d="M58,49 L58,36 L71,36 M201,36 L214,36 L214,49 M58,103 L58,116 L71,116 M201,116 L214,116 L214,103" fill="none" stroke="{CORAL_DEEP}" stroke-width="2.8" stroke-linecap="round"/>'
        + f'<rect x="58" y="16" width="80" height="19" rx="3" fill="{CORAL_DEEP}"/>'
        + f'<text x="98" y="29" text-anchor="middle" font-family="{MONO}" font-size="10.4" fill="#FAF8F2">drone 0.98</text>'
        + "</g>"
        + f'<text x="12" y="138" font-family="{MONO}" font-size="8.6" fill="{SAGE_DEEP}">DOTA &amp; VisDrone · domain-shift</text>'
    )


def projects_svg(data):
    h = 468
    systems_n = data.get("systems") or 5

    # Piece A (top-left wide index clipping): LogTransAD
    piece_a = (
        f'<g transform="translate(36 62) rotate(-1.2)">'
        f'<g class="pop"{at(0.08)}><g class="drift"{at(1.0)}>'
        f'<rect width="474" height="184" rx="4" fill="#FFFDF8" stroke="{PAPER_EDGE}" stroke-width="1" filter="url(#prj-sh)"/>'
        f'<g transform="translate(15 15)">{_doodle_logtrans_wide()}</g>'
        # Ruled lines on right half of the index card
        f'<line x1="218" y1="62" x2="456" y2="62" stroke="{RULE}" stroke-width="1"/>'
        f'<line x1="218" y1="88" x2="456" y2="88" stroke="{RULE}" stroke-width="1"/>'
        f'<line x1="218" y1="114" x2="456" y2="114" stroke="{RULE}" stroke-width="1"/>'
        f'<line x1="218" y1="140" x2="456" y2="140" stroke="{RULE}" stroke-width="1"/>'
        f'<text x="218" y="42" font-family="{SCRIPT}" font-size="28" font-weight="600" fill="{INK}">LogTransAD</text>'
        # Tilted red rubber postal stamp
        f'<g transform="translate(344 20) rotate(4.5)">'
        f'<rect width="114" height="24" rx="3" fill="none" stroke="{CORAL_DEEP}" stroke-width="1.5"/>'
        f'<rect x="2.5" y="2.5" width="109" height="19" rx="2" fill="none" stroke="{CORAL_DEEP}" stroke-opacity="0.55" stroke-width="0.8"/>'
        f'<text x="57" y="15.5" text-anchor="middle" font-family="{MONO}" font-size="8.6" font-weight="600" fill="{CORAL_DEEP}">IEEE ISWTA 2026</text>'
        f"</g>"
        f'<text x="216" y="81" font-family="{HAND}" font-size="13.4" fill="{INK}">adaptive transformer log anomaly detection</text>'
        f'<text x="216" y="107" font-family="{HAND}" font-size="13.4" fill="{MUTED}">multi-head self-attention + entropy top-k</text>'
        f'<text x="216" y="133" font-family="{HAND}" font-size="13.4" fill="{MUTED}">benchmarked on HDFS &amp; deploy stress tests</text>'
        f'<text x="216" y="162" font-family="{MONO}" font-size="11.6" fill="{BLUE}">0.804 F1 · 0.995 recall</text>'
        + pushpin(238, 2, SAGE)
        + "</g></g></g>"
    )

    # Piece B (bottom-left torn blue engineering graph blueprint): SmartEdu Microservices
    bp_path = torn_rect_path(0, 0, 470, 174, seed=63, edges="bottom,right", amp=3.6, step=15)
    bp_grid = "".join(
        f'<line x1="{gx}" y1="0" x2="{gx}" y2="174" stroke="#3B6E9C" stroke-opacity="0.11" stroke-width="0.8"/>'
        for gx in range(18, 470, 18)
    ) + "".join(
        f'<line x1="0" y1="{gy}" x2="470" y2="{gy}" stroke="#3B6E9C" stroke-opacity="0.11" stroke-width="0.8"/>'
        for gy in range(18, 174, 18)
    )
    piece_b = (
        f'<g transform="translate(44 268) rotate(1.1)">'
        f'<g class="pop"{at(0.16)}><g class="drift"{at(1.8)}>'
        f'<path d="{bp_path}" fill="{BLUE_WASH}" filter="url(#prj-sh)"/>'
        f'<g clip-path="url(#bp-clip)">{bp_grid}</g>'
        f'<path d="{bp_path}" fill="none" stroke="#C5D5E4" stroke-width="1"/>'
        f'<rect x="18" y="18" width="50" height="18" rx="3" fill="{PAPER}" stroke="{BLUE}" stroke-opacity="0.5" stroke-width="1"/>'
        f'<text x="43" y="30.5" text-anchor="middle" font-family="{MONO}" font-size="8.8" fill="{BLUE}">SE361</text>'
        f'<text x="76" y="31" font-family="{MONO}" font-size="8.8" fill="{MUTED}">DOCKERIZED BACKEND</text>'
        f'<text x="18" y="62" font-family="{SCRIPT}" font-size="26" font-weight="600" fill="{INK}">SmartEdu Backend</text>'
        f'<text x="18" y="88" font-family="{HAND}" font-size="13.6" fill="{INK}">7 C# ASP.NET Core microservices</text>'
        f'<text x="18" y="109" font-family="{HAND}" font-size="13.5" fill="{MUTED}">unified YARP gateway, async events</text>'
        f'<text x="18" y="130" font-family="{HAND}" font-size="13.5" fill="{MUTED}">&amp; Redis distributed cache · Postgres</text>'
        f'<text x="18" y="154" font-family="{MONO}" font-size="11.2" fill="{CORAL_DEEP}">7 services · .NET · Docker</text>'
        + _doodle_smartedu_blueprint()
        + washi_tape(186, -10, 86, 18, -3, YELLOW, seed=309, striped=True)
        + "</g></g></g>"
    )

    # Piece C (right tall vertical contact sheet): Multi-VLM UAV Auto-Labeling
    voters = [
        ("Qwen3.8-27B", "worker"),
        ("Gemma-4-31B", "worker"),
        ("InternVL3.5-30B", "worker"),
    ]
    voter_svg = "".join(
        f'<path d="M20,{228 + i * 24} L24,{232 + i * 24} L31,{222 + i * 24}" fill="none" stroke="{SAGE_DEEP}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="38" y="{232 + i * 24}" font-family="{MONO}" font-size="10.4" fill="{INK}">{m}</text>'
        f'<text x="282" y="{232 + i * 24}" text-anchor="end" font-family="{HAND}" font-size="13.5" fill="{MUTED}">{role}</text>'
        for i, (m, role) in enumerate(voters)
    )
    piece_c = (
        f'<g transform="translate(542 66) rotate(1.9)">'
        f'<g class="pop"{at(0.24)}><g class="drift"{at(2.4)}>'
        f'<rect width="300" height="378" rx="4" fill="{PAPER_BUTTER}" stroke="#E3DAAC" stroke-width="1" filter="url(#prj-sh)"/>'
        f'<g transform="translate(16 16)">{_doodle_uav_contact()}</g>'
        f'<text x="18" y="191" font-family="{SCRIPT}" font-size="24.5" font-weight="600" fill="{INK}">Multi-VLM UAV Auto-Labeling</text>'
        f'<text x="18" y="210" font-family="{HAND}" font-size="13.8" fill="{MUTED}">3-tier consensus ensemble for aerial imagery</text>'
        + voter_svg
        + f'<line x1="18" y1="296" x2="282" y2="296" stroke="#DFD5A7" stroke-width="1"/>'
        + f'<text x="20" y="316" font-family="{HAND}" font-size="14.2" fill="{CORAL_DEEP}">-&gt; escalates hard cases to GLM-4.1V judge</text>'
        + f'<rect x="18" y="334" width="264" height="26" rx="4" fill="{SAGE_WASH}" stroke="{SAGE}" stroke-opacity="0.45" stroke-width="1"/>'
        + f'<text x="150" y="351" text-anchor="middle" font-family="{MONO}" font-size="10.4" fill="{SAGE_DEEP}">4-bit NF4 · Slurm HPC</text>'
        + washi_tape(-14, 10, 68, 17, -34, CORAL, seed=401)
        + washi_tape(242, -4, 66, 17, 25, SAGE, seed=402)
        + "</g></g></g>"
    )

    b = [
        f"<defs>{shadow_defs('prj')}<clipPath id='bp-clip'><path d='{bp_path}'/></clipPath></defs>",
        f'<text class="u"{at(0.04)} x="40" y="34" font-family="{BRUSH}" font-size="28" fill="{CANVAS_INK}">field dossier &amp; builds</text>',
        f'<text class="i"{at(0.14)} x="352" y="33" font-family="{HAND}" font-size="16" fill="{CANVAS_MUTED}">(3 pinned artifacts · {systems_n} public systems shipped)</text>',
        reg_mark(836, 30, size=5),
        piece_a,
        piece_b,
        piece_c,
    ]
    label = (
        "Field dossier and builds: LogTransAD (IEEE ISWTA 2026, 0.804 F1, 0.995 recall), "
        "Multi-VLM UAV Auto-Labeling (Qwen, Gemma, InternVL 4-bit ensemble on Slurm HPC), "
        "and SmartEdu Backend (7 C# ASP.NET Core microservices with YARP, RabbitMQ, Redis, Docker)."
    )
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- spread 4: spiral field log + library stamp card + commit tally note ----
def _dot_grid_and_hatch_defs():
    return (
        f'<pattern id="nb-dots" width="16" height="16" patternUnits="userSpaceOnUse">'
        f'<circle cx="8" cy="8" r="1.0" fill="{DOT}" fill-opacity="0.78"/>'
        f"</pattern>"
        f'<pattern id="pen-hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">'
        f'<line x1="0" y1="0" x2="0" y2="7" stroke="{BLUE}" stroke-opacity="0.26" stroke-width="1.4"/>'
        f"</pattern>"
    )


def _smooth_curve(pts):
    if len(pts) < 2:
        return ""
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        mx = (x0 + x1) / 2
        d.append(f"C{mx:.1f},{y0:.1f} {mx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
    return " ".join(d)


def _clock_arc_path(cx, cy, r, h_start, h_end_inclusive):
    """SVG arc path along a 24h clock dial (12pm=top, 6pm=right, 12am=bottom, 6am=left)."""
    def hr_angle(h_val):
        # 12:00 -> -pi/2, 18:00 -> 0, 0:00 -> pi/2, 6:00 -> pi
        return ((h_val - 12) % 24) / 24.0 * 2 * math.pi - math.pi / 2

    a0 = hr_angle(h_start - 0.35)
    span_hrs = ((h_end_inclusive - h_start) % 24) + 1.0 + 0.70
    a1 = a0 + (span_hrs / 24.0) * 2 * math.pi
    x0, y0 = cx + math.cos(a0) * r, cy + math.sin(a0) * r
    x1, y1 = cx + math.cos(a1) * r, cy + math.sin(a1) * r
    large = 1 if span_hrs > 12 else 0
    return f"M{x0:.1f},{y0:.1f} A{r:.1f},{r:.1f} 0 {large},1 {x1:.1f},{y1:.1f}"


def notebook_svg(data):
    """Three tactile desk objects driven 100% live from data/contributions.json."""
    h = 564
    sx, sy, sw, sh = 42, 54, 536, 482
    sheet_d = torn_rect_path(sx, sy, sw, sh, seed=94, edges="bottom,right", amp=3.8, step=15)

    days = data.get("days") or []
    ref = datetime.date.fromisoformat(days[-1]["date"]) if days else datetime.date.today()
    year = ref.year
    ym = ref.strftime("%Y-%m")
    mname = ref.strftime("%B")
    first_wd, ndays = calendar.monthrange(ref.year, ref.month)  # Mon=0..Sun=6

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
    upd_note = f"synced · {tzs}"
    if updated_raw:
        try:
            utc_dt = datetime.datetime.strptime(updated_raw.replace(" UTC", ""), "%Y-%m-%d %H:%M")
            local_dt = utc_dt + datetime.timedelta(hours=tz_off)
            upd_note = f"synced {local_dt:%b %d, %H:%M} {tzs}"
        except ValueError:
            pass

    # Spiral binding holes + wire rings along the left edge of the notebook
    spiral = []
    for k in range(10):
        hy = sy + 26 + k * 45
        spiral.append(
            f'<circle cx="{sx + 15}" cy="{hy}" r="4.6" fill="#E3DAC8" stroke="{INK}" stroke-opacity="0.20" stroke-width="1"/>'
            f'<path d="M{sx - 9},{hy - 3} C{sx - 2},{hy - 8} {sx + 10},{hy - 6} {sx + 14},{hy - 1}" fill="none" stroke="#6E6A63" stroke-width="2.0" stroke-linecap="round"/>'
            f'<path d="M{sx - 9},{hy + 2} C{sx - 2},{hy - 3} {sx + 10},{hy - 1} {sx + 14},{hy + 3}" fill="none" stroke="#9B968D" stroke-width="1.4" stroke-linecap="round"/>'
        )

    # --- Band 1 (upper sheet): Pen-hatched 12-month elevation ridge (NO bar chart!) ---
    mcounts = [0] * ref.month
    for d in days:
        if d["date"][:4] == str(year):
            idx = int(d["date"][5:7]) - 1
            if 0 <= idx < ref.month:
                mcounts[idx] += d.get("count") or 0
    max_m = max(mcounts) if mcounts else 0
    peak_i = max((i for i, c in enumerate(mcounts) if c == max_m), default=-1) if max_m > 0 else -1

    mx0, mw = sx + 46, 462
    my_base, m_plot_h = sy + 188, 86
    slot = mw / 12
    curve_pts = []
    month_ticks = []
    for i in range(12):
        cx = mx0 + i * slot + slot / 2
        is_cur = i == ref.month - 1
        op = ' opacity="0.38"' if i >= ref.month else ""
        month_ticks.append(
            f'<line x1="{cx:.1f}" y1="{my_base}" x2="{cx:.1f}" y2="{my_base + 4}" stroke="{INK}" stroke-opacity="0.35" stroke-width="1"/>'
            f'<text x="{cx:.1f}" y="{my_base + 17}" text-anchor="middle" font-family="{MONO}" font-size="10" '
            f'fill="{BLUE if is_cur else MUTED}"{op}>{"JFMAMJJASOND"[i]}</text>'
        )
        if i < ref.month:
            c = mcounts[i]
            ele = 0.0 if c == 0 else max(5.0, c / (max_m or 1) * (m_plot_h - 6))
            curve_pts.append((cx, my_base - ele))

    ridge_svg = ""
    if len(curve_pts) >= 2:
        stroke_d = _smooth_curve(curve_pts)
        area_d = f"{stroke_d} L{curve_pts[-1][0]:.1f},{my_base} L{curve_pts[0][0]:.1f},{my_base} Z"
        ridge_svg = (
            f'<path class="i"{at(0.18)} d="{area_d}" fill="{YELLOW}" fill-opacity="0.22"/>'
            f'<path class="i"{at(0.22)} d="{area_d}" fill="url(#pen-hatch)"/>'
            f'<path class="draw"{at(0.25)} pathLength="1" d="{stroke_d}" fill="none" stroke="{BLUE}" stroke-width="2.4" stroke-linecap="round"/>'
        )
        for idx_p, (px, py) in enumerate(curve_pts):
            dot_c = CORAL_DEEP if idx_p == peak_i else (BLUE if idx_p == ref.month - 1 else INK)
            ridge_svg += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{"3.3" if idx_p == peak_i else "2.2"}" fill="{dot_c}"/>'
    elif len(curve_pts) == 1:
        px, py = curve_pts[0]
        ridge_svg = f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="{BLUE}"/>'

    peak_callout = ""
    if peak_i >= 0:
        px, py = curve_pts[peak_i]
        pm_name = datetime.date(year, peak_i + 1, 1).strftime("%b")
        peak_callout = sketch_circle(px, py, 14, 12, CORAL_DEEP, sw=1.9, seed=11, delay=0.52)
        lx = min(mx0 + mw - 46, max(mx0 + 48, px - 58))
        peak_callout += (
            f'<text class="i"{at(0.56)} x="{lx:.1f}" y="{max(sy + 96, py - 14):.1f}" text-anchor="middle" '
            f'font-family="{HAND}" font-size="13.5" fill="{CORAL_DEEP}">summit: {pm_name.lower()} ({max_m:,})</text>'
        )

    best_day_callout = ""
    if best_day.get("date") and best_day.get("count"):
        try:
            bd = datetime.date.fromisoformat(best_day["date"])
            bd_txt = f"best day: {bd:%b %d} ({best_day['count']:,}!)"
        except ValueError:
            bd_txt = f"best day: {best_day['date']} ({best_day['count']:,}!)"
        best_day_callout = (
            f'<text x="{mx0 + mw}" y="{sy + 32}" text-anchor="end" font-family="{HAND}" font-size="14.2" fill="{CORAL_DEEP}">★ {escape(bd_txt)}</text>'
        )

    # --- Band 2a (lower-left sheet): Hobonichi 7-column calendar stamp tracker ---
    mdays = {d["date"]: d.get("count") or 0 for d in days if d["date"].startswith(ym)}
    m_total = sum(mdays.values())
    nz_m = sorted(v for v in mdays.values() if v > 0)
    m_cuts = [nz_m[int(len(nz_m) * q)] for q in (0.33, 0.72)] if nz_m else [1, 5]
    d_peak = max(nz_m) if nz_m else 0

    cal_x, cal_y = sx + 46, sy + 266
    cell_w, cell_h = 31.0, 23.0
    cal_els = [
        f'<text x="{cal_x + c * cell_w + cell_w / 2:.1f}" y="{cal_y - 7}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="8.8" fill="{MUTED}">{"MTWTFSS"[c]}</text>'
        for c in range(7)
    ]
    for day_n in range(1, ndays + 1):
        pos = first_wd + (day_n - 1)
        r_i, c_i = divmod(pos, 7)
        cx = cal_x + c_i * cell_w + cell_w / 2
        cy = cal_y + r_i * cell_h + cell_h / 2
        ds = f"{ym}-{day_n:02d}"
        cnt = mdays.get(ds, 0)
        future = ds not in mdays
        if cnt == 0:
            op = "0.28" if future else "0.65"
            cal_els.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7.2" fill="none" stroke="{EMPTY}" stroke-width="1" opacity="{op}"/>'
                f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-family="{MONO}" font-size="7.8" fill="{MUTED}" opacity="{op}">{day_n}</text>'
            )
        else:
            if cnt == d_peak:
                bg_c, fg_c = CORAL_DEEP, "#FAF8F2"
            elif cnt > m_cuts[1]:
                bg_c, fg_c = BLUE, "#FAF8F2"
            elif cnt > m_cuts[0]:
                bg_c, fg_c = SAGE_DEEP, "#FAF8F2"
            else:
                bg_c, fg_c = PAPER_BUTTER, INK
            ring = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="10.2" fill="none" stroke="{CORAL_DEEP}" stroke-width="1.2"/>' if cnt == d_peak else ""
            cal_els.append(
                f'<g><circle cx="{cx:.1f}" cy="{cy:.1f}" r="8.2" fill="{bg_c}" stroke="{INK}" stroke-opacity="0.16" stroke-width="0.8"/>'
                f"{ring}"
                f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-family="{MONO}" font-size="7.8" fill="{fg_c}">{day_n}</text>'
                f"<title>{cnt} on {ds}</title></g>"
            )

    tz = datetime.timezone(datetime.timedelta(hours=tz_off))
    ev_map = {"commit": "commits", "pr": "pull_requests", "review": "reviews", "issue": "issues", "repo": "repos", "other": "other"}
    ym_events = [e for e in (data.get("month_events") or []) if _local_date(e[0], tz).startswith(ym)]
    m_cfg = data.get("month") or {}
    if m_cfg.get("month") == ym and m_cfg.get("counts"):
        leg_counts = dict(m_cfg["counts"])
    else:
        by_t = type_counts({**data, "month_events": ym_events}, ym, m_total)
        leg_counts = {ev_map[k]: v for k, v in by_t.items() if k in ev_map}

    parts_txt = [f"{leg_counts.get(k, 0):,} {lbl}" for k, lbl in (("commits", "commits"), ("pull_requests", "PRs"), ("issues", "issues")) if leg_counts.get(k, 0) > 0]
    month_summary = " · ".join(parts_txt) if parts_txt else f"quiet month in {mname.lower()} so far"
    monthly_list = {x["month"]: x["count"] for x in (stats.get("monthly") or [])}
    prev_ym = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    prev_name = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%b")
    prev_tot = monthly_list.get(prev_ym)
    prev_str = f"compared to {prev_tot:,} in {prev_name}" if prev_tot is not None else ""

    cal_foot_y = sy + 428

    # --- Band 2b (lower-right sheet): 24h circadian radial clock dial ---
    hours = list(data.get("hours") or [])
    if sum(hours) == 0 and data.get("week_hours"):
        hours = [sum(row[hr] for row in data["week_hours"]) for hr in range(24)]
    if len(hours) < 24:
        hours = (hours + [0] * 24)[:24]
    total_hr = sum(hours)
    part = busiest_part({"hours": hours}) if total_hr > 0 else "late nights"
    grid, _, _ = week_grid(data) if (data.get("week_hours") or days) else ([[0] * 24 for _ in range(7)], "", "")
    bwd, bhr = max(((wd, hr) for wd in range(7) for hr in range(24)), key=lambda wh: grid[wh[0]][wh[1]])

    dcx, dcy, dr = sx + 414, sy + 324, 52.0
    r_inner = 16.5
    part_hrs = PARTS[part]
    h_arc = ""
    if total_hr > 0:
        arc_d = _clock_arc_path(dcx, dcy, (r_inner + dr) / 2 + 3, part_hrs[0], part_hrs[-1])
        h_arc = f'<path d="{arc_d}" fill="none" stroke="{YELLOW}" stroke-opacity="0.48" stroke-width="33" stroke-linecap="round"/>'

    max_hr = max(hours) or 1
    spokes = []
    for hr in range(24):
        ang = ((hr - 12) % 24) / 24.0 * 2 * math.pi - math.pi / 2
        cnt = hours[hr]
        len_r = 2.0 if cnt == 0 else max(4.5, (cnt / max_hr) * (dr - r_inner - 4))
        x0 = dcx + math.cos(ang) * r_inner
        y0 = dcy + math.sin(ang) * r_inner
        x1 = dcx + math.cos(ang) * (r_inner + len_r)
        y1 = dcy + math.sin(ang) * (r_inner + len_r)
        is_part = hr in part_hrs
        col = CORAL_DEEP if (hr == bhr and cnt > 0) else (BLUE if is_part else INK)
        op = "0.95" if (is_part or hr == bhr) else "0.42"
        spokes.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{col}" stroke-opacity="{op}" stroke-width="2.3" stroke-linecap="round"/>'
        )
        if cnt > 0:
            spokes.append(f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="{"2.4" if hr == bhr else "1.6"}" fill="{col}"><title>{cnt:,} at {hour_label(hr)}</title></circle>')

    dial_labels = (
        f'<text x="{dcx:.1f}" y="{dcy - dr - 7:.1f}" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{MUTED}">noon</text>'
        f'<text x="{dcx + dr + 7:.1f}" y="{dcy + 3:.1f}" font-family="{MONO}" font-size="8.6" fill="{MUTED}">6pm</text>'
        f'<text x="{dcx:.1f}" y="{dcy + dr + 14:.1f}" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{MUTED}">12am</text>'
        f'<text x="{dcx - dr - 7:.1f}" y="{dcy + 3:.1f}" text-anchor="end" font-family="{MONO}" font-size="8.6" fill="{MUTED}">6am</text>'
    )
    if total_hr > 0:
        awake_main = f"mostly {part} ({tzs})"
        awake_sub = f"peak: {WEEKDAYS[bwd][:3].lower()} · {hour_label(bhr)}"
    else:
        awake_main = f"no timed contributions yet ({tzs})"
        awake_sub = ""
    awake_txt = f"{awake_main} {awake_sub}".strip()

    # --- Right Object 1: Kraft Library Checkout / Stamp Card (live totals) ---
    lib_card = (
        f'<g transform="translate(602 58) rotate(2.1)">'
        f'<g class="pop"{at(0.14)}>'
        f'<rect width="238" height="190" rx="4" fill="{PAPER_KRAFT}" stroke="#D8C9AE" stroke-width="1.2" filter="url(#nb-sh)"/>'
        f'<rect x="12" y="12" width="214" height="166" fill="none" stroke="{INK}" stroke-opacity="0.20" stroke-width="1"/>'
        f'<line x1="12" y1="38" x2="226" y2="38" stroke="{INK}" stroke-opacity="0.22" stroke-width="1"/>'
        f'<line x1="12" y1="84" x2="226" y2="84" stroke="{INK}" stroke-opacity="0.16" stroke-width="1"/>'
        f'<line x1="12" y1="130" x2="226" y2="130" stroke="{INK}" stroke-opacity="0.16" stroke-width="1"/>'
        f'<line x1="124" y1="38" x2="124" y2="178" stroke="{INK}" stroke-opacity="0.16" stroke-width="1"/>'
        f'<text x="119" y="29" text-anchor="middle" font-family="{MONO}" font-size="9.2" letter-spacing="1.1" fill="{MUTED}">CHECKOUT · {year} STATS</text>'
        # Row 1: total contributions
        f'<text x="22" y="65" font-family="{MONO}" font-size="9" fill="{MUTED}">CONTRIBUTIONS</text>'
        f'<text x="175" y="70" text-anchor="middle" font-family="{SCRIPT}" font-size="28" font-weight="600" fill="{SAGE_DEEP}">{total:,}</text>'
        # Row 2: streak
        f'<text x="22" y="111" font-family="{MONO}" font-size="9" fill="{MUTED}">STREAK</text>'
        f'<text x="175" y="116" text-anchor="middle" font-family="{SCRIPT}" font-size="28" font-weight="600" fill="{CORAL_DEEP}">{streak} days</text>'
        # Row 3: active days
        f'<text x="22" y="157" font-family="{MONO}" font-size="9" fill="{MUTED}">ACTIVE DAYS</text>'
        f'<text x="175" y="162" text-anchor="middle" font-family="{SCRIPT}" font-size="28" font-weight="600" fill="{BLUE}">{active_days}</text>'
        + washi_tape(82, -9, 74, 17, -4, SAGE, seed=611, striped=True)
        + "</g></g>"
    )

    # --- Right Object 2: Pinned Yellow Commit Margin Tally Pad ---
    words_sorted = _clean_words(data.get("words") or [])
    tally_els = []
    if words_sorted:
        top3 = words_sorted[:3]
        rest = words_sorted[3:12]
        t_cols = (CORAL_DEEP, BLUE, SAGE_DEEP)
        for idx, (w_txt, cnt) in enumerate(top3):
            ry = 62 + idx * 27
            tally_els.append(
                f'<text x="20" y="{ry}" font-family="{SCRIPT}" font-size="22" font-weight="600" fill="{t_cols[idx]}">{escape(w_txt)}</text>'
                f'<text x="218" y="{ry - 2}" text-anchor="end" font-family="{MONO}" font-size="10.2" fill="{MUTED}">x{cnt}</text>'
                f'<line x1="18" y1="{ry + 6}" x2="220" y2="{ry + 6}" stroke="#E5DCAC" stroke-width="0.9"/>'
            )
        # Loose margin words below top 3
        wx, wy = 20.0, 148.0
        w_cols = (INK, BLUE, YELLOW_DEEP, SAGE_DEEP, CORAL_DEEP)
        for j, (w_txt, _) in enumerate(rest):
            w_px = _word_w(w_txt, 16) + 12
            if wx + w_px > 224:
                wx = 20.0
                wy += 24.0
                if wy > 202:
                    break
            tally_els.append(
                f'<text x="{wx:.1f}" y="{wy:.1f}" font-family="{HAND}" font-size="15.5" fill="{w_cols[j % len(w_cols)]}">#{escape(w_txt)}</text>'
            )
            wx += w_px + 6
    else:
        tally_els.append(f'<text x="20" y="96" font-family="{HAND}" font-size="17" fill="{MUTED}">no commit words yet</text>')

    word_pad = (
        f'<g transform="translate(596 278) rotate(-1.9)">'
        f'<g class="pop"{at(0.22)}>'
        f'<rect width="240" height="228" rx="3" fill="{PAPER_BUTTER}" stroke="#E2D9A8" stroke-width="1" filter="url(#nb-sh)"/>'
        f'<text x="20" y="32" font-family="{MONO}" font-size="9.2" letter-spacing="1.0" fill="{MUTED}">COMMIT WORD TALLY</text>'
        + "".join(tally_els)
        + f'<text x="20" y="214" font-family="{HAND}" font-size="12.2" fill="{MUTED}">(this month\'s git log messages)</text>'
        + pushpin(120, 4, CORAL)
        + "</g></g>"
    )

    b = [
        f"<defs>{shadow_defs('nb')}{_dot_grid_and_hatch_defs()}<clipPath id='nb-clip'><path d='{sheet_d}'/></clipPath></defs>",
        f'<text class="u"{at(0.04)} x="44" y="32" font-family="{BRUSH}" font-size="28" fill="{CANVAS_INK}">lab log &amp; circadian rhythm</text>',
        f'<text class="i"{at(0.12)} x="836" y="31" text-anchor="end" font-family="{MONO}" font-size="10.2" fill="{CANVAS_MUTED}">{escape(upd_note)}</text>',
        # Spiral-bound dot-grid sheet on left/center
        f'<g transform="translate({sx + sw / 2:.1f} {sy + sh / 2:.1f}) rotate(-0.6) translate({-(sx + sw / 2):.1f} {-(sy + sh / 2):.1f})">',
        f'<path d="{sheet_d}" fill="{PAPER}" filter="url(#nb-sh)"/>',
        f'<g clip-path="url(#nb-clip)">',
        f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="url(#nb-dots)"/>',
        paper_specks(sx, sy, sw, sh, seed=79, count=52),
        "</g>",
        f'<path d="{sheet_d}" fill="none" stroke="{PAPER_EDGE}" stroke-width="1"/>',
        "".join(spiral),
        # Upper ridge chart
        f'<text x="{mx0}" y="{sy + 32}" font-family="{SCRIPT}" font-size="24" font-weight="600" fill="{INK}">{year} commit elevation</text>',
        f'<text x="{mx0}" y="{sy + 82}" font-family="{MONO}" font-size="9.2" letter-spacing="0.9" fill="{MUTED}">JAN -&gt; DEC RIDGE TRAIL</text>',
        best_day_callout,
        f'<line x1="{mx0}" y1="{my_base}" x2="{mx0 + mw}" y2="{my_base}" stroke="{INK}" stroke-opacity="0.32" stroke-width="1.2"/>',
        ridge_svg,
        "".join(month_ticks),
        peak_callout,
        # Dashed divider across sheet
        f'<line x1="{mx0}" y1="{sy + 220}" x2="{mx0 + mw}" y2="{sy + 220}" stroke="{MUTED}" stroke-opacity="0.26" stroke-width="1" stroke-dasharray="4 4"/>',
        # Lower-left Hobonichi monthly punch card
        f'<text x="{cal_x}" y="{sy + 242}" font-family="{MONO}" font-size="9.2" letter-spacing="0.9" fill="{MUTED}">{escape(mname.upper())} HABIT STAMPS ({m_total:,})</text>',
        "".join(cal_els),
        f'<text x="{cal_x}" y="{cal_foot_y:.1f}" font-family="{HAND}" font-size="13.4" fill="{INK}">{escape(month_summary)}</text>',
        (f'<text x="{cal_x}" y="{cal_foot_y + 18:.1f}" font-family="{MONO}" font-size="9.2" fill="{MUTED}">{escape(prev_str)}</text>' if prev_str else ""),
        # Vertical dashed column separator
        f'<line x1="{sx + 292}" y1="{sy + 234}" x2="{sx + 292}" y2="{sy + 454}" stroke="{MUTED}" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="3 4"/>',
        # Lower-right 24h circadian clock dial
        f'<text x="{dcx:.1f}" y="{sy + 242}" text-anchor="middle" font-family="{MONO}" font-size="9.2" letter-spacing="0.9" fill="{MUTED}">24H CIRCADIAN DIAL</text>',
        h_arc,
        f'<circle cx="{dcx:.1f}" cy="{dcy:.1f}" r="{dr:.1f}" fill="none" stroke="{INK}" stroke-opacity="0.22" stroke-width="1.1" stroke-dasharray="3 3"/>',
        f'<circle cx="{dcx:.1f}" cy="{dcy:.1f}" r="{r_inner:.1f}" fill="{PAPER_BUTTER}" stroke="{INK}" stroke-opacity="0.28" stroke-width="1"/>',
        "".join(spokes),
        dial_labels,
        f'<text x="{dcx:.1f}" y="{cal_foot_y:.1f}" text-anchor="middle" font-family="{HAND}" font-size="13.6" fill="{INK}">{escape(awake_main)}</text>',
        (f'<text x="{dcx:.1f}" y="{cal_foot_y + 18:.1f}" text-anchor="middle" font-family="{MONO}" font-size="9.2" fill="{CORAL_DEEP}">{escape(awake_sub)}</text>' if awake_sub else ""),
        "</g>",
        # Right overlapping objects
        lib_card,
        word_pad,
    ]
    label = (
        f"Lab log {year}: {total:,} contributions, {streak}-day streak, {active_days} active days. "
        f"{mname}: {m_total:,}. {awake_txt}."
    )
    return svg(W, h, "".join(b), ["mansalva", "indie", "caveat", "mono"], label)


# ---- spread 5: sketched paper-plane trail & torn tape sign-off --------------
def footer_svg(data):
    h = 98
    tape_d = tape_strip_path(328, 30, seed=909, teeth=4)
    b = [
        f"<defs>{shadow_defs('ftr')}</defs>",
        # Hand-drawn dashed flight loop leading to a sketched paper airplane
        f'<path class="i"{at(0.08)} d="M58,64 C112,32 152,82 198,54 C216,43 226,45 238,48" '
        f'fill="none" stroke="{CANVAS_MUTED}" stroke-width="1.5" stroke-dasharray="4 4" stroke-linecap="round"/>',
        f'<g transform="translate(244 36) rotate(-10)"><g class="glide"{at(0.5)}>',
        f'<polygon points="0,12 28,2 18,24 12,15" fill="none" stroke="{CANVAS_ACCENT}" stroke-width="1.8" stroke-linejoin="round"/>',
        f'<line x1="28" y1="2" x2="12" y2="15" stroke="{CANVAS_ACCENT}" stroke-width="1.4"/>',
        "</g></g>",
        # Center tilted masking-tape colophon
        f'<g transform="translate(286 35) rotate(-0.9)">',
        f'<path d="{tape_d}" fill="{PAPER_BUTTER}" stroke="{INK}" stroke-opacity="0.16" stroke-width="1" filter="url(#ftr-sh-sm)"/>',
        f'<text x="164" y="19.5" text-anchor="middle" font-family="{MONO}" font-size="10.2" fill="{INK}">eof · auto-sketched hourly from git logs</text>',
        "</g>",
        # Right handwritten brush signature on transparent canvas (flips ink for dark mode)
        f'<text class="u"{at(0.14)} x="634" y="57" font-family="{BRUSH}" font-size="22" fill="{CANVAS_INK}">catch you in the commits!</text>',
        reg_mark(36, 48, size=4.5),
    ]
    label = "EOF — auto-sketched hourly from git logs. Catch you in the commits!"
    return svg(W, h, "".join(b), ["mansalva", "mono"], label)


# ---- shared data helpers ----------------------------------------------------
def _local_date(stamp, tz):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz).date().isoformat()


def _word_w(word, fs):
    return sum(0.30 if ch in "ilfjrt.,-!" else 0.66 if ch in "mwMW" else 0.48 for ch in word) * fs


def _clean_words(raw_words):
    return sorted(((w, c) for w, c in raw_words if w and w.isascii()), key=lambda kv: -kv[1])


def year_total(data):
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else ""
    return sum(d["count"] or 0 for d in days if d["date"][:4] == year)


def year_days(data):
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
        pic("intro.svg", f"{DISPLAY_NAME} ({HANDLE}), {TAGLINE}. {SUBTITLE}.") + "<br>",
        f'<p align="center">{stamp_html}</p>',
        pic("toolbox.svg", "Tools and stack stickers: Antigravity, Claude, Python, PyTorch, TypeScript, JavaScript, C#/.NET, Swift, Docker, PostgreSQL, Redis, RabbitMQ.") + "<br>",
        "<br>",
        pic("projects.svg", "Field dossier: LogTransAD (IEEE ISWTA 2026), Multi-VLM UAV Auto-Labeling on Slurm HPC, and SmartEdu Microservices.") + "<br>",
        "<br>",
        pic("notebook.svg", f"Lab log {year}: {total:,} contributions, {streak}-day streak, elevation ridge, monthly habit stamps, 24h circadian dial, and commit word tally.") + "<br>",
        pic("footer.svg", "EOF — auto-sketched hourly from git logs. Catch you in the commits!"),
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
        write(f"intro{sfx}.svg", intro_svg(data))
        write(f"toolbox{sfx}.svg", toolbox_svg(data))
        write(f"projects{sfx}.svg", projects_svg(data))
        write(f"notebook{sfx}.svg", notebook_svg(data))
        write(f"footer{sfx}.svg", footer_svg(data))
        for lbl, _, skey in LINK_STAMPS:
            write(f"stamp-{stamp_slug(lbl)}{sfx}.svg", stamp_svg(lbl, skey))
    readme_block(data)


use_theme("light")

if __name__ == "__main__":
    main()
