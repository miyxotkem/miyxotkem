#!/usr/bin/env python3
"""
Render the profile README's full-bleed desk collage SVGs into cards/, and
refresh the card block in README.md.

Two seamless sheets per GitHub theme (Light & Dark via <picture>):
  - cards/desk.svg, cards/desk-dark.svg          (The Maker's Desk)
  - cards/notebook.svg, cards/notebook-dark.svg  (Open Field Lab Notebook)

Every sheet is a standalone SVG rendered inside <img> on GitHub:
  - inline CSS animations + SMIL only (no <script>, no external http requests)
  - SIL OFL fonts embedded offline as base64 data URIs from fonts/
  - die-cut portrait sticker embedded offline from .github/assets/portrait-sticker.png
  - full @media (prefers-reduced-motion: reduce) support

Live contribution metrics come from data/contributions.json (fetch_contributions.py).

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
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
ASSETS = os.path.join(ROOT, ".github", "assets")
README = os.path.join(ROOT, "README.md")

# ---- profile content (edit freely) ------------------------------------------
FIRST, LAST = "Thinh Phat", "Ho"
EYEBROW = "SOFTWARE ENGINEERING @ UIT"
LINK_URL = "https://thinhphatho.pages.dev/"
TAGLINE = "builds machines that see"
FOOTER_LINKS = [
    ("portfolio", "https://thinhphatho.pages.dev/"),
    ("resume", "https://github.com/miyxotkem/miyxotkem/blob/HEAD/resume.pdf"),
    ("uit projects", "https://github.com/miyxotkem-uit"),
    ("mods", "https://github.com/miyxotkem-mods"),
    ("email", "mailto:hothinhphat06@gmail.com"),
    ("uit email", "mailto:24521293@gm.uit.edu.vn"),
]

# ---- themes -----------------------------------------------------------------
# Paper notes, polaroids, and notebook pages stay warm tactile cream in both
# themes so dark-ink handwriting and red/blue pen marks stay crisp on every desk.
THEMES = {
    "light": dict(
        DESK="#f6f2e7",
        DESK_EDGE="#ded6c4",
        DOT="#d5cbb6",
        MAT_TICK="#b7ab94",
        HALFTONE_1="#df8643",
        HALFTONE_2="#588f86",
        HALFTONE_OP="0.28",
        MAT_INK="#211e1a",
        MAT_MUTED="#595147",
        MAT_RED="#b53324",
        MAT_BLUE="#265480",
        PAPER_INK="#211e1a",
        PAPER_MUTED="#5a5248",
        NOTE_YELLOW="#fbf3c6",
        NOTE_CREAM="#fffdf7",
        NOTE_BLUSH="#f7dfdb",
        NOTE_MINT="#ddece0",
        NOTE_SKY="#dce8f2",
        CARD_BG="#fffdf7",
        CARD_ALT="#faf5e6",
        CARD_RULE="#d8e0e6",
        CARD_MARGIN="#e3a69e",
        CARD_EDGE="#d9d0be",
        RED_PEN="#be3425",
        BLUE_PEN="#245382",
        GREEN_INK="#2d6338",
        MUSTARD="#d49b2f",
        HILITE="#f4d754",
        HILITE_PINK="#f2aba3",
        WASHI_1="#e4b77c",
        WASHI_2="#8eb5a7",
        WASHI_3="#dfa0a0",
        WASHI_4="#95b4ce",
        COVER_BOARD="#6b5845",
        PAGE="#fffdf7",
        PAGE_EDGE="#e5dcc8",
        RULE="#ded6c4",
        GUTTER_ALPHA="0.11",
        SH_OP="0.16",
        SH_SOFT="0.11",
        LEVELS=["#e3dccb", "#e0b354", "#c96746", "#4b7e45", "#2a5d8a"],
        RIBBON="#b83b2c",
        COFFEE="#9d7b54",
        COFFEE_OP="0.09",
    ),
    "dark": dict(
        DESK="#1a1917",
        DESK_EDGE="#34312b",
        DOT="#33302a",
        MAT_TICK="#4c473f",
        HALFTONE_1="#d97b41",
        HALFTONE_2="#4d8b82",
        HALFTONE_OP="0.22",
        MAT_INK="#f5f0e6",
        MAT_MUTED="#bfb8aa",
        MAT_RED="#f07e6f",
        MAT_BLUE="#82b4e5",
        PAPER_INK="#211e1a",
        PAPER_MUTED="#595147",
        NOTE_YELLOW="#fbf6d6",
        NOTE_CREAM="#faf8f2",
        NOTE_BLUSH="#f4dcd6",
        NOTE_MINT="#d9e8dc",
        NOTE_SKY="#d9e4ee",
        CARD_BG="#faf8f2",
        CARD_ALT="#f5efd9",
        CARD_RULE="#d2d9de",
        CARD_MARGIN="#dfa098",
        CARD_EDGE="#c6bba4",
        RED_PEN="#b83123",
        BLUE_PEN="#214d7a",
        GREEN_INK="#295c33",
        MUSTARD="#cf962a",
        HILITE="#f3cf47",
        HILITE_PINK="#eea198",
        WASHI_1="#dfb074",
        WASHI_2="#86af9f",
        WASHI_3="#d99696",
        WASHI_4="#8caec9",
        COVER_BOARD="#3a322a",
        PAGE="#efe8d6",
        PAGE_EDGE="#c8bfa8",
        RULE="#d2c8b2",
        GUTTER_ALPHA="0.18",
        SH_OP="0.46",
        SH_SOFT="0.34",
        LEVELS=["#d5ccb7", "#d9a944", "#c26140", "#45743f", "#26557e"],
        RIBBON="#c44536",
        COFFEE="#0d0c0a",
        COFFEE_OP="0.22",
    ),
}
THEME = "light"


def use_theme(name):
    """Point module-level color tokens at the requested theme."""
    global THEME
    THEME = name
    globals().update(THEMES[name])


W = 880
DESK_H = 682
NOTEBOOK_H = 532

BRUSH = "'Mansalva', cursive"
HAND = "'Caveat', cursive"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "brush": ("Mansalva", "normal", 400, "mansalva-latin-400-normal.woff"),
    "hand": ("Caveat", "normal", 400, "caveat-latin-400-normal.woff"),
    "hand-b": ("Caveat", "normal", 600, "caveat-latin-600-normal.woff"),
    "mono": ("Geist Mono", "normal", 400, "geist-mono-latin-400-normal.woff"),
}

CSS = """
@keyframes settle{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes pop{0%{opacity:0;transform:scale(.82)}68%{opacity:1;transform:scale(1.04)}100%{opacity:1;transform:none}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes wipe{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes rise{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.28}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@keyframes steam{0%{opacity:0;transform:translateY(2px)}40%{opacity:.65}100%{opacity:0;transform:translateY(-9px)}}
.u{opacity:0;transform-box:fill-box;animation:settle .65s cubic-bezier(.2,.7,.2,1) both}
.i{opacity:0;animation:fade .6s ease-out both}
.pop{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .5s cubic-bezier(.2,.9,.3,1.12) both}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.15s cubic-bezier(.35,0,.2,1) both}
.wipe{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:wipe .55s cubic-bezier(.2,.75,.2,1) both}
.rise{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:rise .55s cubic-bezier(.2,.7,.2,1) both}
.beat{animation:pulse 2.1s ease-in-out infinite}
.bob{transform-box:fill-box;transform-origin:center;animation:bob 4.4s ease-in-out infinite}
.steam{transform-box:fill-box;transform-origin:center;animation:steam 3.2s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){
  .u,.i,.pop,.draw,.wipe,.rise,.beat,.bob,.steam{
    animation:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important;
  }
}
"""

_font_cache = {}
_asset_cache = {}


def font_css(keys):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        if fn not in _font_cache:
            with open(os.path.join(FONTS, fn), "rb") as f:
                _font_cache[fn] = base64.b64encode(f.read()).decode("ascii")
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff;base64,{_font_cache[fn]}) format('woff')}}"
        )
    return "".join(out)


def asset_data_uri(filename, mime="image/png"):
    if filename not in _asset_cache:
        with open(os.path.join(ASSETS, filename), "rb") as f:
            _asset_cache[filename] = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{_asset_cache[filename]}"


def svg(w, h, body, fonts, label):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
        f"<title>{escape(label)}</title>"
        f"<style>{font_css(fonts)}{CSS}</style>{body}</svg>"
    )


def at(s):
    return f' style="animation-delay:{s:.2f}s"'


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


# ---- shared data helpers ----------------------------------------------------
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PARTS = {
    "late nights": [22, 23, 0, 1, 2, 3, 4],
    "mornings": [5, 6, 7, 8, 9, 10, 11],
    "afternoons": [12, 13, 14, 15, 16, 17],
    "evenings": [18, 19, 20, 21],
}


def busiest_part(data):
    """Key of PARTS with the highest average contributions per hour."""
    hours = data.get("hours") or [0] * 24
    return max(PARTS, key=lambda p: sum(hours[h] for h in PARTS[p] if h < len(hours)) / len(PARTS[p]))


def hour_label(h):
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


def year_total(data):
    """Contributions in the calendar year of the latest recorded day."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else ""
    return sum(d.get("count") or 0 for d in days if d["date"][:4] == year)


def week_grid(data):
    """7 x 24 contribution counts (Monday first, local hour)."""
    if data.get("week_hours"):
        return data["week_hours"], "PAST YEAR", "in the last year"
    tz = datetime.timezone(datetime.timedelta(hours=data.get("tz_offset", 7)))
    days = data.get("days") or []
    ym = days[-1]["date"][:7] if days else datetime.date.today().strftime("%Y-%m")
    grid = [[0] * 24 for _ in range(7)]
    for stamp, _ in data.get("month_events") or []:
        t = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz)
        if t.strftime("%Y-%m") == ym:
            grid[t.weekday()][t.hour] += 1
    mname = datetime.date.fromisoformat(ym + "-01").strftime("%B")
    return grid, mname.upper(), f"in {mname} so far"


def _clean_words(raw_words):
    """Keep ASCII words so Latin-only handwriting fonts render cleanly without fallback."""
    return sorted(((w, c) for w, c in raw_words if w and w.isascii()), key=lambda kv: (-kv[1], kv[0]))


def _part_window_label(part):
    return {
        "late nights": "10pm - 4am",
        "mornings": "5am - 11am",
        "afternoons": "12pm - 5pm",
        "evenings": "6pm - 9pm",
    }.get(part, part)


def _contiguous_run(cols):
    best = cur = [cols[0]]
    for c in cols[1:]:
        cur = cur + [c] if c == cur[-1] + 1 else [c]
        if len(cur) > len(best):
            best = cur
    return best[0], best[-1]


# ---- tactile SVG primitives -------------------------------------------------
def halftone_cluster(cx, cy, radius, step, color, opacity, angle_deg=18.0):
    """Risograph-style rotated radial dot cluster fading smoothly outward."""
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    n = int(radius / step) + 1
    dots = []
    for ix in range(-n, n + 1):
        for iy in range(-n, n + 1):
            dx, dy = ix * step, iy * step
            rx = dx * ca - dy * sa
            ry = dx * sa + dy * ca
            d = math.hypot(rx, ry)
            if d >= radius:
                continue
            r = (1.0 - d / radius) * (step * 0.36)
            if r < 0.75:
                continue
            dots.append(f'<circle cx="{cx + rx:.1f}" cy="{cy + ry:.1f}" r="{r:.2f}"/>')
    return f'<g fill="{color}" fill-opacity="{opacity}">{"".join(dots)}</g>'


def desk_backdrop(w, h, pid, extra_bottom=""):
    """Shared dot-grid desk / cutting-mat surface with Risograph corner halftones."""
    specks = []
    rng = random.Random(101 if pid == "desk" else 202)
    for _ in range(55):
        sx = rng.uniform(12, w - 12)
        sy = rng.uniform(12, h - 12)
        sr = rng.uniform(0.6, 1.5)
        op = rng.uniform(0.05, 0.14) if THEME == "light" else rng.uniform(0.04, 0.11)
        col = "#7e6e58" if THEME == "light" else "#8e8370"
        specks.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.1f}" fill="{col}" opacity="{op:.2f}"/>')

    mat_ticks = ""
    if THEME == "dark":
        ticks = []
        for x in range(44, w - 20, 44):
            h_t = 9 if x % 88 == 0 else 5
            ticks.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h_t}"/>')
            ticks.append(f'<line x1="{x}" y1="{h - h_t}" x2="{x}" y2="{h}"/>')
        for y in range(44, h - 20, 44):
            w_t = 9 if y % 88 == 0 else 5
            ticks.append(f'<line x1="0" y1="{y}" x2="{w_t}" y2="{y}"/>')
            ticks.append(f'<line x1="{w - w_t}" y1="{y}" x2="{w}" y2="{y}"/>')
        # Subtle corner L-brackets like a craft cutting mat
        ticks.append(f'<path d="M16 32V16H32M{w-32} 16H{w-16}V32M16 {h-32}V{h-16}H32M{w-32} {h-16}H{w-16}V{h-32}" fill="none"/>')
        mat_ticks = f'<g stroke="{MAT_TICK}" stroke-width="1" opacity="0.38">{"".join(ticks)}</g>'

    if pid == "desk":
        halftones = (
            halftone_cluster(w - 28, 36, 215, 11.5, HALFTONE_1, HALFTONE_OP, 22)
            + halftone_cluster(26, h - 28, 185, 11.5, HALFTONE_2, HALFTONE_OP, -16)
        )
        # Subtle coffee mug ring in upper-center margin
        coffee = (
            f'<g fill="none" stroke="{COFFEE}" stroke-opacity="{COFFEE_OP}" transform="translate(532 54) rotate(14)">'
            f'<ellipse cx="0" cy="0" rx="34" ry="32" stroke-width="3.2" stroke-dasharray="145 18 28 12"/>'
            f'<ellipse cx="2" cy="1" rx="32" ry="30" stroke-width="1.2" opacity="0.6"/></g>'
        )
    else:
        halftones = (
            halftone_cluster(42, 34, 175, 11.5, HALFTONE_2, HALFTONE_OP, 15)
            + halftone_cluster(w - 24, h - 28, 195, 11.5, HALFTONE_1, HALFTONE_OP, -20)
        )
        coffee = ""

    return (
        f'<defs>'
        f'<pattern id="{pid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="11" cy="11" r="1.1" fill="{DOT}"/></pattern>'
        f'<pattern id="{pid}-washi-stripe" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">'
        f'<rect width="3.5" height="8" fill="#ffffff" fill-opacity="0.22"/></pattern>'
        f'<filter id="{pid}-sh" x="-16%" y="-16%" width="136%" height="146%">'
        f'<feDropShadow dx="2" dy="6" stdDeviation="5.5" flood-color="#000000" flood-opacity="{SH_OP}"/>'
        f'<feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="#000000" flood-opacity="{SH_SOFT}"/>'
        f'</filter>'
        f'<filter id="{pid}-sh-sm" x="-18%" y="-18%" width="140%" height="150%">'
        f'<feDropShadow dx="1" dy="3" stdDeviation="2.5" flood-color="#000000" flood-opacity="{SH_SOFT}"/>'
        f'</filter>'
        f'<clipPath id="{pid}-clip"><rect width="{w}" height="{h}" rx="16"/></clipPath>'
        f'</defs>'
        f'<rect width="{w}" height="{h}" rx="16" fill="{DESK}"/>'
        f'<g clip-path="url(#{pid}-clip)">'
        f'<rect width="{w}" height="{h}" fill="url(#{pid}-dots)"/>'
        f'{mat_ticks}'
        f'{halftones}'
        f'{"".join(specks)}'
        f'{coffee}'
        f'{extra_bottom}'
        f'</g>'
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="15.5" fill="none" stroke="{DESK_EDGE}" stroke-width="1"/>'
    )


