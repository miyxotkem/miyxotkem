#!/usr/bin/env python3
"""
Render the profile README's Minimal Zine + Punch-card Receipt SVGs into cards/,
and refresh the generated block in README.md.

Every SVG has a transparent canvas (only physical paper pieces — notes, tiles,
stickers, carousel cards, and the thermal receipt — carry fills), ships in a
light/dark pair (name.svg, name-dark.svg) selected via <picture>, embeds SIL OFL
fonts and pre-cut portrait PNGs as data URIs, and uses zero scripts or external
requests. Standard library only.

Live numbers come from data/contributions.json (fetch_contributions.py).

    python scripts/render_cards.py
"""
import base64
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
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
ASSETS = os.path.join(ROOT, ".github", "assets")
README = os.path.join(ROOT, "README.md")

# ---- content -----------------------------------------------------------------
FIRST, LAST = "Thinh Phat", "Ho"
EYEBROW = "SOFTWARE ENGINEERING @ UIT"
TAGLINE = "builds machines that see"
LINK_URL = "https://thinhphatho.pages.dev/"
RESUME_URL = "https://github.com/miyxotkem/miyxotkem/blob/HEAD/resume.pdf"
EMAIL_URL = "mailto:hothinhphat06@gmail.com"

PILLS = [
    ("portfolio", "thinhphatho.pages.dev", LINK_URL, "cream"),
    ("resume", "resume.pdf", RESUME_URL, "sage"),
    ("email", "hothinhphat06@gmail.com", EMAIL_URL, "cream"),
]

FOOTER_LINKS = [
    ("portfolio", LINK_URL),
    ("resume", RESUME_URL),
    ("uit projects", "https://github.com/miyxotkem-uit"),
    ("mods", "https://github.com/miyxotkem-mods"),
    ("email", EMAIL_URL),
    ("uit email", "mailto:24521293@gm.uit.edu.vn"),
]

TOOLS = [
    ("python", "Python"),
    ("pytorch", "PyTorch"),
    ("vlm", "HF / VLMs"),
    ("ts", "TypeScript"),
    ("js", "JavaScript"),
    ("dotnet", "C# / .NET"),
    ("docker", "Docker"),
    ("postgres", "Postgres"),
]

CAROUSEL_ITEMS = [
    ("uav", "multi-vlm uav", "qwen · gemma · internvl", "auto-labeling pipeline", "CORAL"),
    ("smartedu", "smartedu", "7 services · yarp", "rabbitmq · redis · docker", "SAGE"),
    ("datathon", "myinsight datathon", "team leader · ftu 2026", "uit-tradaocamsa", "MUSTARD"),
    ("uit", "uit projects", "miyxotkem-uit", "coursework & systems", "SAGE"),
    ("mods", "mods", "miyxotkem-mods", "tweaks & experiments", "CORAL"),
]

PARTS = {
    "late nights": [22, 23, 0, 1, 2, 3, 4],
    "mornings": [5, 6, 7, 8, 9, 10, 11],
    "afternoons": [12, 13, 14, 15, 16, 17],
    "evenings": [18, 19, 20, 21],
}

# ---- themes ------------------------------------------------------------------
# Ink/doodles directly on transparent SVG flip sharply from charcoal (#2E2924)
# on GitHub Light (#ffffff) to butter cream (#FBF6D6) on GitHub Dark (#0d1117).
THEMES = {
    "light": dict(
        INK="#2E2924",
        PAPER_INK="#2E2924",
        MUTED="#6A6156",
        PAPER="#FAF8F2",
        CREAM="#FBF6D6",
        PAPER_EDGE="#DFD6C3",
        TILE="#FAF8F2",
        RULE="#CFC4B0",
        SAGE="#8A9A7B",
        SAGE_SOFT="#DDE4D5",
        SAGE_TEXT="#48573C",      # WCAG AA on cream/white
        CORAL="#D97757",
        CORAL_TEXT="#B35334",     # WCAG AA on cream/white
        MUSTARD="#E4B54B",
        MUSTARD_SOFT="#F7EAC2",
        MUSTARD_TEXT="#825E0E",   # WCAG AA on cream/white
        SLATE="#5D7C99",
        SHADOW="#2E2924",
        SHADOW_OP="0.11",
        TAPE_OP="0.62",
        DOT_OP="0.24",
        PUNCH_BG="#EBE4D6",
    ),
    "dark": dict(
        INK="#FBF6D6",
        PAPER_INK="#FBF6D6",
        MUTED="#C8BEA8",
        PAPER="#23201C",
        CREAM="#2E2921",
        PAPER_EDGE="#474036",
        TILE="#24211D",
        RULE="#52493E",
        SAGE="#8A9A7B",
        SAGE_SOFT="#2F3829",
        SAGE_TEXT="#B7C9A5",      # WCAG AA on dark/paper
        CORAL="#E68B6B",
        CORAL_TEXT="#F09C7E",     # WCAG AA on dark/paper
        MUSTARD="#E4B54B",
        MUSTARD_SOFT="#3A3120",
        MUSTARD_TEXT="#F0CA6C",   # WCAG AA on dark/paper
        SLATE="#84A8C7",
        SHADOW="#000000",
        SHADOW_OP="0.38",
        TAPE_OP="0.48",
        DOT_OP="0.18",
        PUNCH_BG="#0D1117",
    ),
}
THEME = "light"


def use_theme(name):
    """Switch module-level colour tokens to the named theme."""
    global THEME
    THEME = name
    globals().update(THEMES[name])


W = 880

BRUSH = "Mansalva, Georgia, serif"
HAND = "'Indie Flower', Georgia, cursive"
SANS = "Geist, system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "brush": ("Mansalva", "normal", 400, "mansalva-latin-400-normal.woff"),
    "hand": ("Indie Flower", "normal", 400, "indie-flower-latin-400-normal.woff"),
    "sans": ("Geist", "normal", 400, "geist-sans-latin-400-normal.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-sans-latin-600-normal.woff"),
    "mono": ("Geist Mono", "normal", 400, "geist-mono-latin-400-normal.woff"),
}

BASE_CSS = """
@keyframes sticker-wobble{0%,100%{transform:rotate(-2deg) translateY(0)}50%{transform:rotate(2.2deg) translateY(-3px)}}
@keyframes twinkle{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.45;transform:scale(.86)}}
@keyframes marquee{from{transform:translateX(0)}to{transform:translateX(-50%)}}
@keyframes fade-in{from{opacity:.92;transform:translateY(5px)}to{opacity:1;transform:none}}
@keyframes stamp-settle{0%{opacity:1;transform:rotate(-8.5deg) scale(1.08)}70%{opacity:1;transform:rotate(-6.6deg) scale(.99)}100%{opacity:1;transform:rotate(-7deg) scale(1)}}
.wobble{transform-box:fill-box;transform-origin:center;animation:sticker-wobble 5.5s ease-in-out infinite}
.twinkle{transform-box:fill-box;transform-origin:center;animation:twinkle 3.2s ease-in-out infinite}
.fade-in{animation:fade-in .6s cubic-bezier(.2,.7,.2,1) both}
.stamp{transform-box:fill-box;transform-origin:center;transform:rotate(-7deg);animation:stamp-settle .7s cubic-bezier(.2,.8,.2,1) both}
.car-track{display:inline;animation:marquee 36s linear infinite}
.car-static{display:none}
@media (prefers-reduced-motion: reduce){
  .wobble,.twinkle,.fade-in,.stamp{animation:none!important;opacity:1!important;transform:none!important}
  .stamp{transform:rotate(-7deg)!important}
  .car-track{display:none!important;animation:none!important}
  .car-static{display:inline!important}
}
"""