def torn_rect_path(x, y, w, h, seed=7, top_r=0.9, right_r=2.8, bottom_r=4.2, left_r=1.6):
    """Organic hand-torn paper polygon path with crisp deckled edges."""
    rng = random.Random(seed)
    pts = []
    steps_x = max(12, int(w / 14))
    steps_y = max(8, int(h / 14))
    # Top edge (left -> right)
    for i in range(steps_x + 1):
        px = x + w * i / steps_x
        py = y + rng.uniform(-top_r, top_r)
        pts.append((px, py))
    # Right edge (top -> bottom)
    for i in range(1, steps_y + 1):
        px = x + w + rng.uniform(-right_r, right_r)
        py = y + h * i / steps_y
        pts.append((px, py))
    # Bottom edge (right -> left) — pronounced tear
    for i in range(1, steps_x + 1):
        px = x + w - w * i / steps_x
        py = y + h + rng.uniform(-bottom_r, bottom_r)
        pts.append((px, py))
    # Left edge (bottom -> top)
    for i in range(1, steps_y):
        px = x + rng.uniform(-left_r, left_r)
        py = y + h - h * i / steps_y
        pts.append((px, py))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}" + "".join(f"L{px:.1f},{py:.1f}" for px, py in pts[1:]) + "Z"
    return d


def washi_tape(cx, cy, w, h, angle, color, pid, opacity=0.78, striped=True):
    """Translucent kraft/pastel washi tape strip with torn short ends."""
    hw, hh = w / 2, h / 2
    d = (
        f"M{-hw:.1f},{-hh:.1f} L{hw:.1f},{-hh:.1f} "
        f"L{hw - 3:.1f},{-hh * 0.45:.1f} L{hw + 1:.1f},{hh * 0.05:.1f} "
        f"L{hw - 2.5:.1f},{hh * 0.55:.1f} L{hw:.1f},{hh:.1f} "
        f"L{-hw:.1f},{hh:.1f} L{-hw + 2.5:.1f},{hh * 0.48:.1f} "
        f"L{-hw - 1:.1f},{-hh * 0.05:.1f} L{-hw + 3:.1f},{-hh * 0.52:.1f} Z"
    )
    stripe = f'<path d="{d}" fill="url(#{pid}-washi-stripe)"/>' if striped else ""
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({angle:.1f})" opacity="{opacity}">'
        f'<path d="{d}" fill="{color}" stroke="#000000" stroke-opacity="0.06" stroke-width="0.6"/>'
        f'{stripe}</g>'
    )


def paperclip_back(cx, cy, angle=0):
    """Back arc of a silver wire paperclip peeking behind the card top edge."""
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({angle})">'
        f'<path d="M-7,10 L-7,-12 A7,7 0 0,1 7,-12 L7,8" fill="none" stroke="#6f7276" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M-7,10 L-7,-12 A7,7 0 0,1 7,-12 L7,8" fill="none" stroke="#d9dce0" stroke-width="1.3" stroke-linecap="round"/>'
        f'</g>'
    )


def paperclip_front(cx, cy, angle=0):
    """Front loop of a silver wire paperclip overlapping the face of a card."""
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({angle})">'
        f'<path d="M7,-4 L7,19 A6,6 0 0,1 -5,19 L-5,-5 A4,4 0 0,1 3,-5 L3,13" '
        f'fill="none" stroke="#5f6368" stroke-width="3.2" stroke-linecap="round"/>'
        f'<path d="M7,-4 L7,19 A6,6 0 0,1 -5,19 L-5,-5 A4,4 0 0,1 3,-5 L3,13" '
        f'fill="none" stroke="#e8eaed" stroke-width="1.3" stroke-linecap="round"/>'
        f'</g>'
    )


def stamp_path(w, h, r_notch=3.2):
    """Perforated postage stamp silhouette using scalloped semicircular notches."""
    hw, hh = w / 2, h / 2
    step = r_notch * 3.1
    nx = max(4, int(w / step))
    ny = max(3, int(h / step))
    dx = w / nx
    dy = h / ny
    d = [f"M{-hw:.1f},{-hh:.1f}"]
    # Top
    for i in range(nx):
        x0 = -hw + i * dx
        xm = x0 + dx / 2
        d.append(f"L{xm - r_notch:.1f},{-hh:.1f} A{r_notch},{r_notch} 0 0,0 {xm + r_notch:.1f},{-hh:.1f}")
    d.append(f"L{hw:.1f},{-hh:.1f}")
    # Right
    for i in range(ny):
        y0 = -hh + i * dy
        ym = y0 + dy / 2
        d.append(f"L{hw:.1f},{ym - r_notch:.1f} A{r_notch},{r_notch} 0 0,0 {hw:.1f},{ym + r_notch:.1f}")
    d.append(f"L{hw:.1f},{hh:.1f}")
    # Bottom
    for i in range(nx):
        x0 = hw - i * dx
        xm = x0 - dx / 2
        d.append(f"L{xm + r_notch:.1f},{hh:.1f} A{r_notch},{r_notch} 0 0,0 {xm - r_notch:.1f},{hh:.1f}")
    d.append(f"L{-hw:.1f},{hh:.1f}")
    # Left
    for i in range(ny):
        y0 = hh - i * dy
        ym = y0 - dy / 2
        d.append(f"L{-hw:.1f},{ym + r_notch:.1f} A{r_notch},{r_notch} 0 0,0 {-hw:.1f},{ym - r_notch:.1f}")
    d.append("Z")
    return " ".join(d)


def hand_ellipse_path(cx, cy, rx, ry, seed=1, wob=2.4):
    """Imperfect hand-drawn red-pen oval loop that closes slightly past its start."""
    rng = random.Random(seed)
    pts = []
    segs = 20
    for i in range(segs + 2):
        t = 2 * math.pi * i / segs + 0.35
        r_j = 1.0 + rng.uniform(-wob, wob) / max(rx, ry)
        px = cx + math.cos(t) * rx * r_j + (1.8 if i > segs else 0.0)
        py = cy + math.sin(t) * ry * r_j + (2.0 if i > segs else 0.0)
        pts.append((px, py))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        mx = (pts[i][0] + pts[i + 1][0]) / 2
        my = (pts[i][1] + pts[i + 1][1]) / 2
        d += f"Q{pts[i][0]:.1f},{pts[i][1]:.1f} {mx:.1f},{my:.1f}"
    d += f"T{pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    return d


def wobbly_polyline(points, seed=5, amp=0.9):
    """Convert polyline vertices into a subtly hand-drawn wobbly SVG path."""
    if not points:
        return ""
    rng = random.Random(seed)
    if len(points) == 1:
        return f"M{points[0][0]:.1f},{points[0][1]:.1f}"
    out = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        mx = (x0 + x1) / 2 + rng.uniform(-amp, amp)
        my = (y0 + y1) / 2 + rng.uniform(-amp, amp)
        out.append(f"Q{mx:.1f},{my:.1f} {x1:.1f},{y1:.1f}")
    return "".join(out)


def smooth_curve_path(points):
    """Smooth Catmull-Rom-style quadratic spline through (x, y) data points."""
    if len(points) < 2:
        return ""
    d = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    if len(points) == 2:
        d.append(f"L{points[1][0]:.1f},{points[1][1]:.1f}")
        return "".join(d)
    for i in range(1, len(points) - 1):
        xc = (points[i][0] + points[i + 1][0]) / 2
        yc = (points[i][1] + points[i + 1][1]) / 2
        d.append(f"Q{points[i][0]:.1f},{points[i][1]:.1f} {xc:.1f},{yc:.1f}")
    d.append(f"T{points[-1][0]:.1f},{points[-1][1]:.1f}")
    return "".join(d)


# ---- Sheet 1: The Maker's Desk ----------------------------------------------
def _tool_badges():
    """Two organically staggered rows of 8 vintage postage stamps & die-cut stickers."""
    # (label, cx, cy, angle, kind, bg, fg, glyph)
    tools = [
        ("Python", 502, 226, -4.5, "stamp", "#eef3f8", "#2b5b84",
         '<path d="M-8,-1 C-8,-6 2,-6 2,-1 L2,1 L-5,1 C-7,1 -8,0 -8,-1Z" fill="#3776ab"/>'
         '<path d="M8,3 C8,8 -2,8 -2,3 L-2,1 L5,1 C7,1 8,2 8,3Z" fill="#e5b038"/>'
         '<circle cx="-3.5" cy="-2.8" r="0.9" fill="#ffffff"/>'
         '<circle cx="3.5" cy="4.6" r="0.9" fill="#ffffff"/>'),
        ("PyTorch", 590, 218, 3.2, "stamp", "#f9ece6", "#c4452b",
         '<path d="M1,-8 L5,-2 A5.5,5.5 0 1,1 -5,-1 L-2,-3" fill="none" stroke="#c4452b" stroke-width="2" stroke-linecap="round"/>'
         '<circle cx="4.5" cy="-4.8" r="1.2" fill="#c4452b"/>'),
        ("TypeScript", 679, 224, -2.8, "sticker", "#2f6aa6", "#ffffff",
         f'<text x="0" y="3.5" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="600" fill="#ffffff">TS</text>'),
        ("JavaScript", 769, 219, 4.0, "sticker", "#f0cb46", "#23201c",
         f'<text x="0" y="3.5" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="600" fill="#23201c">JS</text>'),
        ("C# / .NET", 522, 279, 2.8, "stamp", "#efeaf6", "#5c3b91",
         f'<text x="0" y="3.5" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="600" fill="#5c3b91">C#</text>'),
        ("Docker", 614, 276, -3.5, "stamp", "#e6f2f7", "#1e6fa0",
         '<rect x="-7" y="-2" width="4" height="3.2" rx="0.5" fill="#1e6fa0"/>'
         '<rect x="-2.2" y="-2" width="4" height="3.2" rx="0.5" fill="#1e6fa0"/>'
         '<rect x="2.6" y="-2" width="4" height="3.2" rx="0.5" fill="#1e6fa0"/>'
         '<rect x="-2.2" y="-5.8" width="4" height="3.2" rx="0.5" fill="#1e6fa0"/>'
         '<path d="M-9,2.2 H8 C7.5,6.2 4,7.5 -1,7.5 C-6,7.5 -8.5,5.5 -9,2.2Z" fill="#1e6fa0"/>'),
        ("PostgreSQL", 705, 281, 2.2, "stamp", "#e8eef5", "#2d5885",
         '<ellipse cx="0" cy="-4.5" rx="6.2" ry="2.2" fill="none" stroke="#2d5885" stroke-width="1.5"/>'
         '<path d="M-6.2,-4.5 V4.5 A6.2,2.2 0 0,0 6.2,4.5 V-4.5" fill="none" stroke="#2d5885" stroke-width="1.5"/>'
         '<path d="M-6.2,0 A6.2,2.2 0 0,0 6.2,0" fill="none" stroke="#2d5885" stroke-width="1.2"/>'),
        ("Claude", 794, 275, -4.0, "sticker", "#d9734f", "#fffdf7",
         '<g stroke="#fffdf7" stroke-width="1.8" stroke-linecap="round">'
         '<line x1="0" y1="-6.5" x2="0" y2="6.5"/>'
         '<line x1="-6.5" y1="0" x2="6.5" y2="0"/>'
         '<line x1="-4.6" y1="-4.6" x2="4.6" y2="4.6"/>'
         '<line x1="4.6" y1="-4.6" x2="-4.6" y2="4.6"/></g>'),
    ]

    out = []
    for idx, (label, cx, cy, ang, kind, bg, fg, glyph) in enumerate(tools):
        delay = 0.42 + idx * 0.04
        if kind == "stamp":
            sw, sh = 78, 46
            sp = stamp_path(sw, sh, r_notch=2.7)
            inner = (
                f'<path d="{sp}" fill="#fffdf7" stroke="#c7bdab" stroke-width="0.6" filter="url(#desk-sh-sm)"/>'
                f'<rect x="{-sw/2 + 5:.1f}" y="{-sh/2 + 5:.1f}" width="{sw - 10}" height="{sh - 10}" rx="2" fill="{bg}" stroke="{fg}" stroke-opacity="0.32" stroke-width="0.8"/>'
                f'<g transform="translate(0 -4)">{glyph}</g>'
                f'<text x="0" y="14.5" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{fg}">{escape(label)}</text>'
            )
        else:
            sw, sh = 76, 40
            inner = (
                f'<rect x="{-sw/2 - 3:.1f}" y="{-sh/2 - 3:.1f}" width="{sw + 6}" height="{sh + 6}" rx="12" fill="#fffdf7" filter="url(#desk-sh-sm)"/>'
                f'<rect x="{-sw/2:.1f}" y="{-sh/2:.1f}" width="{sw}" height="{sh}" rx="9" fill="{bg}"/>'
                f'<g transform="translate(0 -5.5)">{glyph}</g>'
                f'<text x="0" y="14" text-anchor="middle" font-family="{MONO}" font-size="8.5" fill="{fg}">{escape(label)}</text>'
            )
        out.append(
            f'<g transform="translate({cx} {cy}) rotate({ang:.1f})">'
            f'<g class="pop"{at(delay)}>{inner}</g></g>'
        )
    return "".join(out)


def _card_logtransad():
    """Card 1: Ruled index card with silver paperclip, waveform doodle & IEEE rubber stamp."""
    cw, ch = 256, 266
    rules = "".join(
        f'<line x1="12" y1="{y}" x2="{cw - 12}" y2="{y}" stroke="{CARD_RULE}" stroke-width="0.9"/>'
        for y in range(44, ch - 12, 22)
    )
    # Hand-drawn log anomaly wave + adaptive top-K dashed threshold
    wave_pts = [
        (16, 78), (28, 75), (38, 82), (48, 72), (60, 77), (72, 68),
        (84, 79), (96, 70), (108, 75), (120, 61), (128, 84), (138, 28),
        (146, 86), (156, 67), (168, 76), (182, 62), (194, 78), (208, 71), (218, 74),
    ]
    wave_d = smooth_curve_path(wave_pts)
    bg_bars = "".join(
        f'<line x1="{18 + i * 11}" y1="90" x2="{18 + i * 11}" y2="{90 - h_b}" stroke="#cfc5b0" stroke-width="3" stroke-linecap="round"/>'
        for i, h_b in enumerate([10, 14, 9, 18, 12, 16, 11, 20, 14, 24, 11, 56, 15, 19, 13, 21, 10, 16, 12])
    )
    return (
        f'<g transform="translate(160 490) rotate(-2.2)">'
        f'<g class="u"{at(0.55)}>'
        f'{paperclip_back(-4, -ch/2 - 2, -6)}'
        f'<rect x="{-cw/2}" y="{-ch/2}" width="{cw}" height="{ch}" rx="4" fill="{CARD_BG}" stroke="{CARD_EDGE}" stroke-width="1" filter="url(#desk-sh)"/>'
        f'<g transform="translate({-cw/2} {-ch/2})">'
        f'<line x1="12" y1="26" x2="{cw - 12}" y2="26" stroke="{CARD_MARGIN}" stroke-width="1.3"/>'
        f'{rules}'
        f'<text x="16" y="19" font-family="{MONO}" font-size="9" letter-spacing="0.8" fill="{PAPER_MUTED}">INDEX 01 · PAPER</text>'
        # Sketch plot box
        f'<g transform="translate(12 36)">'
        f'<rect width="232" height="108" rx="4" fill="#f2ecdc" stroke="{CARD_EDGE}" stroke-width="0.9"/>'
        f'<text x="10" y="15" font-family="{MONO}" font-size="8.5" fill="{PAPER_MUTED}">HDFS 500k · entropy / ATK</text>'
        f'{bg_bars}'
        f'<line x1="12" y1="48" x2="220" y2="44" stroke="{BLUE_PEN}" stroke-width="1.2" stroke-dasharray="5 4"/>'
        f'<text x="12" y="42" font-family="{MONO}" font-size="8" fill="{BLUE_PEN}">ATK thr.</text>'
        f'<path d="{wave_d}" fill="none" stroke="{PAPER_INK}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="138" cy="28" r="8" fill="none" stroke="{RED_PEN}" stroke-width="1.7" stroke-dasharray="3 2"/>'
        f'<circle cx="138" cy="28" r="3" fill="{RED_PEN}"/>'
        f'<text x="126" y="29" text-anchor="end" font-family="{HAND}" font-weight="600" font-size="13.5" fill="{RED_PEN}">anomaly!</text>'
        f'<text x="10" y="101" font-family="{MONO}" font-size="8" fill="{PAPER_MUTED}">Drain → TLS Transformer</text>'
        f'</g>'
        # Rubber stamp overlapping top-right card margin cleanly (no plot label collision)
        f'<g transform="translate(218 32) rotate(-13)" opacity="0.92">'
        f'<circle cx="0" cy="0" r="27" fill="#fffdf7" fill-opacity="0.78" stroke="{RED_PEN}" stroke-width="2"/>'
        f'<circle cx="0" cy="0" r="22.5" fill="none" stroke="{RED_PEN}" stroke-width="0.9" stroke-dasharray="2.5 2"/>'
        f'<text x="0" y="-4.5" text-anchor="middle" font-family="{MONO}" font-size="7.1" letter-spacing="0.4" fill="{RED_PEN}">ACCEPTED</text>'
        f'<line x1="-16" y1="-0.5" x2="16" y2="-0.5" stroke="{RED_PEN}" stroke-width="0.8"/>'
        f'<text x="0" y="8.5" text-anchor="middle" font-family="{MONO}" font-size="7.1" fill="{RED_PEN}">IEEE 2026</text>'
        f'<text x="0" y="17" text-anchor="middle" font-family="{MONO}" font-size="6.4" fill="{RED_PEN}">ISWTA</text>'
        f'</g>'
        # Text content
        f'<text x="14" y="176" font-family="{BRUSH}" font-size="22" fill="{PAPER_INK}">LogTransAD</text>'
        f'<text x="14" y="201" font-family="{HAND}" font-weight="600" font-size="17" fill="{PAPER_INK}">transformer log anomaly detection</text>'
        f'<text x="14" y="220" font-family="{HAND}" font-size="16" fill="{PAPER_MUTED}">for non-stationary cloud systems</text>'
        f'<rect x="14" y="233" width="144" height="22" rx="4" fill="{NOTE_YELLOW}" stroke="{MUSTARD}" stroke-opacity="0.55" stroke-width="0.8"/>'
        f'<text x="86" y="247.5" text-anchor="middle" font-family="{MONO}" font-size="9.2" fill="{PAPER_INK}">0.804 F1 · 0.995 recall</text>'
        f'<text x="{cw - 14}" y="247.5" text-anchor="end" font-family="{MONO}" font-size="8.6" fill="{BLUE_PEN}">ISWTA\'26</text>'
        f'</g>'
        f'{paperclip_front(-4, -ch/2 - 2, -6)}'
        f'</g></g>'
    )