_font_cache = {}
_asset_cache = {}


def font_css(keys):
    parts = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        if fn not in _font_cache:
            with open(os.path.join(FONTS, fn), "rb") as f:
                _font_cache[fn] = base64.b64encode(f.read()).decode()
        parts.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{_font_cache[fn]}) format('woff')}}"
        )
    return "".join(parts)


def asset_data_uri(filename):
    if filename not in _asset_cache:
        with open(os.path.join(ASSETS, filename), "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        _asset_cache[filename] = f"data:image/png;base64,{b64}"
    return _asset_cache[filename]


def svg(w, h, body, fonts, label, extra_css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{font_css(fonts)}{BASE_CSS}{extra_css}</style>{body}</svg>"
    )


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


def shadow_filter(fid, dy=5, blur=6):
    return (
        f'<filter id="{fid}" x="-15%" y="-18%" width="130%" height="145%">'
        f'<feDropShadow dx="0" dy="{dy}" stdDeviation="{blur}" '
        f'flood-color="{SHADOW}" flood-opacity="{SHADOW_OP}"/>'
        f"</filter>"
    )


def paper_grain_pattern(pid):
    return (
        f'<pattern id="{pid}" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="4" cy="6" r="0.65" fill="{MUTED}" opacity="0.16"/>'
        f'<circle cx="15" cy="12" r="0.55" fill="{MUTED}" opacity="0.12"/>'
        f'<circle cx="9" cy="20" r="0.6" fill="{MUTED}" opacity="0.14"/>'
        f'<circle cx="21" cy="4" r="0.5" fill="{MUTED}" opacity="0.10"/>'
        f"</pattern>"
    )


def halftone_cluster(cx, cy, cols, rows, step, max_r, color, opacity):
    dots = []
    for r in range(rows):
        for c in range(cols):
            dx = (c - (cols - 1) / 2) * step
            dy = (r - (rows - 1) / 2) * step
            dist = math.hypot(dx, dy)
            max_d = math.hypot(cols * step / 2, rows * step / 2) or 1
            rad = max_r * max(0.22, 1.0 - (dist / max_d) * 0.82)
            dots.append(
                f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="{rad:.2f}" '
                f'fill="{color}" opacity="{opacity}"/>'
            )
    return "".join(dots)


def sparkle(cx, cy, r, color, cls=""):
    ca = f' class="{cls}"' if cls else ""
    d = (
        f"M{cx:.1f},{cy - r:.1f} Q{cx:.1f},{cy:.1f} {cx + r:.1f},{cy:.1f} "
        f"Q{cx:.1f},{cy:.1f} {cx:.1f},{cy + r:.1f} Q{cx:.1f},{cy:.1f} {cx - r:.1f},{cy:.1f} "
        f"Q{cx:.1f},{cy:.1f} {cx:.1f},{cy - r:.1f} Z"
    )
    return f'<path{ca} d="{d}" fill="{color}"/>'


def wavy_underline(x0, x1, y, color, amp=2.2, step=14):
    pts = [f"M{x0:.1f},{y:.1f}"]
    x = x0
    flip = 1
    while x < x1:
        nx = min(x1, x + step)
        mx = (x + nx) / 2
        pts.append(f"Q{mx:.1f},{y + flip * amp:.1f} {nx:.1f},{y:.1f}")
        x = nx
        flip = -flip
    return (
        f'<path d="{" ".join(pts)}" fill="none" stroke="{color}" '
        f'stroke-width="2.4" stroke-linecap="round" opacity="0.88"/>'
    )


def torn_rect_path(x, y, w, h, seed=7, amp=4.0, step=18):
    """Deterministic hand-torn paper polygon path around all four edges."""
    rng = random.Random(seed)
    pts = []
    # Top edge (left -> right)
    n_x = max(4, int(w / step))
    for i in range(n_x + 1):
        px = x + w * i / n_x
        py = y + (0 if i in (0, n_x) else rng.uniform(-amp, amp))
        pts.append((px, py))
    # Right edge (top -> bottom)
    n_y = max(4, int(h / step))
    for i in range(1, n_y + 1):
        px = x + w + (0 if i == n_y else rng.uniform(-amp, amp))
        py = y + h * i / n_y
        pts.append((px, py))
    # Bottom edge (right -> left)
    for i in range(1, n_x + 1):
        px = x + w * (n_x - i) / n_x
        py = y + h + (0 if i == n_x else rng.uniform(-amp, amp))
        pts.append((px, py))
    # Left edge (bottom -> top)
    for i in range(1, n_y):
        px = x + rng.uniform(-amp, amp)
        py = y + h * (n_y - i) / n_y
        pts.append((px, py))
    head = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    tail = "".join(f"L{px:.1f},{py:.1f}" for px, py in pts[1:])
    return f"{head}{tail}Z"


def zigzag_receipt_path(x, y, w, h, tooth_w=14, tooth_h=7):
    """Thermal receipt rectangle with crisp serrated zig-zag top and bottom edges."""
    n = max(6, round(w / tooth_w))
    tw = w / n
    segs = [f"M{x:.1f},{y + tooth_h:.1f}"]
    for i in range(n):
        segs.append(f"L{x + (i + 0.5) * tw:.1f},{y:.1f}")
        segs.append(f"L{x + (i + 1) * tw:.1f},{y + tooth_h:.1f}")
    segs.append(f"L{x + w:.1f},{y + h - tooth_h:.1f}")
    for i in range(n):
        rx = x + w - (i + 0.5) * tw
        lx = x + w - (i + 1) * tw
        segs.append(f"L{rx:.1f},{y + h:.1f}")
        segs.append(f"L{lx:.1f},{y + h - tooth_h:.1f}")
    segs.append("Z")
    return "".join(segs)


# ---- data helpers ------------------------------------------------------------
def busiest_part(data):
    """Key of PARTS with the most contributions per hour in data['hours']."""
    hours = data.get("hours") or [0] * 24
    return max(PARTS, key=lambda p: sum(hours[h] for h in PARTS[p] if h < len(hours)) / len(PARTS[p]))


def year_total(data):
    """Contributions in the calendar year of the latest day."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else ""
    return sum(d["count"] or 0 for d in days if d["date"][:4] == year)


def _clean_words(raw_words):
    """Keep ASCII words so Latin-only Geist Mono never falls back to system glyphs."""
    return sorted(((w, c) for w, c in raw_words if w and w.isascii()), key=lambda kv: (-kv[1], kv[0]))


def _format_updated(data):
    tz_off = data.get("tz_offset", 7)
    raw = (data.get("updated") or "").strip()
    if raw:
        try:
            utc_dt = datetime.datetime.strptime(raw.replace(" UTC", ""), "%Y-%m-%d %H:%M")
            local_dt = utc_dt + datetime.timedelta(hours=tz_off)
            return local_dt.strftime("%b %d").upper()
        except ValueError:
            pass
    return datetime.date.today().strftime("%b %d").upper()


def _monthly_series(data):
    """Twelve Jan..Dec totals for the latest year in data['days']."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    counts = [0] * 12
    for d in days:
        if d["date"][:4] == year:
            m = int(d["date"][5:7]) - 1
            if 0 <= m < 12:
                counts[m] += d.get("count") or 0
    return year, counts


# ---- 1. header ---------------------------------------------------------------
def header_card(data):
    h = 238
    sticker_uri = asset_data_uri("portrait-sticker.png")
    body = [
        f"<defs>{shadow_filter('hdr-sh', dy=6, blur=7)}</defs>",
        # Subtle corner halftone accents
        halftone_cluster(76, 52, 6, 4, 15, 4.4, SAGE, DOT_OP),
        halftone_cluster(W - 76, h - 46, 6, 4, 15, 4.4, MUSTARD, DOT_OP),
        # Tiny floating sparkles
        sparkle(162, 178, 8, CORAL, "twinkle"),
        sparkle(572, 46, 7, MUSTARD, "twinkle"),
        sparkle(812, 62, 6, SAGE),
        # Centered brush title block (shifted left slightly to balance portrait sticker)
        '<g class="fade-in">',
        f'<text x="358" y="110" text-anchor="middle" font-family="{BRUSH}" font-size="74" '
        f'fill="{INK}">hey, i&#39;m phat!</text>',
        wavy_underline(178, 538, 134, CORAL, amp=2.6, step=18),
        f'<text x="358" y="168" text-anchor="middle" font-family="{HAND}" font-size="22" '
        f'fill="{MUTED}">thinh phat ho · {escape(TAGLINE)}</text>',
        f'<text x="358" y="196" text-anchor="middle" font-family="{MONO}" font-size="11.5" '
        f'letter-spacing="1.2" fill="{SAGE_TEXT}">software engineering @ uit · hcmc</text>',
        "</g>",
        # Die-cut sticker portrait with gentle idle wobble
        '<g transform="translate(618 35)">'
        '<g class="wobble">'
        f'<image href="{sticker_uri}" width="166" height="163" filter="url(#hdr-sh)"/>'
        "</g>"
        "</g>",
    ]
    label = f"hey, i'm phat! {FIRST} {LAST}, {TAGLINE}. {EYEBROW}."
    return svg(W, h, "".join(body), ["brush", "hand", "mono"], label)


# ---- 1b. minimal flat pills --------------------------------------------------
def _pill_icon(kind, color):
    if kind == "portfolio":
        return (
            f'<circle cx="0" cy="0" r="6.5" fill="none" stroke="{color}" stroke-width="1.5"/>'
            f'<ellipse cx="0" cy="0" rx="3" ry="6.5" fill="none" stroke="{color}" stroke-width="1.2"/>'
            f'<line x1="-6.3" y1="0" x2="6.3" y2="0" stroke="{color}" stroke-width="1.2"/>'
        )
    if kind == "resume":
        return (
            f'<path d="M-4.5,-6.5 h6 l3,3 v10 h-9 z" fill="none" stroke="{color}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<line x1="-2.2" y1="-1" x2="2.2" y2="-1" stroke="{color}" stroke-width="1.2" stroke-linecap="round"/>'
            f'<line x1="-2.2" y1="2.2" x2="2.2" y2="2.2" stroke="{color}" stroke-width="1.2" stroke-linecap="round"/>'
        )
    return (
        f'<rect x="-6.5" y="-4.5" width="13" height="9" rx="1.8" fill="none" stroke="{color}" stroke-width="1.5"/>'
        f'<path d="M-6,-3.8 L0,1.2 L6,-3.8" fill="none" stroke="{color}" stroke-width="1.4" stroke-linejoin="round"/>'
    )


def pill_svg(kind, text, tone):
    h = 38
    fs = 12.5
    text_w = round(len(text) * 7.6)
    w = 34 + text_w + 28
    if tone == "sage":
        fill = SAGE_SOFT
        stroke = SAGE
        fg = SAGE_TEXT
    else:
        fill = CREAM
        stroke = PAPER_EDGE
        fg = PAPER_INK
    body = [
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>',
        f'<g transform="translate(21 {h / 2:.1f})">{_pill_icon(kind, fg)}</g>',
        f'<text x="36" y="23.5" font-family="{MONO}" font-size="{fs}" fill="{fg}">{escape(text)}</text>',
        f'<path transform="translate({w - 21} 15)" d="M0,7 L6,1 M2,1 H6 V5" '
        f'fill="none" stroke="{fg}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.75"/>',
    ]
    return svg(w, h, "".join(body), ["mono"], text)


# ---- 2. torn paper about note ------------------------------------------------
def _coffee_doodle(x, y, ink, steam):
    return (
        f'<g transform="translate({x} {y})">'
        f'<path d="M0,16 h24 l-3,18 a4,4 0 0 1 -4,3 h-10 a4,4 0 0 1 -4,-3 z" '
        f'fill="none" stroke="{ink}" stroke-width="1.7" stroke-linejoin="round"/>'
        f'<path d="M23,20 c7,0 7,10 -1,11" fill="none" stroke="{ink}" stroke-width="1.7" stroke-linecap="round"/>'
        f'<line x1="-3" y1="39" x2="27" y2="39" stroke="{ink}" stroke-width="1.5" stroke-linecap="round" opacity="0.5"/>'
        f'<path d="M8,12 c-2,-4 2,-6 0,-10" fill="none" stroke="{steam}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M16,12 c-2,-4 2,-6 0,-10" fill="none" stroke="{steam}" stroke-width="1.5" stroke-linecap="round"/>'
        "</g>"
    )


def about_card(data):
    h = 248
    px, py, pw, ph = 38, 22, W - 76, 204
    note_path = torn_rect_path(px, py, pw, ph, seed=24, amp=4.2, step=19)
    part = busiest_part(data)
    body = [
        f"<defs>{shadow_filter('abt-sh', dy=5, blur=7)}{paper_grain_pattern('abt-gr')}"
        f'<clipPath id="abt-clip"><path d="{note_path}"/></clipPath></defs>',
        # Torn paper note with soft shadow + grain
        f'<path d="{note_path}" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1" filter="url(#abt-sh)"/>',
        f'<g clip-path="url(#abt-clip)"><rect x="{px - 8}" y="{py - 8}" width="{pw + 16}" height="{ph + 16}" fill="url(#abt-gr)"/></g>',
        # Washi tape strips
        f'<g transform="translate({px + 22} {py - 11}) rotate(-7)">'
        f'<rect width="74" height="22" rx="2" fill="{SAGE}" opacity="{TAPE_OP}"/></g>',
        f'<g transform="translate({px + pw - 96} {py - 10}) rotate(6)">'
        f'<rect width="76" height="22" rx="2" fill="{MUSTARD}" opacity="{TAPE_OP}"/></g>',
        # Handwritten prose + colored wavy underlines
        '<g class="fade-in">',
        f'<text x="{px + 42}" y="{py + 56}" font-family="{HAND}" font-size="22.5" fill="{PAPER_INK}">'
        f"hi! i&#39;m phat — a software engineering @ uit student in ho chi minh city.</text>",
        wavy_underline(px + 206, px + 422, py + 64, SAGE, amp=2.0, step=15),
        f'<text x="{px + 42}" y="{py + 98}" font-family="{HAND}" font-size="22.5" fill="{PAPER_INK}">'
        f"i like building machines that see (computer vision, vlms, anomaly detection)</text>",
        wavy_underline(px + 188, px + 332, py + 106, CORAL, amp=2.0, step=14),
        f'<text x="{px + 42}" y="{py + 140}" font-family="{HAND}" font-size="22.5" fill="{PAPER_INK}">'
        f"and sturdy backend microservices that quietly hold everything together.</text>",
        wavy_underline(px + 132, px + 334, py + 148, SAGE, amp=2.0, step=15),
        f'<text x="{px + 42}" y="{py + 180}" font-family="{HAND}" font-size="22.5" fill="{PAPER_INK}">'
        f"most of my commits land during {escape(part)} (with lots of late-night tabs).</text>",
        wavy_underline(px + 338, px + 338 + len(part) * 9.8, py + 188, MUSTARD, amp=2.0, step=14),
        "</g>",
        # Tiny corner doodle
        _coffee_doodle(px + pw - 74, py + ph - 58, PAPER_INK, CORAL),
        sparkle(px + pw - 34, py + 44, 7, MUSTARD, "twinkle"),
    ]
    label = (
        f"About Thinh Phat Ho: Software Engineering @ UIT student in Ho Chi Minh City. "
        f"Builds computer vision, VLMs, anomaly detection, and backend microservices. "
        f"Mostly {part}."
    )
    return svg(W, h, "".join(body), ["hand"], label)


# ---- 3. tools row ------------------------------------------------------------
def _tool_icon(key):
    sw = 'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
    if key == "python":
        return (
            f'<path d="M-1,-11 h4 a4,4 0 0 1 4,4 v5 h-10 a4,4 0 0 0 -4,4 v4 h-3 a3,3 0 0 1 -3,-3 v-4 a4,4 0 0 1 4,-4 h8 v-2 h-6 v-1 a3,3 0 0 1 3,-3 z" '
            f'fill="{SLATE}"/>'
            f'<path d="M1,11 h-4 a4,4 0 0 1 -4,-4 v-5 h10 a4,4 0 0 0 4,-4 v-4 h3 a3,3 0 0 1 3,3 v4 a4,4 0 0 1 -4,4 h-8 v2 h6 v1 a3,3 0 0 1 -3,3 z" '
            f'fill="{MUSTARD}"/>'
            f'<circle cx="-2.2" cy="-7.8" r="1.2" fill="#FAF8F2"/>'
            f'<circle cx="2.2" cy="7.8" r="1.2" fill="#2E2924"/>'
        )
    if key == "pytorch":
        return (
            f'<path d="M0,-12 c6,6 9,10 9,15 a9,9 0 0 1 -18,0 c0,-3.5 2,-7 4.5,-9.5 '
            f'l2.5,2.5 c-1.5,1.8 -2.5,4 -2.5,6.5 a4.5,4.5 0 0 0 9,0 c0,-3 -2,-6 -4.5,-8.5 z" '
            f'fill="{CORAL}" opacity="0.9"/>'
            f'<circle cx="3.5" cy="-8.5" r="2" fill="{CORAL}"/>'
        )
    if key == "vlm":
        return (
            f'<circle cx="0" cy="0" r="10.5" fill="{MUSTARD_SOFT}" stroke="{MUSTARD}" stroke-width="1.8"/>'
            f'<circle cx="-3.8" cy="-2" r="1.5" fill="{PAPER_INK}"/>'
            f'<circle cx="3.8" cy="-2" r="1.5" fill="{PAPER_INK}"/>'
            f'<path d="M-4.5,2.8 q4.5,4.5 9,0" fill="none" stroke="{PAPER_INK}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="-9" cy="4" r="2.2" fill="{MUSTARD}"/>'
            f'<circle cx="9" cy="4" r="2.2" fill="{MUSTARD}"/>'
        )
    if key == "ts":
        return (
            f'<rect x="-11" y="-11" width="22" height="22" rx="4.5" fill="{SLATE}"/>'
            f'<text x="0" y="4.2" text-anchor="middle" font-family="{SANS}" font-weight="600" '
            f'font-size="11.5" fill="#FAF8F2">TS</text>'
        )
    if key == "js":
        return (
            f'<rect x="-11" y="-11" width="22" height="22" rx="4.5" fill="{MUSTARD}"/>'
            f'<text x="0" y="4.2" text-anchor="middle" font-family="{SANS}" font-weight="600" '
            f'font-size="11.5" fill="#2E2924">JS</text>'
        )
    if key == "dotnet":
        return (
            f'<circle cx="0" cy="0" r="10.5" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.6"/>'
            f'<text x="0" y="4.5" text-anchor="middle" font-family="{MONO}" font-weight="600" '
            f'font-size="11" fill="{SAGE_TEXT}">C#</text>'
        )
    if key == "docker":
        return (
            f'<rect x="-8" y="-5" width="4.5" height="4" rx="0.6" fill="{SLATE}"/>'
            f'<rect x="-2.5" y="-5" width="4.5" height="4" rx="0.6" fill="{SLATE}"/>'
            f'<rect x="3" y="-5" width="4.5" height="4" rx="0.6" fill="{SLATE}"/>'
            f'<rect x="-2.5" y="-10" width="4.5" height="4" rx="0.6" fill="{SAGE}"/>'
            f'<path d="M-11,1 h20 c0,5 -3.5,8.5 -9.5,8.5 c-6.5,0 -10.5,-3.2 -10.5,-8.5 z" '
            f'fill="none" stroke="{SLATE}" stroke-width="1.7" stroke-linejoin="round"/>'
            f'<path d="M9,1 c2,-1 3,-2.5 3.5,-4" fill="none" stroke="{SLATE}" stroke-width="1.6" stroke-linecap="round"/>'
        )
    # postgres
    return (
        f'<ellipse cx="0" cy="-1.5" rx="8.5" ry="7.5" fill="none" stroke="{SLATE}" {sw}/>'
        f'<path d="M-8,-1 c-4,1 -4,8 1,8" fill="none" stroke="{SLATE}" {sw}/>'
        f'<path d="M8,-1 c4,1 4,8 -1,8" fill="none" stroke="{SLATE}" {sw}/>'
        f'<path d="M0,2 v8 c0,2.5 2,3 3.5,1.5" fill="none" stroke="{SLATE}" {sw}/>'
        f'<circle cx="-3" cy="-2.5" r="1.2" fill="{SLATE}"/>'
        f'<circle cx="3" cy="-2.5" r="1.2" fill="{SLATE}"/>'
    )


def stack_card():
    h = 98
    tile_sz = 52
    gap = 42
    total_w = len(TOOLS) * tile_sz + (len(TOOLS) - 1) * gap
    x0 = (W - total_w) / 2
    items = [f"<defs>{shadow_filter('stk-sh', dy=3, blur=4)}</defs>"]
    for i, (key, name) in enumerate(TOOLS):
        tx = x0 + i * (tile_sz + gap)
        ty = 12
        items.append(
            f'<g transform="translate({tx:.1f} {ty})">'
            f'<rect width="{tile_sz}" height="{tile_sz}" rx="12" fill="{TILE}" '
            f'stroke="{PAPER_EDGE}" stroke-width="1.3" filter="url(#stk-sh)"/>'
            f'<g transform="translate({tile_sz / 2:.1f} {tile_sz / 2:.1f})">{_tool_icon(key)}</g>'
            f'<text x="{tile_sz / 2:.1f}" y="{tile_sz + 18}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="10.5" fill="{MUTED}">{escape(name)}</text>'
            "</g>"
        )
    label = "Tools I reach for: " + ", ".join(name for _, name in TOOLS)
    return svg(W, h, "".join(items), ["sans", "sans-b", "mono"], label)


# ---- 4a. featured banner (LogTransAD) ----------------------------------------
def featured_card():
    fw, fh = 424, 224
    # Cream warm banner with hand-drawn log stream, anomaly spike & lightning bolt
    bg = CREAM if THEME == "light" else PAPER
    body = [
        f"<defs>{shadow_filter('ft-sh', dy=5, blur=6)}{paper_grain_pattern('ft-gr')}"
        f'<clipPath id="ft-clip"><rect x="8" y="10" width="{fw - 16}" height="{fh - 20}" rx="14"/></clipPath></defs>',
        f'<rect x="8" y="10" width="{fw - 16}" height="{fh - 20}" rx="14" fill="{bg}" '
        f'stroke="{PAPER_EDGE}" stroke-width="1.5" filter="url(#ft-sh)"/>',
        f'<g clip-path="url(#ft-clip)">'
        f'<rect x="8" y="10" width="{fw - 16}" height="{fh - 20}" fill="url(#ft-gr)"/>',
        halftone_cluster(fw - 42, 46, 5, 4, 12, 3.2, CORAL, DOT_OP),
        halftone_cluster(44, fh - 38, 5, 3, 12, 3.0, SAGE, DOT_OP),
        # Hand-drawn log stream lines + anomaly box
        f'<g stroke="{SAGE}" stroke-width="2" stroke-linecap="round" opacity="0.65">'
        '<line x1="34" y1="138" x2="108" y2="138"/>'
        '<line x1="34" y1="152" x2="92" y2="152"/>'
        '<line x1="34" y1="166" x2="118" y2="166"/>'
        '<line x1="34" y1="180" x2="80" y2="180"/>'
        "</g>",
        # Arrow Drain -> Transformer -> Flag
        f'<path d="M126,158 C144,158 148,144 166,144" fill="none" stroke="{PAPER_INK}" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-dasharray="4 3"/>',
        f'<rect x="170" y="128" width="96" height="36" rx="8" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.6"/>',
        f'<text x="218" y="150" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{SAGE_TEXT}">transformer</text>',
        f'<path d="M270,146 L296,146" fill="none" stroke="{PAPER_INK}" stroke-width="1.7" stroke-linecap="round"/>',
        # Anomaly lightning bolt + ring
        f'<circle cx="330" cy="146" r="24" fill="{CORAL}" opacity="0.16"/>',
        f'<path class="twinkle" d="M333,127 L319,149 L330,149 L326,166 L343,142 L332,142 Z" '
        f'fill="{CORAL}" stroke="{PAPER_INK}" stroke-width="1.4" stroke-linejoin="round"/>',
        # Title stamp
        f'<text x="34" y="84" font-family="{BRUSH}" font-size="40" fill="{PAPER_INK}">LOGTRANSAD!</text>',
        wavy_underline(34, 294, 99, CORAL, amp=2.2, step=15),
        f'<rect x="34" y="28" width="128" height="22" rx="11" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.1"/>',
        f'<text x="98" y="42.5" text-anchor="middle" font-family="{MONO}" font-size="10" '
        f'letter-spacing="0.6" fill="{SAGE_TEXT}">IEEE ISWTA 2026</text>',
        f'<text x="34" y="200" font-family="{HAND}" font-size="16" fill="{MUTED}">'
        'raw logs &#8594; entropy-adaptive top-k alert</text>',
        sparkle(368, 86, 8, MUSTARD, "twinkle"),
        "</g>",
        # Tiny corner tape
        f'<g transform="translate(342 2) rotate(12)"><rect width="58" height="16" rx="2" fill="{MUSTARD}" opacity="{TAPE_OP}"/></g>',
    ]
    label = "LogTransAD banner: IEEE ISWTA 2026 paper on adaptive Transformer log anomaly detection."
    return svg(fw, fh, "".join(body), ["brush", "hand", "mono"], label)


# ---- 4b. horizontal zine carousel --------------------------------------------
def _carousel_doodle(kind):
    if kind == "uav":
        return (
            f'<g transform="translate(0 0)">'
            # Bounding box dashed corner frame
            f'<rect x="-46" y="-22" width="92" height="44" rx="4" fill="none" stroke="{CORAL}" '
            'stroke-width="1.4" stroke-dasharray="5 3"/>'
            # Drone body + 4 rotors
            f'<line x1="-22" y1="-2" x2="22" y2="-2" stroke="{PAPER_INK}" stroke-width="2" stroke-linecap="round"/>'
            f'<line x1="-22" y1="-2" x2="-22" y2="-9" stroke="{PAPER_INK}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="22" y1="-2" x2="22" y2="-9" stroke="{PAPER_INK}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="-32" y1="-10" x2="-12" y2="-10" stroke="{SAGE}" stroke-width="2.2" stroke-linecap="round"/>'
            f'<line x1="12" y1="-10" x2="32" y2="-10" stroke="{SAGE}" stroke-width="2.2" stroke-linecap="round"/>'
            f'<rect x="-10" y="-7" width="20" height="12" rx="4" fill="{PAPER}" stroke="{PAPER_INK}" stroke-width="1.8"/>'
            f'<circle cx="0" cy="-1" r="3.2" fill="{CORAL}"/>'
            f'<rect x="-46" y="-34" width="60" height="14" rx="3" fill="{CORAL}"/>'
            f'<text x="-16" y="-24" text-anchor="middle" font-family="{MONO}" font-size="8.5" fill="#FAF8F2">drone 0.98</text>'
            "</g>"
        )
    if kind == "smartedu":
        return (
            '<g transform="translate(0 -4)">'
            f'<rect x="-16" y="-24" width="32" height="15" rx="4" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.5"/>'
            f'<text x="0" y="-13.5" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{SAGE_TEXT}">YARP</text>'
            f'<path d="M0,-9 v9 M-28,0 h56 M-28,0 v7 M0,0 v7 M28,0 v7" fill="none" stroke="{PAPER_INK}" stroke-width="1.4" stroke-linecap="round"/>'
            f'<rect x="-40" y="7" width="24" height="14" rx="3" fill="{PAPER}" stroke="{PAPER_INK}" stroke-width="1.3"/>'
            f'<rect x="-12" y="7" width="24" height="14" rx="3" fill="{PAPER}" stroke="{PAPER_INK}" stroke-width="1.3"/>'
            f'<rect x="16" y="7" width="24" height="14" rx="3" fill="{PAPER}" stroke="{PAPER_INK}" stroke-width="1.3"/>'
            f'<circle cx="-28" cy="14" r="2.2" fill="{CORAL}"/>'
            f'<circle cx="0" cy="14" r="2.2" fill="{SAGE}"/>'
            f'<circle cx="28" cy="14" r="2.2" fill="{MUSTARD}"/>'
            "</g>"
        )
    if kind == "datathon":
        return (
            '<g transform="translate(0 -2)">'
            f'<path d="M-12,-14 h24 v11 c0,9 -6,14 -12,14 c-6,0 -12,-5 -12,-14 z" fill="{MUSTARD_SOFT}" stroke="{MUSTARD}" stroke-width="1.7"/>'
            f'<path d="M-12,-10 h-6 c0,6 2,9 6,9 M12,-10 h6 c0,6 -2,9 -6,9" fill="none" stroke="{MUSTARD}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<line x1="0" y1="11" x2="0" y2="18" stroke="{PAPER_INK}" stroke-width="1.8"/>'
            f'<line x1="-10" y1="19" x2="10" y2="19" stroke="{PAPER_INK}" stroke-width="2" stroke-linecap="round"/>'
            f'{sparkle(24, -14, 6, CORAL)}'
            f'{sparkle(-26, -6, 4.5, SAGE)}'
            "</g>"
        )
    if kind == "uit":
        return (
            '<g transform="translate(0 -2)">'
            f'<rect x="-26" y="-18" width="52" height="36" rx="4" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.6"/>'
            f'<line x1="-15" y1="-18" x2="-15" y2="18" stroke="{SAGE}" stroke-width="1.3" stroke-dasharray="2 2"/>'
            f'<line x1="-8" y1="-7" x2="18" y2="-7" stroke="{PAPER_INK}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<line x1="-8" y1="1" x2="14" y2="1" stroke="{PAPER_INK}" stroke-width="1.6" stroke-linecap="round"/>'
            f'<line x1="-8" y1="9" x2="10" y2="9" stroke="{CORAL}" stroke-width="1.8" stroke-linecap="round"/>'
            "</g>"
        )
    # mods
    return (
        '<g transform="translate(0 -2)">'
        f'<path d="M-18,14 l22,-22 a7,7 0 0 1 8,-9 l-4,4 l4,4 l4,-4 a7,7 0 0 1 -9,8 l-22,22 a3,3 0 0 1 -3,-3 z" '
        f'fill="none" stroke="{CORAL}" stroke-width="1.8" stroke-linejoin="round"/>'
        f'<circle cx="16" cy="10" r="6" fill="{MUSTARD_SOFT}" stroke="{MUSTARD}" stroke-width="1.6"/>'
        f'<circle cx="16" cy="10" r="2" fill="{MUSTARD}"/>'
        "</g>"
    )


def _draw_carousel_card(x, y, cw, ch, item, compact=False):
    kind, title, sub, meta, tape_key = item
    tape_col = {"CORAL": CORAL, "SAGE": SAGE, "MUSTARD": MUSTARD}[tape_key]
    title_fs = 13.5 if compact else 15.5
    sub_fs = 11.5 if compact else 13.5
    meta_fs = 9.0 if compact else 10.0
    doodle_s = 0.80 if compact else 1.0
    return (
        f'<g transform="translate({x:.1f} {y:.1f})">'
        f'<rect width="{cw}" height="{ch}" rx="12" fill="{PAPER}" '
        f'stroke="{PAPER_EDGE}" stroke-width="1.3" filter="url(#car-sh)"/>'
        # Tape accent on top edge
        f'<rect x="{cw / 2 - 22:.1f}" y="-6" width="44" height="12" rx="2" fill="{tape_col}" opacity="{TAPE_OP}"/>'
        # Doodle area
        f'<g transform="translate({cw / 2:.1f} {62 if not compact else 56}) scale({doodle_s})">'
        f"{_carousel_doodle(kind)}</g>"
        # Copy
        f'<text x="{cw / 2:.1f}" y="{118 if not compact else 108}" text-anchor="middle" '
        f'font-family="{SANS}" font-weight="600" font-size="{title_fs}" fill="{PAPER_INK}">{escape(title)}</text>'
        f'<text x="{cw / 2:.1f}" y="{138 if not compact else 128}" text-anchor="middle" '
        f'font-family="{HAND}" font-size="{sub_fs}" fill="{MUTED}">{escape(sub)}</text>'
        f'<text x="{cw / 2:.1f}" y="{156 if not compact else 146}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="{meta_fs}" fill="{SAGE_TEXT}">{escape(meta)}</text>'
        "</g>"
    )


def carousel_card():
    h = 212
    cw, ch, gap = 228, 174, 18
    set_w = len(CAROUSEL_ITEMS) * (cw + gap)
    track = []
    for rep in (0, 1):
        for i, item in enumerate(CAROUSEL_ITEMS):
            track.append(_draw_carousel_card(rep * set_w + i * (cw + gap), 18, cw, ch, item))

    # Reduced-motion fallback: all 5 cards fit side-by-side cleanly inside 880px
    scw, sch, sgap = 162, 166, 12
    sx0 = (W - (len(CAROUSEL_ITEMS) * scw + (len(CAROUSEL_ITEMS) - 1) * sgap)) / 2
    static_row = [
        _draw_carousel_card(sx0 + i * (scw + sgap), 22, scw, sch, item, compact=True)
        for i, item in enumerate(CAROUSEL_ITEMS)
    ]

    # Exact pixel marquee keyframe matching one full 5-card cycle (no !important so reduced-motion wins)
    extra_css = f"@keyframes car-scroll{{from{{transform:translateX(0)}}to{{transform:translateX(-{set_w}px)}}}}.car-track{{animation-name:car-scroll}}"

    # Soft transparent edge-fade mask works seamlessly on both Light and Dark GitHub
    body = [
        f"<defs>{shadow_filter('car-sh', dy=4, blur=5)}"
        f'<linearGradient id="car-fg" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset="0.06" stop-color="#fff" stop-opacity="1"/>'
        '<stop offset="0.94" stop-color="#fff" stop-opacity="1"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        "</linearGradient>"
        f'<mask id="car-mask"><rect x="0" y="0" width="{W}" height="{h}" fill="url(#car-fg)"/></mask>'
        f'<clipPath id="car-clip"><rect x="0" y="0" width="{W}" height="{h}"/></clipPath></defs>',
        '<g clip-path="url(#car-clip)" mask="url(#car-mask)">',
        f'<g class="car-track">{"".join(track)}</g>',
        "</g>",
        f'<g class="car-static">{"".join(static_row)}</g>',
    ]
    label = "Things I've made: " + ", ".join(item[1] for item in CAROUSEL_ITEMS)
    return svg(W, h, "".join(body), ["hand", "sans", "sans-b", "mono"], label, extra_css=extra_css)


# ---- 5. single punch-card thermal receipt ------------------------------------
def _receipt_row(x_l, x_r, y, key_txt, val_txt, mono_fs=12.0):
    char_w = mono_fs * 0.61
    used = (len(key_txt) + len(val_txt) + 2) * char_w
    avail = max(12.0, (x_r - x_l) - used)
    dot_x0 = x_l + len(key_txt) * char_w + 6
    dot_x1 = x_r - len(val_txt) * char_w - 6
    dots = ""
    if dot_x1 > dot_x0:
        dots = (
            f'<line x1="{dot_x0:.1f}" y1="{y - 3:.1f}" x2="{dot_x1:.1f}" y2="{y - 3:.1f}" '
            f'stroke="{RULE}" stroke-width="1.2" stroke-dasharray="2 4"/>'
        )
    return (
        f'<text x="{x_l}" y="{y}" font-family="{MONO}" font-size="{mono_fs}" fill="{MUTED}">{escape(key_txt)}</text>'
        f"{dots}"
        f'<text x="{x_r}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="{mono_fs}" '
        f'fill="{PAPER_INK}">{escape(val_txt)}</text>'
    )


def _sparkline(x, y, w, h, counts, ref_month):
    mx = max(counts) if any(counts) else 1
    n = len(counts)
    step = w / (n - 1)
    pts = []
    for i, c in enumerate(counts):
        px = x + i * step
        py = y + h - (c / mx) * (h - 6) - 2
        pts.append((px, py))
    # Subtle hand-drawn organic bezier-free polyline
    pts_str = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    peak_i = counts.index(max(counts)) if any(counts) else -1
    dots = []
    for i, (px, py) in enumerate(pts):
        if i == peak_i and counts[i] > 0:
            dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="{CORAL}"/>')
        elif i == ref_month - 1:
            dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="{SAGE}"/>')
        elif counts[i] > 0:
            dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.0" fill="{PAPER_INK}"/>')
    lbls = "".join(
        f'<text x="{x + i * step:.1f}" y="{y + h + 14}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="9.5" fill="{SAGE_TEXT if i == ref_month - 1 else MUTED}">'
        f'{"JFMAMJJASOND"[i]}</text>'
        for i in range(12)
    )
    return (
        f'<line x1="{x}" y1="{y + h}" x2="{x + w}" y2="{y + h}" stroke="{RULE}" stroke-width="1" stroke-dasharray="3 3"/>'
        f'<polyline points="{pts_str}" fill="none" stroke="{PAPER_INK}" stroke-width="1.9" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'{"".join(dots)}{lbls}'
    )


def _barcode(x, y, w, h, seed_val):
    rng = random.Random(seed_val)
    bars = []
    cx = float(x)
    end = x + w
    while cx < end - 2:
        bw = rng.choice((1.4, 2.2, 3.6, 1.4, 2.8))
        gap = rng.choice((1.8, 2.6, 4.0))
        if cx + bw > end:
            break
        bars.append(f'<rect x="{cx:.1f}" y="{y}" width="{bw:.1f}" height="{h}" fill="{PAPER_INK}" opacity="0.82"/>')
        cx += bw + gap
    return "".join(bars)


def receipt_card(data):
    h = 594
    rw, rh = 446, 558
    rx = (W - rw) / 2
    ry = 16
    x_l = rx + 30
    x_r = rx + rw - 30

    days = data.get("days") or []
    year, mcounts = _monthly_series(data)
    ref_month = int(days[-1]["date"][5:7]) if days else datetime.date.today().month
    stats = data.get("stats") or {}
    total = year_total(data)
    streak = stats.get("current_streak", 0)
    longest = stats.get("longest_streak", 0)
    active_d = stats.get("active_days", sum(1 for d in days if d.get("count")))
    part = busiest_part(data)
    tz = data.get("tz_offset", 7)
    tzs = f"UTC{'+' if tz >= 0 else '-'}{abs(tz)}"
    updated_tag = _format_updated(data)
    words = _clean_words(data.get("words") or [])[:5]

    receipt_path = zigzag_receipt_path(rx, ry, rw, rh, tooth_w=14, tooth_h=7)

    # Punch-card holes along top margin
    holes = "".join(
        f'<circle cx="{rx + 56 + i * ((rw - 112) / 4):.1f}" cy="{ry + 25}" r="5.5" '
        f'fill="{PUNCH_BG}" stroke="{PAPER_EDGE}" stroke-width="1"/>'
        for i in range(5)
    )

    body = [
        f"<defs>{shadow_filter('rcp-sh', dy=8, blur=10)}{paper_grain_pattern('rcp-gr')}"
        f'<clipPath id="rcp-clip"><path d="{receipt_path}"/></clipPath></defs>',
        # Subtle margin doodles in generous transparent sides
        '<g opacity="0.72">',
        # Left margin paperclip sketch
        f'<path d="M118,162 v54 a12,12 0 0 0 24,0 v-68 a8,8 0 0 0 -16,0 v52 a4,4 0 0 0 8,0 v-34" '
        f'fill="none" stroke="{MUTED}" stroke-width="2" stroke-linecap="round"/>',
        f'<text x="130" y="264" text-anchor="middle" font-family="{HAND}" font-size="15.5" fill="{MUTED}">'
        'all stats, one slip</text>',
        sparkle(146, 108, 7, MUSTARD, "twinkle"),
        # Right margin handwritten arrow pointing straight at the streak stamp
        f'<path d="M726,204 c-30,6 -92,16 -170,22" fill="none" stroke="{CORAL_TEXT}" '
        f'stroke-width="1.8" stroke-linecap="round"/>',
        f'<path d="M566,219 l-11,7 l12,4" fill="none" stroke="{CORAL_TEXT}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<text x="734" y="206" font-family="{HAND}" font-size="16" fill="{CORAL_TEXT}">still going!</text>',
        halftone_cluster(768, 434, 4, 4, 13, 3.6, SAGE, DOT_OP),
        "</g>",
        # Thermal receipt body
        f'<path d="{receipt_path}" fill="{PAPER}" stroke="{PAPER_EDGE}" stroke-width="1.2" filter="url(#rcp-sh)"/>',
        f'<g clip-path="url(#rcp-clip)"><rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="url(#rcp-gr)"/></g>',
        holes,
        # Header
        f'<text x="{W / 2:.0f}" y="{ry + 58}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="13.5" letter-spacing="1.6" fill="{PAPER_INK}">MIYXOTKEM · CODING RECEIPT</text>',
        f'<text x="{W / 2:.0f}" y="{ry + 76}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="10.5" fill="{MUTED}">NO. {escape(year)}-{ref_month:02d}  ·  UIT HCMC  ·  {escape(tzs)}</text>',
        f'<line x1="{x_l}" y1="{ry + 88}" x2="{x_r}" y2="{ry + 88}" stroke="{RULE}" stroke-width="1.2" stroke-dasharray="4 4"/>',
        # Core stats
        _receipt_row(x_l, x_r, ry + 114, f"contributions ({year})", f"{total:,}"),
        _receipt_row(x_l, x_r, ry + 136, "active days", f"{active_d:,} days"),
        _receipt_row(x_l, x_r, ry + 158, "longest streak", f"{longest:,} days"),
        _receipt_row(x_l, x_r, ry + 180, "busiest window", f"mostly {part}"),
        # Streak stamp box
        f'<g transform="translate({W / 2 - 96:.1f} {ry + 196}) rotate(-1.6)">'
        f'<rect width="192" height="36" rx="4" fill="{SAGE_SOFT}" stroke="{SAGE}" stroke-width="1.6" stroke-dasharray="5 3"/>'
        f'<text x="96" y="23" text-anchor="middle" font-family="{HAND}" font-size="20" fill="{SAGE_TEXT}">'
        f"&#9733; {streak}-day streak &#9733;</text></g>",
        f'<line x1="{x_l}" y1="{ry + 248}" x2="{x_r}" y2="{ry + 248}" stroke="{RULE}" stroke-width="1.2" stroke-dasharray="4 4"/>',
        # Mini 12-month sparkline
        f'<text x="{x_l}" y="{ry + 266}" font-family="{MONO}" font-size="10" letter-spacing="1.0" fill="{MUTED}">12-MONTH PULSE</text>',
        f'<text x="{x_r}" y="{ry + 266}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{MUTED}">peak {max(mcounts):,}/mo</text>',
        _sparkline(x_l + 6, ry + 278, x_r - x_l - 12, 42, mcounts, ref_month),
        f'<line x1="{x_l}" y1="{ry + 346}" x2="{x_r}" y2="{ry + 346}" stroke="{RULE}" stroke-width="1.2" stroke-dasharray="4 4"/>',
        # Top 5 keywords as receipt items
        f'<text x="{x_l}" y="{ry + 365}" font-family="{MONO}" font-size="10" letter-spacing="1.0" fill="{MUTED}">TOP COMMIT WORDS</text>',
        f'<text x="{x_r}" y="{ry + 365}" text-anchor="end" font-family="{MONO}" font-size="10" letter-spacing="1.0" fill="{MUTED}">FREQ</text>',
    ]

    if words:
        for idx, (word, cnt) in enumerate(words):
            body.append(_receipt_row(x_l, x_r, ry + 387 + idx * 19, f"{idx + 1:02d}  {word}", f"x{cnt}"))
    else:
        body.append(
            f'<text x="{W / 2:.0f}" y="{ry + 412}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="11.5" fill="{MUTED}">no commits yet this month</text>'
        )

    # Bottom divider, barcode, thank-you & clear rubber stamp (zero overlap with commit words)
    body.extend([
        f'<line x1="{x_l}" y1="{ry + 474}" x2="{x_r}" y2="{ry + 474}" stroke="{RULE}" stroke-width="1.2" stroke-dasharray="4 4"/>',
        _barcode(x_l + 6, ry + 488, 174, 28, total * 31 + streak * 7 + len(words)),
        f'<text x="{x_l + 93}" y="{ry + 534}" text-anchor="middle" font-family="{HAND}" font-size="15.5" fill="{MUTED}">'
        'thanks for reading :)</text>',
        # Tilted coral rubber stamp placed cleanly to the right of the barcode
        f'<g transform="translate({rx + rw - 190:.1f} {ry + 486})">'
        '<g class="stamp">'
        f'<rect width="154" height="44" rx="5" fill="{PAPER}" stroke="{CORAL_TEXT}" stroke-width="1.8" opacity="0.92"/>'
        f'<rect x="3.5" y="3.5" width="147" height="37" rx="3" fill="none" stroke="{CORAL_TEXT}" stroke-width="0.9" opacity="0.65"/>'
        f'<text x="77" y="19" text-anchor="middle" font-family="{MONO}" font-size="9.2" '
        f'letter-spacing="1.0" fill="{CORAL_TEXT}">UIT · HCMC</text>'
        f'<text x="77" y="34" text-anchor="middle" font-family="{MONO}" font-size="9.0" '
        f'letter-spacing="0.8" fill="{CORAL_TEXT}">UPDATED {escape(updated_tag)}</text>'
        "</g></g>",
    ])

    label = (
        f"Coding receipt {year}: {total:,} contributions, {streak}-day streak, "
        f"{active_d:,} active days, mostly {part}. Updated {updated_tag}."
    )
    return svg(W, h, "".join(body), ["hand", "mono"], label)


# ---- 6. footer ---------------------------------------------------------------
def footer_card():
    h = 188
    peek_uri = asset_data_uri("portrait-peek.png")
    base_y = 176
    body = [
        f"<defs>{shadow_filter('ftr-sh', dy=3, blur=4)}</defs>",
        # Farewell brush text (clear contrast on both Light #fff and Dark #0d1117)
        f'<text x="{W / 2:.0f}" y="48" text-anchor="middle" font-family="{BRUSH}" font-size="36" '
        f'fill="{INK}">thanks for stopping by!</text>',
        f'<text x="{W / 2:.0f}" y="76" text-anchor="middle" font-family="{HAND}" font-size="19.5" '
        f'fill="{MUTED}">let&#39;s build something weird &amp; useful.</text>',
        sparkle(250, 42, 7, CORAL, "twinkle"),
        sparkle(632, 48, 6.5, MUSTARD, "twinkle"),
        # Peeking portrait sticker perched right behind the baseline
        f'<image href="{peek_uri}" x="{W / 2 - 66:.0f}" y="{base_y - 96}" width="132" height="98" filter="url(#ftr-sh)"/>',
        # Hand-drawn baseline stroke across footer
        f'<path d="M120,{base_y - 2} Q{W / 2:.0f},{base_y - 5} {W - 120},{base_y - 2}" '
        f'fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round" opacity="0.58"/>',
        sparkle(W / 2 - 96, base_y - 32, 6, SAGE),
        sparkle(W / 2 + 96, base_y - 26, 6, CORAL),
    ]
    label = "Thanks for stopping by! Let's build something weird and useful."
    return svg(W, h, "".join(body), ["brush", "hand"], label)


# ---- README block ------------------------------------------------------------
def card_url(name):
    """./cards/name?v=<short sha1> so GitHub invalidates stale image caches."""
    with open(os.path.join(OUT, name), "rb") as f:
        return f"./cards/{name}?v={hashlib.sha1(f.read()).hexdigest()[:8]}"


def _picture(name, alt, width="100%"):
    dark = name.replace(".svg", "-dark.svg")
    w_attr = f' width="{width}"' if width else ""
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="{card_url(dark)}" />'
        f'<img src="{card_url(name)}"{w_attr} alt="{escape(alt)}" /></picture>'
    )