def _card_uav():
    """Card 2: Classic Polaroid frame with quadcopter sketch, detection bbox & dual washi tapes."""
    cw, ch = 258, 282
    return (
        f'<g transform="translate(440 482) rotate(1.7)">'
        f'<g class="u"{at(0.64)}>'
        f'<defs><linearGradient id="uav-sky" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#c9dbe5"/><stop offset="68%" stop-color="#e7eadf"/><stop offset="100%" stop-color="#f2e1c2"/>'
        f'</linearGradient></defs>'
        f'<rect x="{-cw/2}" y="{-ch/2}" width="{cw}" height="{ch}" rx="3" fill="{NOTE_CREAM}" stroke="{CARD_EDGE}" stroke-width="1" filter="url(#desk-sh)"/>'
        f'<g transform="translate({-cw/2} {-ch/2})">'
        # Photo window
        f'<g transform="translate(14 14)">'
        f'<rect width="230" height="156" fill="url(#uav-sky)" stroke="#c8bfb0" stroke-width="0.8"/>'
        # Faint aerial horizon & rooftops sketch
        f'<path d="M0,126 Q55,116 112,124 T230,118 L230,156 L0,156Z" fill="#c7c1b2" fill-opacity="0.58"/>'
        f'<path d="M12,148 V132 H34 V148 M46,148 V126 H64 V148 M82,148 V136 H104 V148 M142,148 V128 H172 V148 M184,148 V134 H214 V148" fill="none" stroke="#5b574f" stroke-width="1.2" opacity="0.55"/>'
        f'<path d="M0,126 Q55,116 112,124 T230,118" fill="none" stroke="#6d685e" stroke-width="1" opacity="0.45"/>'
        # Subtle grid crosshair lines inside camera view
        f'<line x1="115" y1="8" x2="115" y2="148" stroke="#ffffff" stroke-opacity="0.28" stroke-dasharray="3 4"/>'
        f'<line x1="8" y1="68" x2="222" y2="68" stroke="#ffffff" stroke-opacity="0.28" stroke-dasharray="3 4"/>'
        # Hand-drawn quadcopter UAV hovering inside bounding box
        f'<g transform="translate(115 68) rotate(-8)">'
        # Arms
        f'<path d="M-38,-14 L38,14 M-38,14 L38,-14" stroke="#23201c" stroke-width="2.8" stroke-linecap="round"/>'
        # Body fuselage
        f'<ellipse cx="0" cy="0" rx="18" ry="8" fill="#3a3d42" stroke="#23201c" stroke-width="1.5"/>'
        f'<path d="M-9,-3 Q0,-8 9,-3" fill="none" stroke="#9ec4dc" stroke-width="1.5" stroke-linecap="round"/>'
        f'<circle cx="0" cy="5.5" r="3.4" fill="#23201c"/>'
        f'<circle cx="0.6" cy="5.1" r="1.2" fill="#82b4e5"/>'
        # Landing skids
        f'<path d="M-10,7 L-14,17 H14 L10,7" fill="none" stroke="#23201c" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
        # 4 Rotor hubs & blurred sketchy blades
        f'<ellipse cx="-38" cy="-14" rx="15" ry="3.6" fill="#ffffff" fill-opacity="0.42" stroke="#23201c" stroke-width="1.3"/>'
        f'<ellipse cx="38" cy="14" rx="15" ry="3.6" fill="#ffffff" fill-opacity="0.42" stroke="#23201c" stroke-width="1.3"/>'
        f'<ellipse cx="-38" cy="14" rx="15" ry="3.6" fill="#ffffff" fill-opacity="0.42" stroke="#23201c" stroke-width="1.3"/>'
        f'<ellipse cx="38" cy="-14" rx="15" ry="3.6" fill="#ffffff" fill-opacity="0.42" stroke="#23201c" stroke-width="1.3"/>'
        f'<circle cx="-38" cy="-14" r="2.6" fill="#23201c"/>'
        f'<circle cx="38" cy="14" r="2.6" fill="#23201c"/>'
        f'<circle cx="-38" cy="14" r="2.6" fill="#23201c"/>'
        f'<circle cx="38" cy="-14" r="2.6" fill="#23201c"/>'
        f'</g>'
        # Dashed detection bounding box + corner ticks + "drone 0.98" label
        f'<rect x="50" y="34" width="130" height="72" fill="none" stroke="{RED_PEN}" stroke-width="1.8" stroke-dasharray="5 3.5"/>'
        f'<path d="M50,46 V34 H62 M168,34 H180 V46 M50,94 V106 H62 M168,106 H180 V94" fill="none" stroke="{RED_PEN}" stroke-width="2.4"/>'
        f'<rect x="50" y="16" width="76" height="18" rx="2" fill="{RED_PEN}"/>'
        f'<text x="88" y="28.5" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="#fffdf7">drone 0.98</text>'
        f'<text x="8" y="148" font-family="{MONO}" font-size="8.2" fill="#2c2924">DOTA / VisDrone</text>'
        f'<text x="222" y="148" text-anchor="end" font-family="{MONO}" font-size="8.2" fill="#2c2924">4-bit NF4</text>'
        f'</g>'
        # Polaroid chin typography
        f'<text x="16" y="198" font-family="{BRUSH}" font-size="20" fill="{PAPER_INK}">Multi-VLM UAV Labeling</text>'
        f'<text x="16" y="223" font-family="{HAND}" font-weight="600" font-size="17" fill="{PAPER_INK}">Qwen · Gemma · InternVL ensemble</text>'
        f'<text x="16" y="242" font-family="{HAND}" font-size="16" fill="{PAPER_MUTED}">3-tier router + judge on Slurm HPC</text>'
        f'<rect x="16" y="252" width="114" height="19" rx="3" fill="{NOTE_SKY}" stroke="{BLUE_PEN}" stroke-opacity="0.35" stroke-width="0.8"/>'
        f'<text x="73" y="264.5" text-anchor="middle" font-family="{MONO}" font-size="8.4" fill="{BLUE_PEN}">RESEARCH · 2026</text>'
        f'<text x="{cw - 16}" y="264.5" text-anchor="end" font-family="{MONO}" font-size="8.2" fill="{PAPER_MUTED}">MoA consensus</text>'
        f'</g>'
        # Dual angled washi tapes holding top corners
        f'{washi_tape(-cw/2 + 22, -ch/2 + 4, 58, 16, -24, WASHI_3, "desk", 0.80)}'
        f'{washi_tape(cw/2 - 20, -ch/2 + 6, 56, 16, 20, WASHI_4, "desk", 0.80)}'
        f'</g></g>'
    )


def _card_smartedu():
    """Card 3: Graph-grid lab card with hand-drawn SmartEdu microservices diagram."""
    cw, ch = 256, 266
    grid = "".join(
        f'<line x1="{x}" y1="0" x2="{x}" y2="{ch}" stroke="#e3dbc8" stroke-width="0.6"/>'
        for x in range(18, cw, 18)
    ) + "".join(
        f'<line x1="0" y1="{y}" x2="{cw}" y2="{y}" stroke="#e3dbc8" stroke-width="0.6"/>'
        for y in range(18, ch, 18)
    )
    return (
        f'<g transform="translate(720 492) rotate(-1.7)">'
        f'<g class="u"{at(0.73)}>'
        f'<rect x="{-cw/2}" y="{-ch/2}" width="{cw}" height="{ch}" rx="4" fill="{CARD_ALT}" stroke="{CARD_EDGE}" stroke-width="1" filter="url(#desk-sh)"/>'
        f'<g transform="translate({-cw/2} {-ch/2})">'
        f'{grid}'
        f'<text x="14" y="19" font-family="{MONO}" font-size="9" letter-spacing="0.8" fill="{PAPER_MUTED}">SE361 · BACKEND</text>'
        f'<text x="{cw - 14}" y="19" text-anchor="end" font-family="{MONO}" font-size="9" fill="{GREEN_INK}">7 services</text>'
        # Hand-drawn architecture sketch box
        f'<g transform="translate(12 28)">'
        f'<rect width="232" height="114" rx="5" fill="#fffdf7" stroke="{CARD_EDGE}" stroke-width="0.9"/>'
        # Docker dashed outer container
        f'<rect x="52" y="8" width="170" height="90" rx="5" fill="none" stroke="{BLUE_PEN}" stroke-opacity="0.45" stroke-width="1.1" stroke-dasharray="4 3"/>'
        f'<text x="216" y="19" text-anchor="end" font-family="{MONO}" font-size="7.4" fill="{BLUE_PEN}">Docker</text>'
        # Client node
        f'<rect x="7" y="34" width="34" height="24" rx="3" fill="{NOTE_YELLOW}" stroke="{PAPER_INK}" stroke-width="1.2"/>'
        f'<text x="24" y="49" text-anchor="middle" font-family="{MONO}" font-size="7.4" fill="{PAPER_INK}">web</text>'
        # Arrow client -> YARP
        f'<path d="M41,46 H58" fill="none" stroke="{PAPER_INK}" stroke-width="1.3"/>'
        f'<path d="M55,43 L59,46 L55,49" fill="none" stroke="{PAPER_INK}" stroke-width="1.2"/>'
        # YARP Gateway
        f'<rect x="60" y="26" width="46" height="36" rx="4" fill="{NOTE_MINT}" stroke="{GREEN_INK}" stroke-width="1.4"/>'
        f'<text x="83" y="42" text-anchor="middle" font-family="{MONO}" font-size="8.4" fill="{GREEN_INK}">YARP</text>'
        f'<text x="83" y="53" text-anchor="middle" font-family="{MONO}" font-size="6.8" fill="{PAPER_MUTED}">gateway</text>'
        # Fan-out arrows to microservices
        f'<path d="M106,36 Q120,26 132,26 M106,44 H132 M106,52 Q120,66 132,66" fill="none" stroke="{PAPER_INK}" stroke-width="1.15"/>'
        # Microservice nodes
        f'<rect x="132" y="18" width="54" height="17" rx="3" fill="#fffdf7" stroke="{PAPER_INK}" stroke-width="1.1"/>'
        f'<text x="159" y="29.5" text-anchor="middle" font-family="{MONO}" font-size="7.3" fill="{PAPER_INK}">Course</text>'
        f'<rect x="132" y="39" width="54" height="17" rx="3" fill="#fffdf7" stroke="{PAPER_INK}" stroke-width="1.1"/>'
        f'<text x="159" y="50.5" text-anchor="middle" font-family="{MONO}" font-size="7.3" fill="{PAPER_INK}">Identity</text>'
        f'<rect x="132" y="60" width="54" height="17" rx="3" fill="#fffdf7" stroke="{PAPER_INK}" stroke-width="1.1"/>'
        f'<text x="159" y="71.5" text-anchor="middle" font-family="{MONO}" font-size="7.3" fill="{PAPER_INK}">Payment</text>'
        f'<rect x="191" y="39" width="24" height="17" rx="3" fill="{NOTE_BLUSH}" stroke="{RED_PEN}" stroke-width="1"/>'
        f'<text x="203" y="50.5" text-anchor="middle" font-family="{MONO}" font-size="7.5" fill="{RED_PEN}">+4</text>'
        # Redis cache cleanly below YARP, RabbitMQ async bus cleanly right side (zero overlap)
        f'<rect x="60" y="71" width="46" height="18" rx="3" fill="{NOTE_BLUSH}" stroke="{RED_PEN}" stroke-opacity="0.7" stroke-width="0.9"/>'
        f'<text x="83" y="83" text-anchor="middle" font-family="{MONO}" font-size="7.2" fill="{RED_PEN}">Redis</text>'
        f'<line x1="83" y1="62" x2="83" y2="71" stroke="{RED_PEN}" stroke-width="1"/>'
        f'<path d="M132,86 H214" fill="none" stroke="{RED_PEN}" stroke-width="1.3" stroke-dasharray="3.5 2.5"/>'
        f'<rect x="148" y="79" width="52" height="13" rx="2" fill="#fffdf7"/>'
        f'<text x="174" y="89" text-anchor="middle" font-family="{HAND}" font-weight="600" font-size="11.5" fill="{RED_PEN}">RabbitMQ</text>'
        f'<text x="10" y="108" font-family="{MONO}" font-size="7.5" fill="{PAPER_MUTED}">PostgreSQL · event-driven async bus</text>'
        f'</g>'
        # Card text
        f'<text x="14" y="172" font-family="{BRUSH}" font-size="20" fill="{PAPER_INK}">SmartEdu Microservices</text>'
        f'<text x="14" y="198" font-family="{HAND}" font-weight="600" font-size="17" fill="{PAPER_INK}">monolith split into 7 .NET services</text>'
        f'<text x="14" y="217" font-family="{HAND}" font-size="16" fill="{PAPER_MUTED}">rate limiting, WS proxy &amp; async bus</text>'
        f'<rect x="14" y="232" width="150" height="22" rx="4" fill="{NOTE_MINT}" stroke="{GREEN_INK}" stroke-opacity="0.45" stroke-width="0.8"/>'
        f'<text x="89" y="246.5" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{GREEN_INK}">C# · ASP.NET · YARP</text>'
        f'<text x="{cw - 14}" y="246.5" text-anchor="end" font-family="{MONO}" font-size="8.2" fill="{PAPER_MUTED}">2026</text>'
        f'</g>'
        # Top sage washi tape strip
        f'{washi_tape(0, -ch/2 + 2, 76, 17, 3.0, WASHI_2, "desk", 0.82)}'
        f'</g></g>'
    )