def readme_block(data):
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total = year_total(data)
    streak = stats.get("current_streak", 0)
    part = busiest_part(data)

    pills_html = " &nbsp; ".join(
        f'<a href="{url}">{_picture(f"pill-{kind}.svg", text, width="")}</a>'
        for kind, text, url, _ in PILLS
    )
    footer_html = " &nbsp;·&nbsp; ".join(
        f'<a href="{u}"><code>{escape(t)} ↗</code></a>'
        for t, u in FOOTER_LINKS
    )

    lines = [
        "<!-- cards:start (generated by scripts/render_cards.py; edit the script, not this block) -->",
        '<div align="center">',
        f'<a href="{LINK_URL}">{_picture("header.svg", f"hey, i\'m phat! {FIRST} {LAST}, {TAGLINE}. {EYEBROW}.")}</a>',
        f"<p>{pills_html}</p>",
        "</div>",
        "",
        "## a little bit about me!",
        "",
        _picture("about.svg", f"Handwritten note: {FIRST} {LAST}, SWE @ UIT student in HCMC, computer vision, VLMs, microservices, mostly {part}."),
        "",
        "### tools i reach for",
        "",
        _picture("stack.svg", "Tools: " + ", ".join(name for _, name in TOOLS)),
        "",
        "## things i've made",
        "",
        "<table>",
        "  <tr>",
        '    <td width="48%" valign="middle">',
        f'      <a href="https://github.com/miyxotkem">{_picture("featured.svg", "LogTransAD banner: IEEE ISWTA 2026 adaptive Transformer log anomaly detection")}</a>',
        "    </td>",
        '    <td width="52%" valign="middle">',
        "      <strong>logtransad</strong> · <em>ieee iswta 2026</em><br><br>",
        "      adaptive transformer-based log anomaly detection for cloud &amp; microservice systems. pairs drain log parsing with an entropy-driven adaptive top-k threshold to catch incidents across deployment shifts.<br><br>",
        "      <code>0.804 f1</code> · <code>0.995 recall</code> · <code>500k hdfs lines</code><br><br>",
        "      <sub>accepted at the 10th ieee symposium on wireless technology &amp; applications.</sub>",
        "    </td>",
        "  </tr>",
        "</table>",
        "",
        _picture("carousel.svg", "Other projects: Multi-VLM UAV auto-labeling, SmartEdu Microservices, myInsight Datathon Leader (UIT-TraDaoCamSa), UIT Projects, and Mods"),
        "",
        "## coding receipt",
        "",
        _picture("receipt.svg", f"Coding receipt for {year}: {total:,} contributions, {streak}-day streak, mostly {part}."),
        "",
        '<div align="center">',
        _picture("footer.svg", "Thanks for stopping by! Let's build something weird and useful."),
        f"<p>{footer_html}</p>",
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
        write(f"header{sfx}.svg", header_card(data))
        for kind, text, _, tone in PILLS:
            write(f"pill-{kind}{sfx}.svg", pill_svg(kind, text, tone))
        write(f"about{sfx}.svg", about_card(data))
        write(f"stack{sfx}.svg", stack_card())
        write(f"featured{sfx}.svg", featured_card())
        write(f"carousel{sfx}.svg", carousel_card())
        write(f"receipt{sfx}.svg", receipt_card(data))
        write(f"footer{sfx}.svg", footer_card())
    readme_block(data)


use_theme("light")

if __name__ == "__main__":
    main()