def desk_card(data):
    """Sheet 1: Full-bleed Maker's Desk collage (W=880, H=668)."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total_str = f"{year_total(data):,}"
    streak = stats.get("current_streak", 0)
    sticker_uri = asset_data_uri("portrait-sticker.png")

    # Small resting wooden pencil along bottom-right desk rim
    pencil = (
        f'<g transform="translate(754 660) rotate(-1.5)" opacity="0.88">'
        f'<rect x="-64" y="-4" width="114" height="8" rx="1" fill="#e5b344" stroke="#9e7419" stroke-width="0.6"/>'
        f'<rect x="-74" y="-4" width="11" height="8" rx="2" fill="#de9591"/>'
        f'<rect x="-65" y="-4" width="6" height="8" fill="#c7cacf"/>'
        f'<path d="M50,-4 L64,0 L50,4Z" fill="#efd4ad"/>'
        f'<path d="M59,-1.4 L64,0 L59,1.4Z" fill="#2d2925"/>'
        f'</g>'
    )

    torn_d = torn_rect_path(0, 0, 404, 126, seed=42, top_r=1.0, right_r=3.0, bottom_r=4.6, left_r=1.8)
    title_underline = "M46,112 Q132,122 222,107 T392,110"
    tag_underline = "M204,151 Q288,158 398,147"

    body = [
        desk_backdrop(W, DESK_H, "desk", extra_bottom=pencil),
        # Tiny corner index stamp
        f'<g class="i"{at(0.05)}>'
        f'<circle cx="48" cy="28" r="3.5" fill="{MAT_RED}"/>'
        f'<text x="58" y="31.5" font-family="{MONO}" font-size="9.5" letter-spacing="1.2" fill="{MAT_MUTED}">DESK LOG · HCMC · {escape(year)}</text>'
        f'</g>',
        # Hero Brush Title
        f'<g transform="translate(46 96) rotate(-1.8)">'
        f'<text class="u"{at(0.06)} x="0" y="0" font-family="{BRUSH}" font-size="56" fill="{MAT_INK}">hey, i\'m phat!</text>'
        f'</g>',
        # Hand-drawn marker underline under title
        f'<path class="draw"{at(0.30)} pathLength="1" d="{title_underline}" fill="none" stroke="{MAT_RED}" stroke-width="3.6" stroke-linecap="round"/>',
        # Sub-tagline with double ink underline
        f'<g class="u"{at(0.18)}>'
        f'<text x="48" y="143" font-family="{HAND}" font-weight="600" font-size="22" fill="{MAT_MUTED}">{escape(FIRST.lower())} {escape(LAST.lower())} ·</text>'
        f'<text x="206" y="144" font-family="{HAND}" font-weight="600" font-size="26" fill="{MAT_INK}">{escape(TAGLINE)}</text>'
        f'</g>',
        f'<path class="draw"{at(0.45)} pathLength="1" d="{tag_underline}" fill="none" stroke="{MAT_BLUE}" stroke-width="2.2" stroke-linecap="round"/>',
        # Small doodle sparkles beside title
        f'<g class="beat" style="animation-delay:0.8s" stroke="{MAT_BLUE}" stroke-width="1.6" stroke-linecap="round">'
        f'<path d="M446,56 L446,68 M440,62 L452,62"/>'
        f'<path d="M464,40 L464,47 M460.5,43.5 L467.5,43.5" stroke="{MAT_RED}"/>'
        f'</g>',
        # Handwritten arrow from portrait sigh cloud
        f'<g class="i"{at(0.42)}>'
        f'<text x="514" y="96" font-family="{HAND}" font-weight="600" font-size="16" fill="{MAT_RED}" transform="rotate(-6 514 96)">up way too late</text>'
        f'<path d="M582,108 Q610,132 634,142" fill="none" stroke="{MAT_RED}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<path d="M627,135 L635,142.5 L624.5,145" fill="none" stroke="{MAT_RED}" stroke-width="1.5" stroke-linecap="round"/>'
        f'<text x="530" y="158" font-family="{MONO}" font-size="9" fill="{MAT_MUTED}">UIT · SE \'24-28</text>'
        f'</g>',
        # Die-cut vinyl portrait sticker (pre-contoured PNG with soft drop shadow)
        f'<g transform="translate(734 106) rotate(5.5)">'
        f'<g class="pop"{at(0.18)}>'
        f'<image href="{sticker_uri}" x="-88" y="-86.6" width="176" height="173.2" filter="url(#desk-sh)"/>'
        f'{washi_tape(44, -76, 54, 15, 22, WASHI_1, "desk", 0.78)}'
        f'</g></g>',
        # Tiny starburst near portrait sticker
        f'<g class="i"{at(0.50)} fill="none" stroke="{MAT_RED}" stroke-width="1.5" stroke-linecap="round">'
        f'<path d="M838,144 L838,154 M833,149 L843,149"/>'
        f'</g>',
        # Torn-paper intro note pinned with 2 strips of washi tape
        f'<g transform="translate(42 172) rotate(-1.3)">'
        f'<g class="u"{at(0.28)}>'
        f'<path d="{torn_d}" fill="{NOTE_YELLOW}" stroke="#d5c690" stroke-width="0.9" filter="url(#desk-sh)"/>'
        f'<line x1="16" y1="34" x2="384" y2="34" stroke="#e4d69f" stroke-width="0.8"/>'
        f'<line x1="16" y1="62" x2="384" y2="62" stroke="#e4d69f" stroke-width="0.8"/>'
        f'<line x1="16" y1="90" x2="384" y2="90" stroke="#e4d69f" stroke-width="0.8"/>'
        f'<text x="20" y="30" font-family="{HAND}" font-weight="600" font-size="20.5" fill="{PAPER_INK}">hi! i\'m a software engineering student at UIT (hcmc).</text>'
        f'<text x="20" y="58" font-family="{HAND}" font-size="20.5" fill="{PAPER_INK}">into AI / computer vision research &amp; backend systems</text>'
        f'<text x="20" y="86" font-family="{HAND}" font-size="20.5" fill="{PAPER_INK}">— probably awake shipping code past midnight.</text>'
        f'<text x="20" y="112" font-family="{MONO}" font-size="8.9" fill="{PAPER_MUTED}">GPA 8.77/10 · IELTS 7.0 · {escape(total_str)} contribs</text>'
        f'<text x="382" y="112" text-anchor="end" font-family="{HAND}" font-weight="600" font-size="14" fill="{RED_PEN}">{streak}d streak</text>'
        f'{washi_tape(32, -2, 64, 17, -25, WASHI_1, "desk", 0.80)}'
        f'{washi_tape(352, 0, 62, 17, 19, WASHI_2, "desk", 0.80)}'
        f'</g></g>',
        # Postage stamp & sticker tool cluster
        _tool_badges(),
        # Margin cue line introducing the 3 collage artifacts
        f'<g class="i"{at(0.48)}>'
        f'<text x="46" y="326" font-family="{HAND}" font-weight="600" font-size="19" fill="{MAT_MUTED}">things i shipped &amp; researched</text>'
        f'<path d="M254,321 Q270,322 276,331" fill="none" stroke="{MAT_MUTED}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<path d="M270,329 L276.5,332 L277.5,324.5" fill="none" stroke="{MAT_MUTED}" stroke-width="1.4" stroke-linecap="round"/>'
        f'<line x1="294" y1="322" x2="730" y2="322" stroke="{MAT_TICK}" stroke-width="1" stroke-dasharray="4 6" opacity="0.55"/>'
        f'<rect x="742" y="313" width="94" height="19" rx="3" fill="none" stroke="{MAT_RED}" stroke-width="1" stroke-opacity="0.75"/>'
        f'<text x="789" y="325.5" text-anchor="middle" font-family="{MONO}" font-size="8.7" letter-spacing="0.8" fill="{MAT_RED}">3 FEATURED</text>'
        f'</g>',
        # 3 Collage Project Cards
        _card_logtransad(),
        _card_uav(),
        _card_smartedu(),
        # Tiny footer hint on the desk margin
        f'<g class="i"{at(0.85)}>'
        f'<text x="46" y="663" font-family="{HAND}" font-size="15.5" fill="{MAT_MUTED}">click anywhere to visit thinhphatho.pages.dev</text>'
        f'<path d="M294,658 H322 M316,653.5 L323,658 L316,662.5" fill="none" stroke="{MAT_MUTED}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="580" y="663" font-family="{MONO}" font-size="8.4" fill="{MAT_MUTED}" opacity="0.75">notebook ↓</text>'
        f'</g>',
    ]
    label = (
        f"Hey, I'm Phat! {FIRST} {LAST}, {TAGLINE}. {EYEBROW}. "
        f"LogTransAD (IEEE ISWTA 2026), Multi-VLM UAV Labeling (drone 0.98), SmartEdu Microservices. "
        f"Tools: Python, PyTorch, TypeScript, JavaScript, C# / .NET, Docker, PostgreSQL, Claude. "
        f"{total_str} contributions, {streak}-day streak."
    )
    return svg(W, DESK_H, "".join(body), ["brush", "hand", "hand-b", "mono"], label)


# ---- Sheet 2: Open Field Lab Notebook ---------------------------------------
def _peeking_doodle(px, py):
    """Mini hand-drawn Phat character with glasses peeking up over the bottom page edge."""
    return (
        f'<g transform="translate({px} {py})">'
        f'<g class="bob" style="animation-delay:0.8s">'
        # Steam wisps gently drifting up
        f'<path class="steam" style="animation-delay:0.3s" d="M-34,-21 C-38,-26 -30,-30 -34,-35" fill="none" stroke="{PAPER_MUTED}" stroke-width="1.2" stroke-opacity="0.6" stroke-linecap="round"/>'
        f'<path class="steam" style="animation-delay:1.4s" d="M-25,-23 C-21,-28 -29,-32 -25,-37" fill="none" stroke="{PAPER_MUTED}" stroke-width="1.2" stroke-opacity="0.6" stroke-linecap="round"/>'
        # Little sigh cloud on left matching portrait.png
        f'<path d="M-38,-2 Q-47,-6 -45,2 Q-48,9 -39,8 Q-34,7 -33,3" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="1.8" stroke-linecap="round"/>'
        # Swoopy hair + head silhouette emerging above page margin
        f'<path d="M-22,12 C-26,-16 -6,-26 8,-21 C20,-24 30,-10 25,12 Z" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="2.1" stroke-linejoin="round"/>'
        # Forehead tufts
        f'<path d="M-11,-9 Q-9,1 -13,3 M7,-10 Q5,0 10,2" fill="none" stroke="{PAPER_INK}" stroke-width="1.6" stroke-linecap="round"/>'
        # Round glasses
        f'<rect x="-19" y="1" width="16" height="11" rx="4" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="2.0"/>'
        f'<rect x="3" y="1" width="16" height="11" rx="4" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="2.0"/>'
        f'<line x1="-3" y1="5" x2="3" y2="5" stroke="{PAPER_INK}" stroke-width="2.0"/>'
        # Sleepy half-closed eyes
        f'<line x1="-15" y1="6" x2="-7" y2="6" stroke="{PAPER_INK}" stroke-width="1.8" stroke-linecap="round"/>'
        f'<line x1="7" y1="6" x2="15" y2="6" stroke="{PAPER_INK}" stroke-width="1.8" stroke-linecap="round"/>'
        f'<circle cx="-11" cy="8.2" r="1.5" fill="{PAPER_INK}"/>'
        f'<circle cx="11" cy="8.2" r="1.5" fill="{PAPER_INK}"/>'
        f'</g>'
        # Two tiny hands gripping the page edge (anchored still)
        f'<ellipse cx="-24" cy="14" rx="7" ry="4.5" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="1.8"/>'
        f'<ellipse cx="26" cy="14" rx="7" ry="4.5" fill="#ffffff" stroke="{PAPER_INK}" stroke-width="1.8"/>'
        f'</g>'
    )


def _sky_doodle(cx, cy, part):
    """Tiny ink moon+stars for night coding, or sun for mornings."""
    if part == "mornings":
        rays = "".join(
            f'<line x1="{math.cos(a) * 11:.1f}" y1="{math.sin(a) * 11:.1f}" x2="{math.cos(a) * 15:.1f}" y2="{math.sin(a) * 15:.1f}"/>'
            for a in (k * math.pi / 4 for k in range(8))
        )
        return (
            f'<g transform="translate({cx} {cy})" stroke="{MUSTARD}" stroke-width="1.6" stroke-linecap="round" fill="none">'
            f'<circle cx="0" cy="0" r="7.5" fill="{HILITE}" fill-opacity="0.4"/>{rays}</g>'
        )
    return (
        f'<g transform="translate({cx} {cy})" fill="none" stroke="{BLUE_PEN}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M5,-9 A10,10 0 1,0 10,6 A7.5,7.5 0 0,1 5,-9Z" fill="{HILITE}" fill-opacity="0.45"/>'
        f'<path d="M13,-6 L13,-1 M10.5,-3.5 L15.5,-3.5" stroke="{RED_PEN}" stroke-width="1.2"/>'
        f'<circle cx="17" cy="2" r="1" fill="{BLUE_PEN}" stroke="none"/>'
        f'</g>'
    )


def notebook_card(data):
    """Sheet 2: Open double-page Field Lab Notebook (W=880, H=532)."""
    days = data.get("days") or []
    ref = datetime.date.fromisoformat(days[-1]["date"]) if days else datetime.date.today()
    ym = ref.strftime("%Y-%m")
    mname = ref.strftime("%B")
    ndays = calendar.monthrange(ref.year, ref.month)[1]
    stats = data.get("stats") or {}

    total = year_total(data)
    total_str = f"{total:,}"
    streak = stats.get("current_streak", 0)
    active_d = sum(1 for d in days if d["date"][:4] == str(ref.year) and (d.get("count") or 0) > 0)
    best_day = stats.get("best_day") or {"date": "", "count": 0}

    # Updated timestamp in local timezone
    tz_off = data.get("tz_offset", 7)
    tzs = f"UTC{'+' if tz_off >= 0 else '-'}{abs(tz_off)}"
    upd_note = f"live · {tzs}"
    updated_raw = (data.get("updated") or "").strip()
    if updated_raw:
        try:
            utc_dt = datetime.datetime.strptime(updated_raw.replace(" UTC", ""), "%Y-%m-%d %H:%M")
            local_dt = utc_dt + datetime.timedelta(hours=tz_off)
            upd_note = f"updated {local_dt:%b %d, %H:%M}"
        except ValueError:
            pass

    # Monthly series for current year (1..ref.month)
    mcounts = [0] * ref.month
    for d in days:
        if d["date"][:4] == str(ref.year):
            mi = int(d["date"][5:7]) - 1
            if 0 <= mi < ref.month:
                mcounts[mi] += d.get("count") or 0
    max_m = max(mcounts) if mcounts else 0
    best_i = mcounts.index(max_m) if max_m > 0 else -1
    m_total = sum(d.get("count") or 0 for d in days if d["date"].startswith(ym))

    # Weekly & hourly activity
    grid, _, _ = week_grid(data)
    hours_year = list(data.get("hours") or [])
    if len(hours_year) < 24:
        hours_year = [sum(r[h] for r in grid) for h in range(24)]
    total_timed = sum(hours_year) or sum(map(sum, grid))
    if sum(data.get("hours") or []) > 0:
        part = busiest_part(data)
    elif total_timed > 0:
        part = busiest_part({"hours": [sum(r[h] for r in grid) for h in range(24)]})
    else:
        part = busiest_part(data)
    bwd, bhr = max(((wd, hr) for wd in range(7) for hr in range(24)), key=lambda wh: grid[wh[0]][wh[1]])

    # Notebook physical frame geometry
    bx, by, bw, bh = 34, 24, 812, 480
    px_l, pw = 48, 391
    px_r = 441
    py, ph = 36, 456

    page_grid_l = (
        f'<pattern id="nb-grid" width="18" height="18" patternUnits="userSpaceOnUse">'
        f'<circle cx="9" cy="9" r="0.85" fill="{RULE}"/></pattern>'
        f'<linearGradient id="nb-gut-l" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="86%" stop-color="#000000" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="#2b241a" stop-opacity="{GUTTER_ALPHA}"/></linearGradient>'
        f'<linearGradient id="nb-gut-r" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="#2b241a" stop-opacity="{GUTTER_ALPHA}"/>'
        f'<stop offset="14%" stop-color="#000000" stop-opacity="0"/></linearGradient>'
    )

    stitches = "".join(
        f'<g stroke="#7a6d5d" stroke-width="1.4" stroke-linecap="round">'
        f'<line x1="435" y1="{sy}" x2="445" y2="{sy}"/>'
        f'<circle cx="435" cy="{sy}" r="1.2" fill="#4f463b" stroke="none"/>'
        f'<circle cx="445" cy="{sy}" r="1.2" fill="#4f463b" stroke="none"/></g>'
        for sy in (98, 206, 314, 422)
    )

    # ---- LEFT PAGE: KPI stickers + Monthly sketch curve + Current month daily bars ----
    kpi_cards = [
        (total_str, "contributions", 122, 114, -2.0, NOTE_YELLOW, PAPER_INK, 0.25),
        (f"{streak}d", "current streak", 244, 116, 1.8, NOTE_BLUSH, RED_PEN, 0.31),
        (f"{active_d}", "active days", 364, 113, -1.3, NOTE_MINT, GREEN_INK, 0.37),
    ]
    kpis_svg = []
    for val, lbl, kcx, kcy, ang, kbg, kfg, dly in kpi_cards:
        kw = max(98, len(val) * 14 + 28)
        fs_k = 24 if len(val) <= 5 else 20
        kpis_svg.append(
            f'<g transform="translate({kcx} {kcy}) rotate({ang:.1f})">'
            f'<g class="pop"{at(dly)}>'
            f'<rect x="{-kw/2:.1f}" y="-26" width="{kw:.1f}" height="52" rx="3" fill="{kbg}" stroke="#c9bfa5" stroke-width="0.9" filter="url(#nb-sh-sm)"/>'
            f'{washi_tape(0, -25, 36, 9, -ang * 1.4, WASHI_1 if kbg == NOTE_YELLOW else WASHI_3 if kbg == NOTE_BLUSH else WASHI_2, "nb", 0.72, striped=False)}'
            f'<text x="0" y="3" text-anchor="middle" font-family="{BRUSH}" font-size="{fs_k}" fill="{kfg}">{escape(val)}</text>'
            f'<text x="0" y="20" text-anchor="middle" font-family="{HAND}" font-weight="600" font-size="14" fill="{PAPER_MUTED}">{escape(lbl)}</text>'
            f'</g></g>'
        )

    # Monthly sketch graph (x: 72..412, y: 186..304)
    gx, gw = 74, 336
    gy_top, gy_base = 190, 304
    gh = gy_base - gy_top
    slot = gw / 12
    axis_x = wobbly_polyline([(gx - 2, gy_base), (gx + gw + 2, gy_base)], seed=11, amp=0.7)
    axis_y = wobbly_polyline([(gx - 2, gy_top - 4), (gx - 2, gy_base + 1)], seed=12, amp=0.7)

    m_bars, m_pts = [], []
    denom = max_m or 1
    for i, c in enumerate(mcounts):
        mx = gx + i * slot + slot / 2
        bh_i = (c / denom) * (gh - 18) if c > 0 else 0
        my = gy_base - bh_i
        m_pts.append((mx, my))
        if c > 0:
            fill_b = BLUE_PEN if i == ref.month - 1 else (RED_PEN if i == best_i else MUSTARD)
            op_b = "0.26" if i == ref.month - 1 else ("0.24" if i == best_i else "0.26")
            m_bars.append(
                f'<rect class="rise"{at(0.45 + i * 0.04)} x="{mx - slot * 0.30:.1f}" y="{my:.1f}" '
                f'width="{slot * 0.60:.1f}" height="{max(2.0, bh_i):.1f}" rx="2" fill="{fill_b}" fill-opacity="{op_b}"/>'
                f'<circle class="i"{at(0.55 + i * 0.04)} cx="{mx:.1f}" cy="{my:.1f}" r="3.2" fill="{fill_b}"/>'
            )
        else:
            m_bars.append(f'<circle cx="{mx:.1f}" cy="{gy_base - 1.5:.1f}" r="1.4" fill="{RULE}"/>')

    curve_svg = ""
    if len(m_pts) >= 2:
        curve_d = smooth_curve_path(m_pts)
        curve_svg = (
            f'<path class="draw"{at(0.55)} pathLength="1" d="{curve_d}" fill="none" '
            f'stroke="{PAPER_INK}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    elif len(m_pts) == 1:
        curve_svg = f'<circle cx="{m_pts[0][0]:.1f}" cy="{m_pts[0][1]:.1f}" r="3.8" fill="{BLUE_PEN}"/>'

    # Red-pen circle + handwritten callout for peak month
    peak_note = ""
    if best_i >= 0 and max_m > 0:
        px_, py_ = m_pts[best_i]
        m_short = datetime.date(ref.year, best_i + 1, 1).strftime("%b")
        loop_d = hand_ellipse_path(px_, py_, 12, 12, seed=19, wob=1.8)
        if best_i < 6:
            tx_, anc = min(gx + gw - 10, px_ + 46), "start"
            arr_d = f"M{tx_ - 6},{max(gy_top - 4, py_ - 14)} Q{px_ + 22},{max(gy_top - 12, py_ - 18)} {px_ + 11},{py_ - 6}"
        else:
            tx_, anc = max(gx + 16, px_ - 26), "end"
            arr_d = f"M{tx_ + 4},{max(gy_top - 6, py_ - 12)} Q{px_ - 18},{max(gy_top - 14, py_ - 16)} {px_ - 10},{py_ - 6}"
        peak_note = (
            f'<path class="draw"{at(1.05)} pathLength="1" d="{loop_d}" fill="none" stroke="{RED_PEN}" stroke-width="1.7" stroke-linecap="round"/>'
            f'<path class="draw"{at(1.15)} pathLength="1" d="{arr_d}" fill="none" stroke="{RED_PEN}" stroke-width="1.3" stroke-linecap="round"/>'
            f'<text class="i"{at(1.20)} x="{tx_:.1f}" y="{max(gy_top - 2, py_ - 8):.1f}" text-anchor="{anc}" '
            f'font-family="{HAND}" font-weight="600" font-size="14.5" fill="{RED_PEN}">peak: {m_short} ({max_m:,})</text>'
        )

    month_labels = "".join(
        f'<text x="{gx + i * slot + slot / 2:.1f}" y="{gy_base + 15}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="9.2" fill="{BLUE_PEN if i == ref.month - 1 else PAPER_MUTED}" '
        f'opacity="{"0.42" if i >= ref.month else "1"}">{"JFMAMJJASOND"[i]}</text>'
        for i in range(12)
    )

    # Current month daily strip (x: 74..410, y: 374..438)
    mdays = {d["date"]: (d.get("count") or 0) for d in days if d["date"].startswith(ym)}
    dx0, dw_tot = 74, 336
    dy_base, d_max_h = 434, 52
    dslot = dw_tot / ndays
    d_peak = max(list(mdays.values()) + [0])
    d_axis = wobbly_polyline([(dx0 - 2, dy_base), (dx0 + dw_tot + 2, dy_base)], seed=23, amp=0.6)

    daily_bars = []
    peak_day_pos = None
    best_in_month = bool(best_day.get("date", "").startswith(ym) and best_day.get("count", 0) > 0)
    for i in range(ndays):
        ds = f"{ym}-{i + 1:02d}"
        cx_d = dx0 + i * dslot + dslot / 2
        c = mdays.get(ds, 0)
        if c == 0:
            op_d = "0.35" if ds not in mdays else "0.7"
            daily_bars.append(f'<circle cx="{cx_d:.1f}" cy="{dy_base - 1.5}" r="1.15" fill="{RULE}" opacity="{op_d}"/>')
        else:
            hb = max(4.0, (c / max(d_peak, 1)) * d_max_h)
            is_best = best_in_month and ds == best_day["date"]
            is_mpeak = (not best_in_month) and c == d_peak and peak_day_pos is None
            col_d = RED_PEN if is_best else BLUE_PEN
            daily_bars.append(
                f'<line class="rise"{at(0.70 + i * 0.015)} x1="{cx_d:.1f}" y1="{dy_base}" x2="{cx_d:.1f}" y2="{dy_base - hb:.1f}" '
                f'stroke="{col_d}" stroke-width="{max(2.6, dslot * 0.56):.1f}" stroke-linecap="round" stroke-opacity="{"0.95" if is_best or is_mpeak else "0.76"}">'
                f'<title>{c} on {ds}</title></line>'
            )
            if is_best or is_mpeak:
                peak_day_pos = (i, cx_d, dy_base - hb, ds, c, is_best)

    day_callout = ""
    if peak_day_pos:
        di, px_, py_, ds, cnt, is_best = peak_day_pos
        d_obj = datetime.date.fromisoformat(ds)
        d_lbl = f"best day: {d_obj:%b} {d_obj.day} ({cnt:,})" if is_best else f"top this mo: {d_obj:%b} {d_obj.day} ({cnt:,})"
        col_c = RED_PEN if is_best else BLUE_PEN
        ring_d = hand_ellipse_path(px_, max(dy_base - d_max_h - 1, py_ + 4), 7, 9, seed=29, wob=1.2)
        if di < ndays * 0.55:
            tx_, anc = min(dx0 + dw_tot, px_ + 28), "start"
            arr = f"M{tx_ - 4},{dy_base - d_max_h - 6} Q{px_ + 16},{dy_base - d_max_h - 10} {px_ + 6},{py_}"
        else:
            tx_, anc = max(dx0, px_ - 26), "end"
            arr = f"M{tx_ + 4},{dy_base - d_max_h - 6} Q{px_ - 14},{dy_base - d_max_h - 10} {px_ - 6},{py_}"
        day_callout = (
            f'<path class="draw"{at(1.25)} pathLength="1" d="{ring_d}" fill="none" stroke="{col_c}" stroke-width="1.5"/>'
            f'<path class="draw"{at(1.32)} pathLength="1" d="{arr}" fill="none" stroke="{col_c}" stroke-width="1.2" stroke-linecap="round"/>'
            f'<text class="i"{at(1.35)} x="{tx_:.1f}" y="{dy_base - d_max_h - 3:.1f}" text-anchor="{anc}" '
            f'font-family="{HAND}" font-weight="600" font-size="14" fill="{col_c}">{escape(d_lbl)}</text>'
        )

    day_ticks = "".join(
        f'<text x="{dx0 + (d - 1) * dslot + dslot / 2:.1f}" y="{dy_base + 14}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">{d}</text>'
        for d in (1, 5, 10, 15, 20, 25, ndays)
        if d <= ndays
    )

    if best_in_month or not best_day.get("date"):
        left_footer = "one tally per day · zero days stay dotted"
    else:
        bd = datetime.date.fromisoformat(best_day["date"])
        left_footer = f"year record: {bd:%b} {bd.day} ({best_day.get('count', 0):,})"

    # ---- RIGHT PAGE: Night-Owl 24h Highlighter + Weekly Strip + Margin Words ----
    rx, rw = 466, 336
    # Contiguous band on 6am..6am axis for busiest_part
    part_cols = sorted((hr - 6) % 24 for hr in PARTS[part])
    c0, c1 = _contiguous_run(part_cols)
    hslot = rw / 24
    hx0 = rx
    h_top, h_base = 148, 204
    h_height = h_base - h_top

    band_x = hx0 + c0 * hslot - 2
    band_w = (c1 - c0 + 1) * hslot + 4
    hl_path = (
        f"M{band_x:.1f},{h_top - 10} L{band_x + band_w:.1f},{h_top - 11} "
        f"L{band_x + band_w + 3:.1f},{h_base + 58} L{band_x - 2:.1f},{h_base + 57} Z"
    )
    # 24-hour histogram bars + ink contour
    max_h = max(hours_year) if max(hours_year) > 0 else 1
    h_bars, h_pts = [], []
    for col in range(24):
        hr = (col + 6) % 24
        val = hours_year[hr]
        cx_h = hx0 + col * hslot + hslot / 2
        if val > 0:
            hb = max(3.0, (val / max_h) * h_height)
            in_part = hr in PARTS[part]
            fill_h = BLUE_PEN if in_part else MUSTARD
            op_h = "0.78" if in_part else "0.42"
            h_bars.append(
                f'<rect class="rise"{at(0.50 + col * 0.018)} x="{cx_h - hslot * 0.32:.1f}" y="{h_base - hb:.1f}" '
                f'width="{hslot * 0.64:.1f}" height="{hb:.1f}" rx="1.8" fill="{fill_h}" fill-opacity="{op_h}">'
                f'<title>{val} at {hour_label(hr)}</title></rect>'
            )
            h_pts.append((cx_h, h_base - hb))
        else:
            h_pts.append((cx_h, h_base))

    # Compact 7x24 weekly rhythm dot strip right below the 24h bars
    wy0 = h_base + 11
    wrow = 6.2
    nz = sorted(c for r in grid for c in r if c > 0)
    cuts = [nz[int(len(nz) * q)] for q in (0.3, 0.65)] if nz else [1, 2]
    wk_dots = []
    for wd in range(7):
        for col in range(24):
            hr = (col + 6) % 24
            cnt = grid[wd][hr]
            lv = 0 if cnt == 0 else (1 if cnt <= cuts[0] else (2 if cnt <= cuts[1] else 3))
            r_dot = (0.95, 1.7, 2.25, 2.75)[lv]
            col_dot = (RULE, MUSTARD, "#c96746", BLUE_PEN)[lv]
            wk_dots.append(f'<circle cx="{hx0 + col * hslot + hslot / 2:.1f}" cy="{wy0 + wd * wrow + 2:.1f}" r="{r_dot:.2f}" fill="{col_dot}"/>')

    hour_axis = (
        f'<text x="{hx0}" y="{h_base + 69}" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">6am</text>'
        f'<text x="{hx0 + 6 * hslot:.1f}" y="{h_base + 69}" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">noon</text>'
        f'<text x="{hx0 + 12 * hslot:.1f}" y="{h_base + 69}" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">6pm</text>'
        f'<text x="{hx0 + 18 * hslot:.1f}" y="{h_base + 69}" text-anchor="middle" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">midnight</text>'
        f'<text x="{hx0 + rw:.1f}" y="{h_base + 69}" text-anchor="end" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">6am</text>'
    )
    if total_timed > 0:
        insight_line = f'busiest: {WEEKDAYS[bwd][:3]} around {hour_label(bhr)} ({tzs})'
    else:
        insight_line = f'no timed contributions yet ({tzs})'

    # Commit margin words scratchpad (strictly clears peeking doodle on bottom-right!)
    words = _clean_words(data.get("words") or [])
    word_markup = []
    if words:
        mx_w = words[0][1] or 1
        row_y = [365, 405, 444]
        row_limits = [rx + rw - 6, rx + rw - 6, 676]  # row 3 stops early before peeking doodle!
        row_idx = 0
        cur_x = rx + 6.0
        for idx, (word, cnt) in enumerate(words[:10]):
            base_fs = round(19 + 15 * (cnt / mx_w))
            if idx == 0:
                base_fs = max(30, base_fs)
            est_w = sum(0.30 if ch in "iljft.,-" else 0.62 if ch in "mwMW" else 0.44 for ch in word) * base_fs
            if cur_x + est_w + 18 > row_limits[row_idx]:
                row_idx += 1
                if row_idx >= len(row_y):
                    break
                cur_x = rx + 8.0
                if cur_x + est_w > row_limits[row_idx]:
                    continue
            wy = row_y[row_idx]
            ang = (-3.2, 2.1, -1.8, 2.8, -2.5, 1.9, -1.5, 2.2, -2.0, 1.4)[idx % 10]
            cx_w = cur_x + est_w / 2
            col_w = RED_PEN if idx == 0 else (BLUE_PEN if idx in (2, 5) else (GREEN_INK if idx in (3, 7) else PAPER_INK))
            deco = ""
            if idx == 0:
                oval = hand_ellipse_path(cx_w, wy - base_fs * 0.28, est_w / 2 + 12, base_fs * 0.56, seed=33, wob=1.9)
                deco = f'<path class="draw"{at(1.28)} pathLength="1" d="{oval}" fill="none" stroke="{RED_PEN}" stroke-width="1.8"/>'
            elif idx == 1:
                deco = f'<rect class="wipe"{at(1.18)} x="{cur_x - 4:.1f}" y="{wy - base_fs * 0.52:.1f}" width="{est_w + 8:.1f}" height="{base_fs * 0.62:.1f}" rx="3" fill="{HILITE}" fill-opacity="0.58"/>'
            elif idx in (2, 3):
                wy_u = wy + 4
                uw = f"M{cur_x - 2:.1f},{wy_u} Q{cur_x + est_w * 0.25:.1f},{wy_u + 3.5} {cur_x + est_w * 0.5:.1f},{wy_u} T{cur_x + est_w + 2:.1f},{wy_u - 1}"
                deco = f'<path class="draw"{at(1.30 + idx * 0.06)} pathLength="1" d="{uw}" fill="none" stroke="{BLUE_PEN}" stroke-width="1.4" stroke-linecap="round"/>'
            word_markup.append(
                f'<g class="u"{at(0.90 + idx * 0.05)}>'
                f'{deco}'
                f'<text transform="rotate({ang:.1f} {cx_w:.1f} {wy:.1f})" x="{cx_w:.1f}" y="{wy}" text-anchor="middle" '
                f'font-family="{HAND}" font-weight="600" font-size="{base_fs}" fill="{col_w}">{escape(word)}</text>'
                f'</g>'
            )
            cur_x += est_w + (30 if idx == 0 else 22)
    else:
        word_markup.append(
            f'<text class="i"{at(0.95)} x="{rx + 6}" y="388" font-family="{HAND}" font-size="20" fill="{PAPER_MUTED}">no commit words yet this month</text>'
        )

    # ---- Assemble open notebook ----
    body = [
        desk_backdrop(W, NOTEBOOK_H, "nb"),
        f'<defs>{page_grid_l}</defs>',
        # Hardcover linen board peeking around pages
        f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="11" fill="{COVER_BOARD}" filter="url(#nb-sh)"/>',
        # Red bookmark ribbon peeking slightly out bottom spine
        f'<path d="M434,{by + bh - 6} L434,{by + bh + 24} L440,{by + bh + 18} L446,{by + bh + 24} L446,{by + bh - 6}Z" fill="{RIBBON}"/>',
        # Stacked page edge thickness (left & right)
        f'<rect x="{px_l - 6}" y="{py + 3}" width="{bw - 16}" height="{ph}" rx="4" fill="{PAGE_EDGE}" stroke="#bdb39c" stroke-width="0.6"/>',
        f'<rect x="{px_l - 3}" y="{py + 1.5}" width="{bw - 22}" height="{ph}" rx="3" fill="{PAGE_EDGE}" stroke="#c9bfa8" stroke-width="0.6"/>',
        # Open left & right pages
        f'<rect x="{px_l}" y="{py}" width="{pw}" height="{ph}" rx="2" fill="{PAGE}"/>',
        f'<rect x="{px_r}" y="{py}" width="{pw}" height="{ph}" rx="2" fill="{PAGE}"/>',
        f'<rect x="{px_l}" y="{py}" width="{pw}" height="{ph}" fill="url(#nb-grid)" opacity="0.72"/>',
        f'<rect x="{px_r}" y="{py}" width="{pw}" height="{ph}" fill="url(#nb-grid)" opacity="0.72"/>',
        # Center binding gutter shadows + stitched seam
        f'<rect x="{px_l}" y="{py}" width="{pw}" height="{ph}" fill="url(#nb-gut-l)"/>',
        f'<rect x="{px_r}" y="{py}" width="{pw}" height="{ph}" fill="url(#nb-gut-r)"/>',
        f'<line x1="440" y1="{py}" x2="440" y2="{py + ph}" stroke="#8a7e6e" stroke-width="1.2" opacity="0.55"/>',
        stitches,
        # Page headers & page numbers
        f'<g class="u"{at(0.10)}>'
        f'<text x="72" y="69" font-family="{BRUSH}" font-size="23" fill="{PAPER_INK}">field log · {ref.year}</text>'
        f'<circle class="beat" cx="304" cy="62" r="3.4" fill="{RED_PEN}"/>'
        f'<text x="313" y="66" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">{escape(upd_note)}</text>'
        f'<line x1="72" y1="78" x2="414" y2="78" stroke="{RULE}" stroke-width="1.2"/>'
        f'<text x="466" y="69" font-family="{BRUSH}" font-size="23" fill="{PAPER_INK}">clock &amp; margins</text>'
        f'{_sky_doodle(790, 61, part)}'
        f'<line x1="466" y1="78" x2="806" y2="78" stroke="{RULE}" stroke-width="1.2"/>'
        f'</g>',
        f'<text x="72" y="479" font-family="{MONO}" font-size="8.5" fill="{PAPER_MUTED}">p. 042</text>',
        f'<text x="414" y="479" text-anchor="end" font-family="{MONO}" font-size="8.4" fill="{PAPER_MUTED}">{escape(left_footer)}</text>',
        f'<text x="806" y="479" text-anchor="end" font-family="{MONO}" font-size="8.5" fill="{PAPER_MUTED}">p. 043</text>',
        # ---- Left page contents ----
        "".join(kpis_svg),
        f'<text class="u"{at(0.38)} x="72" y="172" font-family="{HAND}" font-weight="600" font-size="18.5" fill="{PAPER_INK}">month by month</text>',
        f'<text class="i"{at(0.40)} x="412" y="171" text-anchor="end" font-family="{MONO}" font-size="8.6" fill="{PAPER_MUTED}">{ref.year} · running rhythm</text>',
        f'<path d="{axis_x}" fill="none" stroke="{PAPER_INK}" stroke-width="1.2" opacity="0.55"/>',
        f'<path d="{axis_y}" fill="none" stroke="{PAPER_INK}" stroke-width="1.2" opacity="0.55"/>',
        "".join(m_bars),
        curve_svg,
        peak_note,
        month_labels,
        f'<line x1="72" y1="336" x2="412" y2="336" stroke="{RULE}" stroke-width="1" stroke-dasharray="4 5"/>',
        f'<text class="u"{at(0.60)} x="72" y="362" font-family="{HAND}" font-weight="600" font-size="18.5" fill="{PAPER_INK}">this month · {escape(mname)}</text>',
        f'<text class="i"{at(0.62)} x="412" y="361" text-anchor="end" font-family="{MONO}" font-size="8.8" fill="{BLUE_PEN}">{m_total:,} so far</text>',
        f'<path d="{d_axis}" fill="none" stroke="{PAPER_INK}" stroke-width="1.15" opacity="0.5"/>',
        "".join(daily_bars),
        day_callout,
        day_ticks,
        # ---- Right page contents ----
        f'<g class="u"{at(0.32)}>'
        f'<text x="466" y="106" font-family="{HAND}" font-weight="600" font-size="19" fill="{PAPER_INK}">when i usually code:</text>'
        f'<rect class="wipe"{at(0.55)} x="614" y="88" width="{max(126, round(len(f"mostly {part}") * 8.6 + 24))}" height="24" rx="4" fill="{HILITE}" fill-opacity="0.72"/>'
        f'<text x="{614 + max(126, round(len(f"mostly {part}") * 8.6 + 24)) / 2:.1f}" y="106" text-anchor="middle" font-family="{HAND}" font-weight="600" font-size="19.5" fill="{PAPER_INK}">mostly {escape(part)}</text>'
        f'</g>',
        # Translucent highlighter band across busiest time window
        f'<path class="wipe"{at(0.68)} d="{hl_path}" fill="{HILITE}" fill-opacity="0.28"/>',
        f'<text class="i"{at(0.75)} x="{band_x + band_w / 2:.1f}" y="{h_top - 16}" text-anchor="middle" font-family="{HAND}" font-weight="600" font-size="13.5" fill="{BLUE_PEN}">{escape(_part_window_label(part))}</text>',
        f'<line x1="{hx0}" y1="{h_base}" x2="{hx0 + rw}" y2="{h_base}" stroke="{PAPER_INK}" stroke-width="1.1" opacity="0.45"/>',
        "".join(h_bars),
        "".join(wk_dots),
        hour_axis,
        f'<text class="i"{at(0.78)} x="466" y="294" font-family="{HAND}" font-weight="600" font-size="16" fill="{BLUE_PEN}">{escape(insight_line)}</text>',
        f'<line x1="466" y1="308" x2="806" y2="308" stroke="{RULE}" stroke-width="1.1" stroke-dasharray="4 5"/>',
        f'<text class="u"{at(0.82)} x="466" y="330" font-family="{HAND}" font-weight="600" font-size="18.5" fill="{PAPER_INK}">words in my commits</text>'
        f'<text class="i"{at(0.84)} x="614" y="329" font-family="{MONO}" font-size="8.4" fill="{PAPER_MUTED}">(this month)</text>',
        "".join(word_markup),
        # Cute peeking doodle gripping bottom edge of right page (clears p. 043)
        _peeking_doodle(736, 479),
    ]
    label = (
        f"Open Field Lab Notebook for {ref.year}. {total_str} contributions, {streak}-day streak, "
        f"{active_d} active days. This month ({mname}): {m_total:,} contributions. "
        f"Mostly {part}. {insight_line}."
    )
    return svg(W, NOTEBOOK_H, "".join(body), ["brush", "hand", "hand-b", "mono"], label)


# ---- README update ----------------------------------------------------------
def card_url(name):
    """./cards/name?v=<sha1[:8]> so browsers & GitHub Camo bust stale caches."""
    with open(os.path.join(OUT, name), "rb") as f:
        digest = hashlib.sha1(f.read()).hexdigest()[:8]
    return f"./cards/{name}?v={digest}"


def readme_block(data):
    def img(src, alt):
        dark = src.replace(".svg", "-dark.svg")
        return (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="{card_url(dark)}" />'
            f'<img src="{card_url(src)}" width="100%" alt="{escape(alt)}" /></picture>'
        )

    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total = year_total(data)
    streak = stats.get("current_streak", 0)
    footer_html = " &nbsp;·&nbsp; ".join(
        f'<a href="{u}"><code>{escape(t)} ↗</code></a>'
        for t, u in FOOTER_LINKS
    )
    lines = [
        "<!-- cards:start (generated by scripts/render_cards.py; edit the script, not this block) -->",
        '<div align="center">',
        f'<a href="{LINK_URL}">{img("desk.svg", f"Hey, I am Phat ({FIRST} {LAST}), {TAGLINE}. {EYEBROW}. LogTransAD (IEEE ISWTA 2026), Multi-VLM UAV Labeling, SmartEdu Microservices. {total:,} contributions, {streak}-day streak.")}</a><br>',
        img("notebook.svg", f"Field lab notebook for {year}: {total:,} contributions, {streak}-day streak, monthly curve, daily log, 24-hour coding rhythm, and top commit words."),
        "</div>",
        "",
        f'<p align="center">{footer_html}</p>',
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
        write(f"desk{sfx}.svg", desk_card(data))
        write(f"notebook{sfx}.svg", notebook_card(data))
    readme_block(data)


use_theme("light")

if __name__ == "__main__":
    main()
