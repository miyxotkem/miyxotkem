#!/usr/bin/env python3
"""
Render the profile README's animated SVG cards into cards/, and refresh the
card block in README.md.

Look: warm paper editorial collage cards, ink text, mustard/green/blue
accents, Instrument Serif headlines (italic only for featured numbers),
Geist body text, Geist Mono labels.

Every card is a standalone SVG shown through <img>, so it may only use what
GitHub allows there: inline CSS animations, SMIL, and fonts embedded as data
URIs (no scripts, no external requests). Fonts in fonts/ are SIL OFL.

Live numbers come from data/contributions.json (fetch_contributions.py).

    python scripts/render_cards.py
"""
import base64
import calendar
import datetime
import json
import math
import os
import re
from html import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
README = os.path.join(ROOT, "README.md")

# ---- your content (edit freely) ---------------------------------------------
FIRST, LAST = "Thinh Phat", "Ho"
EYEBROW = "SOFTWARE ENGINEERING @ UIT"
LINK_URL = "https://thinhphatho.pages.dev/"
TAGLINE = "builds machines that see"
TILES = [  # (file, label, colour key, big text, italic word, blurb)
    ("paper", "PAPER", "learn", "ISWTA", "2026", "LogTransAD: Transformer-based log anomaly detection for cloud systems. Accepted at IEEE."),
    ("research", "RESEARCH", "tech", "UAV", "detection", "Real-time deep learning pipelines that find drones in live video."),
    ("build", "BUILD", "studio", "2", "systems", "Public projects on GitHub; the number is counted by the fetch script."),
]
FOOTER_LINKS = [("portfolio", "https://thinhphatho.pages.dev/"),
                ("resume", "https://github.com/miyxotkem/miyxotkem/blob/main/resume.pdf"),
                ("uit projects", "https://github.com/miyxotkem-uit"),
                ("mods", "https://github.com/miyxotkem-mods"),
                ("email", "mailto:hothinhphat06@gmail.com"),
                ("uit email", "mailto:24521293@gm.uit.edu.vn")]

# ---- tokens -----------------------------------------------------------------
# Two palettes. Every card is drawn once per theme (name.svg, name-dark.svg) and
# the README picks one with <picture>, which follows the viewer's GitHub theme.
THEMES = {
    "light": dict(
        PAPER="#f6f2ea",       # warm paper
        EMPTY="#e7e2d6",
        INK="#1a1916",
        MUTED="#6d675d",
        MUSTARD="#d9a63a",
        MUSTARD_INK="#8a6312", # WCAG AA (>=4.5:1) mustard for text on warm paper
        GREEN="#3f6b32",       # WCAG AA (>=4.5:1) with white text & on warm paper
        BLUE="#2c5d8a",
        LEVELS=["#e7e2d6", "#d9a63a", "#b85435", "#3f6b32", "#2c5d8a"],  # empty, MUSTARD, ACCENT, GREEN, BLUE
        ACCENT="#b85435",      # WCAG AA (>=4.5:1) on white
        GREY_BAR="#cdc6b8",
    ),
    "dark": dict(
        PAPER="#1c1b19",       # warm charcoal, a step above GitHub's dark page
        EMPTY="#2c2a26",
        INK="#f2efe6",
        MUTED="#9c968a",
        MUSTARD="#e4b54b",
        MUSTARD_INK="#e4b54b",
        GREEN="#7db268",
        BLUE="#6ea4d6",
        LEVELS=["#2c2a26", "#e4b54b", "#e0896b", "#7db268", "#6ea4d6"],  # empty, MUSTARD, ACCENT, GREEN, BLUE
        ACCENT="#e0896b",
        GREY_BAR="#4a463f",
    ),
}
THEME = "light"


def use_theme(name):
    """Point the module-level colour tokens at one palette."""
    global THEME
    THEME = name
    globals().update(THEMES[name])


W = 880
GAP = 12          # space under each card, baked in so the README stays gapless

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
FONT_FILES = {
    "serif": ("Instrument Serif", "normal", 400, "instrument-serif-latin-400-normal.woff"),
    "serif-i": ("Instrument Serif", "italic", 400, "instrument-serif-latin-400-italic.woff"),
    "sans": ("Geist", "normal", 400, "geist-sans-latin-400-normal.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-sans-latin-600-normal.woff"),
    "mono": ("Geist Mono", "normal", 400, "geist-mono-latin-400-normal.woff"),
}

CSS = """
@keyframes up{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes in{from{opacity:0}to{opacity:1}}
@keyframes bar{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes dot{0%{opacity:0;transform:scale(.4)}60%{opacity:1;transform:scale(1.12)}100%{opacity:1;transform:none}}
@keyframes beat{0%,100%{opacity:1}50%{opacity:.3}}
@keyframes drop{0%{opacity:0;transform:translateY(70px) rotate(-6deg) scale(.8)}60%{opacity:1;transform:translateY(-6px) rotate(1.5deg)}100%{opacity:1;transform:none}}
@keyframes type{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes shine{0%{transform:translateX(-200px) skewX(-18deg)}25%,100%{transform:translateX(360px) skewX(-18deg)}}
@keyframes stand{0%{opacity:0;transform:translateY(.35em) scaleY(.05) skewX(-12deg)}45%{opacity:.65}100%{opacity:1;transform:none}}
@keyframes pop{0%{opacity:0;transform:scale(.6)}65%{opacity:1;transform:scale(1.06)}100%{opacity:1;transform:none}}
@keyframes flt{0%,100%{transform:none}33%{transform:translateY(-7px) rotate(1deg)}67%{transform:translateY(-4px) rotate(-1deg)}}
@keyframes drift{0%,100%{transform:none}33%{transform:translate(4px,-4px) rotate(6deg)}67%{transform:translate(-4px,-2px) rotate(-6deg)}}
@keyframes tick{0%,100%{opacity:.85;transform:scale(1)}50%{opacity:.25;transform:scale(1.3)}}
@keyframes heart{0%,40%,100%{transform:scale(1)}10%{transform:scale(1.45)}20%{transform:scale(1)}30%{transform:scale(1.3)}}
@keyframes ping{0%{transform:scale(1);opacity:.55}80%,100%{transform:scale(2.6);opacity:0}}
@keyframes underline{0%{stroke-dashoffset:1;opacity:0}1%{opacity:1}5%{stroke-dashoffset:0;opacity:1}16%{stroke-dashoffset:0;opacity:1}20%,100%{stroke-dashoffset:0;opacity:0}}
@keyframes wordwave{0%,36%,100%{transform:translateY(0)}18%{transform:translateY(-7px)}}
@keyframes band{from{opacity:0;transform:scaleX(.2)}to{opacity:1;transform:none}}
@keyframes ldout{to{opacity:0;transform:translateY(-14px) scale(.92)}}
@keyframes barin{from{transform:scaleX(0)}to{transform:none}}
@keyframes monoin{from{opacity:0;transform:translateY(160px) scale(2.2)}to{opacity:1;transform:none}}
@keyframes odo{from{transform:translateY(1200px)}to{transform:none}}
.u{opacity:0;animation:up .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.i{opacity:0;animation:in 1s ease-out both}
.b,.grow{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:bar .8s cubic-bezier(.2,.7,.2,1) both}
.d{opacity:0;transform-box:fill-box;transform-origin:center;animation:dot .4s ease-out both}
.beat{animation:beat 1.6s ease-in-out infinite}
.drop{opacity:0;transform-box:fill-box;transform-origin:50% 70%;animation:drop 1s cubic-bezier(.2,.8,.2,1) both}
.t{animation:type 1.6s steps(60) both}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.4s cubic-bezier(.4,0,.2,1) both}
.shine{transform:translateX(-200px);animation:shine 5s ease-in-out infinite both}
.stand{opacity:0;transform-box:fill-box;transform-origin:bottom;animation:stand .95s cubic-bezier(.2,.75,.2,1) both}
.pop{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .48s cubic-bezier(.2,.9,.3,1.15) both}
.float{transform-box:fill-box;transform-origin:center;animation:flt 6s ease-in-out infinite}
.drift{transform-box:fill-box;transform-origin:center;animation:drift 10s ease-in-out infinite}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite}
.heart{transform-box:fill-box;transform-origin:center;animation:heart 1.6s ease-in-out infinite}
.tick{opacity:0;transform-box:fill-box;transform-origin:center;animation:tick 2.4s ease-in-out infinite}
.underline{opacity:0;stroke-dasharray:1;stroke-dashoffset:1;animation:underline 10s ease-out infinite}
.word-idle{transform-box:fill-box;transform-origin:center bottom;animation:wordwave 10s ease-in-out infinite}
.band{opacity:0;transform-box:fill-box;transform-origin:center;animation:band .7s cubic-bezier(.2,.75,.2,1) both}
.ld{transform-box:fill-box;transform-origin:center;animation:ldout .45s ease-in 1s both}
.barin{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:barin .5s cubic-bezier(.2,.7,.2,1) both}
.monoin{opacity:0;transform-box:fill-box;transform-origin:center;animation:monoin .45s cubic-bezier(.2,.7,.2,1) 1s both}
.odo{animation:odo 1.6s cubic-bezier(.3,.7,.1,1) both}
.orb-still{display:none}
@media (prefers-reduced-motion: reduce){.u,.i,.b,.grow,.d,.drop,.t,.draw,.stand,.pop,.float,.drift,.heart,.band,.monoin,.odo,.word-idle{animation:none!important;opacity:1!important;transform:none!important;clip-path:none!important;stroke-dashoffset:0!important}.beat{animation:none}.shine,.pulse,.ping,.tick,.comet,.underline,.ld,.orb-anim,.orb-sat{display:none!important;animation:none!important}.orb-still{display:inline!important}}
"""

_font_cache = {}


def font_css(keys):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        if fn not in _font_cache:
            with open(os.path.join(FONTS, fn), "rb") as f:
                _font_cache[fn] = base64.b64encode(f.read()).decode()
        out.append(f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
                   f"src:url(data:font/woff;base64,{_font_cache[fn]}) format('woff')}}")
    return "".join(out)


def svg(w, h, body, fonts, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
            f"<style>{font_css(fonts)}{CSS}</style>{body}</svg>")


# Every card in a README starts animating when the page loads, so cards further down
# wait a little longer: by the time you scroll to them they have not played yet.
START_OFFSET = {"orbit": 2.0, "climb": 4.0, "rhythm": 6.0}


def shift_start(content, off):
    """Push every CSS animation and SMIL begin in one card back by off seconds."""
    content = re.sub(r'(style="[^"]*animation-delay:)([\d.]+)s',
                     lambda m: f"{m[1]}{float(m[2]) + off:.2f}s", content)
    content = re.sub(r'begin="([\d.]+)s"', lambda m: f'begin="{float(m[1]) + off:g}s"', content)
    # elements with no delay of their own start at off instead of 0
    rule = f'[class]:not([style*="animation-delay"]){{animation-delay:{off:g}s}}'
    return content.replace("</style>", rule + "</style>", 1)


def write(name, content):
    off = START_OFFSET.get(name.split("-")[0].removesuffix(".svg"), 0)
    if off:
        content = shift_start(content, off)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content)//1024} KB)")


def at(s):
    return f' style="animation-delay:{s:.2f}s"'


def wrap(text, n):
    lines, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def card(w, h, fill=None):
    return f'<rect width="{w:.3f}" height="{h - GAP}" rx="14" fill="{fill or PAPER}"/>'


# ---- cover ------------------------------------------------------------------
def busiest_part(data):
    """Key of PARTS with the most contributions per hour in data['hours']."""
    hours = data.get("hours") or [0] * 24
    return max(PARTS, key=lambda p: sum(hours[h] for h in PARTS[p] if h < len(hours)) / len(PARTS[p]))


COVER_H = 560  # same height as the orbit card


def cover(data):
    """Editorial cover card with loading transition, headline stand-up, and floating collage."""
    # Laid out on an 880 x 650 canvas, then shrunk to the orbit card's height
    # so the cover doesn't dwarf the cards below it.
    s_cov = COVER_H / 650
    h = COVER_H + GAP
    card_h = COVER_H
    dark = THEME == "dark"
    surface = EMPTY if dark else "#ffffff"
    surf_stroke = f' stroke="{GREY_BAR}" stroke-width="1"'  # every collage box, both themes
    # The three collage tiles are stickers: same light-palette colours in both themes,
    # so their text never flips between white and dark.
    tile = THEMES["light"]
    on_dark_accent = "#ffffff"
    dark_ink = tile["INK"]
    sh_col, sh_op = "#000000", ("0.32" if dark else "0.09")

    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total_str = f"{year_total(data):,}"
    streak = stats.get("current_streak", 0)
    part = busiest_part(data)
    langs = [name for name, _ in (data.get("languages") or [])[:4]]
    tiles = {t[0]: t for t in TILES}
    res, pap, bld = tiles["research"], tiles["paper"], tiles["build"]

    b = [
        f'<defs>'
        f'<clipPath id="cov-clip"><rect width="{W:.3f}" height="{card_h}" rx="14"/></clipPath>'
        f'<filter id="cov-sh" x="-18%" y="-18%" width="136%" height="146%">'
        f'<feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="{sh_col}" flood-opacity="{sh_op}"/>'
        f'<feDropShadow dx="0" dy="1" stdDeviation="0.5" flood-color="#000000" flood-opacity="0.06"/>'
        f'</filter>'
        f'</defs>',
        card(W, h),
        '<g clip-path="url(#cov-clip)">',
        f'<g transform="translate({W * (1 - s_cov) / 2:.2f} 0) scale({s_cov:.4f})">',
        # 1. Top monogram & corner labels (no splash delay: immediate content)
        f'<g transform="translate({W/2:.0f} 22)"><g class="u"{at(0.05)}>'
        f'<text x="0" y="22" text-anchor="middle" font-family="{SERIF}" font-size="28" fill="{INK}">P</text>'
        f'<rect x="-25.5" y="28" width="9" height="9" fill="{MUSTARD}"/>'
        f'<rect x="-11.5" y="28" width="9" height="9" fill="{ACCENT}"/>'
        f'<rect x="2.5" y="28" width="9" height="9" fill="{GREEN}"/>'
        f'<rect x="16.5" y="28" width="9" height="9" fill="{BLUE}"/>'
        f'</g></g>',
        f'<text class="u"{at(0.85)} x="34" y="42" font-family="{SANS}" font-size="14" fill="{MUTED}">{escape(EYEBROW)}</text>',
        f'<text class="u"{at(0.85)} x="{W-34}" y="42" text-anchor="end" font-family="{SANS}" font-size="14" fill="{MUTED}">HCMC · {escape(year)}</text>',
        # 2. Headline lines (.stand from 0.08 s, 0.12 s apart)
        f'<text class="stand"{at(0.08)} x="{W/2:.0f}" y="216" text-anchor="middle" font-family="{SERIF}" '
        f'font-size="180" fill="{INK}">{escape(FIRST)}</text>',
        f'<text class="stand"{at(0.20)} x="{W/2:.0f}" y="398" text-anchor="middle" font-family="{SERIF}" '
        f'font-size="205" fill="{INK}">{escape(LAST)}</text>',
        f'<text class="stand"{at(0.32)} x="{W/2:.0f}" y="504" text-anchor="middle" font-family="{SERIF}" '
        f'font-size="84" fill="{INK}">{escape(TAGLINE)}</text>',
    ]

    # 3. Collage pieces (.pop from 0.55 s, 0.05 s apart, largest first)
    def pill(w_px, inner, r=16, h_px=32):
        return f'<rect width="{w_px:.1f}" height="{h_px}" rx="{r}" fill="{surface}"{surf_stroke} filter="url(#cov-sh)"/>{inner}'

    rw, rh = 164, 86
    research_svg = (
        f'<rect width="{rw}" height="{rh}" rx="8" fill="{tile['ACCENT']}"{surf_stroke} filter="url(#cov-sh)"/>'
        f'<text x="12" y="21" font-family="{MONO}" font-size="10" letter-spacing="1.2" fill="{on_dark_accent}" opacity="0.92">{escape(res[1])}</text>'
        f'<text x="12" y="62" font-family="{SERIF}" font-size="31" fill="{on_dark_accent}"><tspan font-style="italic">{escape(res[3])}</tspan> <tspan font-size="20">{escape(res[4])}</tspan></text>'
    )

    pw, ph = 124, 92
    paper_svg = (
        f'<rect width="{pw}" height="{ph}" rx="8" fill="{tile['MUSTARD']}"{surf_stroke} filter="url(#cov-sh)"/>'
        f'<text x="11" y="21" font-family="{MONO}" font-size="10" letter-spacing="1.2" fill="{dark_ink}" opacity="0.88">{escape(pap[1])}</text>'
        f'<text x="11" y="54" font-family="{SERIF}" font-size="29" fill="{dark_ink}">{escape(pap[3])}</text>'
        # blue is the only main colour readable on mustard (3.1:1), so the year is large text (24px)
        f'<text x="11" y="78" font-family="{SERIF}" font-size="18" fill="{dark_ink}"><tspan font-style="italic" font-size="24" fill="{tile['BLUE']}">{escape(pap[4])}</tspan> · IEEE</text>'
    )

    bw, bh = 112, 86
    build_svg = (
        f'<rect width="{bw}" height="{bh}" rx="8" fill="{tile['GREEN']}"{surf_stroke} filter="url(#cov-sh)"/>'
        f'<text x="11" y="21" font-family="{MONO}" font-size="10" letter-spacing="1.2" fill="{on_dark_accent}" opacity="0.95">{escape(bld[1])}</text>'
        f'<text x="11" y="53" font-family="{SERIF}" font-size="31" fill="{on_dark_accent}"><tspan font-style="italic" fill="{THEMES['dark']['MUSTARD']}">{escape(str(data.get("systems") or bld[3]))}</tspan> <tspan font-size="20">{escape(bld[4])}</tspan></text>'
        f'<text x="11" y="72" font-family="{SANS}" font-size="11" fill="{on_dark_accent}" opacity="0.95">shipped</text>'
    )

    def chip(val_svg, label_txt, min_w=118):
        w_px = max(min_w, round(len(label_txt) * 6.5 + 24))
        body = (
            f'<rect width="{w_px}" height="62" rx="8" fill="{surface}"{surf_stroke} filter="url(#cov-sh)"/>'
            f'{val_svg}'
            f'<text x="12" y="49" font-family="{MONO}" font-size="10" letter-spacing="1.1" fill="{MUTED}">{escape(label_txt)}</text>'
        )
        return w_px, 62, body

    cw, ch, contrib_svg = chip(
        f'<text x="12" y="34" font-family="{SERIF}" font-size="25" fill="{INK}">'
        f'{escape(year)} · <tspan font-style="italic" fill="{GREEN}">{total_str}</tspan></text>',
        "CONTRIBUTIONS",
        min_w=max(118, round((len(year) + 3 + len(total_str)) * 12 + 28)),
    )

    month_totals = {}
    for d in days:
        if d["date"][:4] == year and d.get("count"):
            m = int(d["date"][5:7])
            month_totals[m] = month_totals.get(m, 0) + d["count"]
    busiest_chip = None
    if month_totals:
        best_m = max(month_totals, key=month_totals.get)
        best_m_name = datetime.date(int(year), best_m, 1).strftime("%b")
        best_m_cnt = f"{month_totals[best_m]:,}"
        bw_m, bh_m, busiest_svg = chip(
            f'<text x="12" y="34" font-family="{SERIF}" font-size="25" fill="{INK}">'
            f'{escape(best_m_name)} · <tspan font-style="italic" fill="{MUSTARD_INK}">{best_m_cnt}</tspan></text>',
            "BUSIEST MONTH",
            min_w=max(124, round((len(best_m_name) + 3 + len(best_m_cnt)) * 12 + 28)),
        )
        busiest_chip = (bw_m * bh_m, 68, 266, busiest_svg, False)

    part_text = f"mostly {part}"
    part_w = max(116, len(part_text) * 6.0 + 28)
    part_svg = pill(part_w, f'<text x="{part_w/2:.1f}" y="20" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{INK}">mostly <tspan fill="{BLUE}">{escape(part)}</tspan></text>')

    streak_w = max(116, len(f"{streak}-day streak") * 6.4 + 28)
    streak_svg = pill(
        streak_w,
        f'<text x="{streak_w/2:.1f}" y="20" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{INK}">'
        f'<tspan font-family="{SERIF}" font-style="italic" font-size="16" fill="{ACCENT}">{streak}</tspan>-day streak</text>',
    )

    pieces = [
        (rw * rh, 500, 208, research_svg, False),
        (pw * ph, 248, 300, paper_svg, False),
        (bw * bh, 746, 72, build_svg, False),
        (cw * ch, W - 34 - cw, 224, contrib_svg, False),
        (part_w * 32, 92, 196, part_svg, False),
        (streak_w * 32, 682 - streak_w / 2, 398, streak_svg, False),
    ]
    if busiest_chip:
        pieces.append(busiest_chip)
    if langs:
        lang_text = " · ".join(langs)
        lang_svg_txt = f' <tspan fill="{ACCENT}">·</tspan> '.join(escape(l) for l in langs)
        lang_w = max(130, len(lang_text) * 6.2 + 32)
        lang_svg = pill(lang_w, f'<text x="{lang_w/2:.1f}" y="20" text-anchor="middle" font-family="{SANS}" font-size="12.5" fill="{INK}">{lang_svg_txt}</text>')
        pieces.append((lang_w * 32, (W - lang_w) / 2, 526, lang_svg, False))

    squares = [
        (26, 17, 814, 388, GREEN),
        (24, 16, 46, 114, MUSTARD),
        (22, 14, 650, 544, ACCENT),
        (18, 13, 794, 174, BLUE),
        (18, 13, 128, 384, ACCENT),
        (16, 11, 208, 546, GREEN),
        (16, 10, 34, 344, BLUE),
    ]
    for sw, sh, sx, sy, scol in squares:
        pieces.append((sw * sh, sx, sy, f'<rect width="{sw}" height="{sh}" rx="2.5" fill="{scol}"/>', True))

    pieces.sort(key=lambda item: item[0], reverse=True)
    p_idx = sq_idx = 0
    for i, (_, px, py, inner, is_sq) in enumerate(pieces):
        if is_sq:
            cls = "float drift"
            dur = 9.0 + (sq_idx % 7) * 0.5
            fdel = 1.80 + sq_idx * 0.25
            sq_idx += 1
        else:
            cls = "float"
            dur = 5.0 + (p_idx % 7) * 0.5
            fdel = 1.80 + p_idx * 0.25
            p_idx += 1
        b.append(f'<g transform="translate({px:.1f} {py:.1f})"><g class="pop"{at(0.55 + i * 0.05)}>'
                 f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{fdel:.2f}s">{inner}</g></g></g>')

    # 4. Bottom centred PORTFOLIO pill (~0.95 s)
    btn_w, btn_h = 136, 36
    btn_txt = (f'<text x="{btn_w/2:.1f}" y="22.5" text-anchor="middle" font-family="{SANS}" '
               f'font-weight="600" font-size="13.5" letter-spacing="0.6" fill="{INK}">PORTFOLIO <tspan fill="{ACCENT}">↗</tspan></text>')
    b.append(f'<g transform="translate({(W - btn_w)/2:.1f} 592)"><g class="u"{at(0.95)}>'
             f'{pill(btn_w, btn_txt, r=18, h_px=btn_h)}</g></g>')
    b.append("</g></g>")

    label = (f"{FIRST} {LAST}, {TAGLINE}. {EYEBROW}. "
             f"{total_str} contributions, {streak}-day streak, mostly {part}.")
    return svg(W, h, "".join(b), ["serif", "serif-i", "sans", "sans-b", "mono"], label)


def _spiral_span(theta):
    span = theta - math.pi / 2
    while span <= 0.2:
        span += 2 * math.pi
    return span


def spiral_path(theta: float, rx: float, ry: float, cx: float, cy: float,
                start: float = 1.45, steps: int = 24) -> str:
    """SVG path M..L.. from 6 o'clock (radius start*x) clockwise to theta (radius 1*x)."""
    span = _spiral_span(theta)
    a0 = math.pi / 2
    pts = []
    for j in range(steps + 1):
        t = j / steps
        a = a0 + span * t
        r = start - (start - 1.0) * t
        x = round(cx + math.cos(a) * rx * r, 1) + 0.0
        y = round(cy + math.sin(a) * ry * r, 1) + 0.0
        pts.append(f"{x:g},{y:g}")
    return f"M{pts[0]}L" + "L".join(pts[1:])


ORBIT_PERIOD = 14.0


def _kt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


def orbit_card(data):
    """Ring of every day of the year wheeling in clockwise from below, with an odometer total."""
    days, today = year_days(data)
    n = len(days)
    card_h = 560
    h = card_h + GAP
    cx, cy = W / 2, card_h / 2
    rx, ry = 324.0, 188.0

    past_nz = sorted(d["count"] for d in days if d["count"])
    cuts = [past_nz[int(len(past_nz) * q)] for q in (.25, .55, .85)] if past_nz else [1, 2, 3]

    # Single-pass spiral entrance (plays once over 2.1s and holds — never disappears mid-read)
    today_iso = today.isoformat()
    today_pos = None
    anim, still = [], []
    for i, d in enumerate(days):
        count = d["count"]
        future = count is None
        lv = 0 if future else level_of(count, cuts)
        s = round((5 + lv * 2) * (W / 680), 1) if lv else round(4 * (W / 680), 1)
        jit = (150 + (i % 3) * 20 + lv * 6) / 170
        rx_i, ry_i = rx * jit, ry * jit
        theta = 2 * math.pi * i / n - math.pi / 2
        fx = round(cx + math.cos(theta) * rx_i - s / 2, 1) + 0.0
        fy = round(cy + math.sin(theta) * ry_i - s / 2, 1) + 0.0
        if d["date"] == today_iso:
            today_pos = (fx + s / 2, fy + s / 2, s)
        col = LEVELS[lv]
        op = 0.35 if future else (0.7 if lv == 0 else 1)

        span = _spiral_span(theta)
        raw_dur = 0.5 + span / (2 * math.pi) * 1.4
        begin = max(0.10, round(2.1 - raw_dur, 2))
        dur = round(2.1 - begin, 2)
        path = spiral_path(theta, rx_i, ry_i, cx, cy, steps=14)

        anim.append(
            f'<rect x="{-s/2:.1f}" y="{-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" rx="1.5" fill="{col}" opacity="0">'
            f'<animateMotion path="{path}" begin="{begin:g}s" dur="{dur:g}s" fill="freeze" '
            f'calcMode="spline" keyPoints="0;1" keyTimes="0;1" keySplines="0.35 0.15 0.2 1"/>'
            f'<animate attributeName="opacity" values="0;{op}" begin="{begin:g}s" '
            f'dur="{max(0.15, round(dur * 0.25, 2)):g}s" fill="freeze"/>'
            f'</rect>'
        )
        op_attr = f' opacity="{op}"' if op != 1 else ""
        still.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{s:.1f}" height="{s:.1f}" rx="1.5" fill="{col}"{op_attr}/>')

    stats = data.get("stats") or {}
    total = year_total(data)
    total_str = f"{total:,}"
    fs = 52
    y1, y2, y3 = 252, 304, 344
    digit_w, comma_w, gap_w, suffix_w = 23.0, 11.4, 11.0, 250.0
    num_w = sum(comma_w if ch == "," else digit_w for ch in total_str)
    x0 = cx - (num_w + gap_w + suffix_w) / 2

    odo_parts = [f'<svg x="{x0 - 4:.1f}" y="{y1 - 46}" width="{num_w + 10:.1f}" height="58" viewBox="0 0 {num_w + 10:.1f} 58">']
    cur_x, col_idx = 4.0, 0
    for ch in total_str:
        if ch == ",":
            odo_parts.append(
                f'<text x="{cur_x + comma_w/2:.1f}" y="46" text-anchor="middle" '
                f'font-family="{SERIF}" font-style="italic" font-size="{fs}" fill="{INK}">,</text>'
            )
            cur_x += comma_w
            continue
        n_val = int(ch)
        digits = [(n_val - (20 - k)) % 10 for k in range(21)]
        cx_col = cur_x + digit_w / 2
        tspans = "".join(f'<tspan x="{cx_col:.1f}" dy="60">{d}</tspan>' for d in digits[1:])
        odo_parts.append(
            f'<g class="odo"{at(0.45 + col_idx * 0.10)}>'
            f'<text x="{cx_col:.1f}" y="{46 - 20 * 60}" text-anchor="middle" '
            f'font-family="{SERIF}" font-style="italic" font-size="{fs}" fill="{INK}">'
            f'{digits[0]}{tspans}</text></g>'
        )
        cur_x += digit_w
        col_idx += 1
    odo_parts.append("</svg>")

    tz_off = data.get("tz_offset", 7)
    tzs = f"UTC{'+' if tz_off >= 0 else '-'}{abs(tz_off)}"
    upd_note = ""
    updated_raw = (data.get("updated") or "").strip()
    if updated_raw:
        try:
            utc_dt = datetime.datetime.strptime(updated_raw.replace(" UTC", ""), "%Y-%m-%d %H:%M")
            local_dt = utc_dt + datetime.timedelta(hours=tz_off)
            upd_note = f" · Updated {local_dt:%b %d, %H:%M} {tzs}"
        except ValueError:
            pass
    caption = f"Each square is a day in {today.year}{upd_note}."

    today_ping = ""
    if today_pos:
        # Idle: a square frame breathing around today's square (the rhythm card has the round ping)
        tx_, ty_, ts_ = today_pos
        fs_ = ts_ + 7
        today_ping = (
            f'<rect class="tick"{at(2.30)} x="{tx_ - fs_ / 2:.1f}" y="{ty_ - fs_ / 2:.1f}" width="{fs_:.1f}" '
            f'height="{fs_:.1f}" rx="2.5" fill="none" stroke="{INK}" stroke-width="1.5" '
            f'vector-effect="non-scaling-stroke" opacity="0"/>'
        )

    # Planetary ring tracks + two orbiting satellites (continuous idle motion)
    orx, ory = 352.0, 204.0
    irx, iry = 266.0, 154.0
    outer_path = f"M{cx:.1f},{cy - ory:.1f}A{orx:.1f},{ory:.1f} 0 1,1 {cx - 0.1:.1f},{cy - ory:.1f}Z"
    inner_path = f"M{cx:.1f},{cy + iry:.1f}A{irx:.1f},{iry:.1f} 0 1,1 {cx + 0.1:.1f},{cy + iry:.1f}Z"
    planetary_rings = (
        f'<ellipse class="i"{at(0.60)} cx="{cx:.1f}" cy="{cy:.1f}" rx="{orx:.1f}" ry="{ory:.1f}" '
        f'fill="none" stroke="{MUTED}" stroke-opacity="0.24" stroke-width="1" stroke-dasharray="3 5"/>'
        f'<ellipse class="i"{at(0.60)} cx="{cx:.1f}" cy="{cy:.1f}" rx="{irx:.1f}" ry="{iry:.1f}" '
        f'fill="none" stroke="{MUTED}" stroke-opacity="0.14" stroke-width="0.9"/>'
        f'<g class="orb-sat" opacity="0">'
        f'<circle r="8.5" fill="{BLUE}" fill-opacity="0.18"/>'
        f'<circle r="4" fill="{BLUE}"/>'
        f'<animateMotion path="{outer_path}" begin="2.1s" dur="22s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;1" begin="2.1s" dur="0.6s" fill="freeze"/>'
        f'</g>'
        f'<g class="orb-sat" opacity="0">'
        f'<circle r="6.5" fill="{MUSTARD}" fill-opacity="0.22"/>'
        f'<circle r="3.2" fill="{MUSTARD}"/>'
        f'<animateMotion path="{inner_path}" begin="2.2s" dur="30s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;1" begin="2.2s" dur="0.6s" fill="freeze"/>'
        f'</g>'
    )

    body = [
        f'<defs><clipPath id="orb-clip"><rect width="{W:.3f}" height="{card_h}" rx="14"/></clipPath></defs>',
        card(W, h),
        '<g clip-path="url(#orb-clip)">',
        planetary_rings,
        f'<g class="orb-anim">{"".join(anim)}</g>',
        f'<g class="orb-still">{"".join(still)}</g>',
        today_ping,
        '</g>',
        f'<g class="stand" style="animation-delay:0.35s;font-size:{fs}px;transform-box:view-box;transform-origin:{cx:.0f}px {y1}px">',
        "".join(odo_parts),
        f'<text x="{x0 + num_w + gap_w:.1f}" y="{y1}" font-family="{SERIF}" font-size="{fs}" fill="{INK}">contributions,</text>',
        "</g>",
        f'<text class="stand"{at(0.50)} x="{cx:.0f}" y="{y2}" text-anchor="middle" font-family="{SERIF}" font-size="{fs}" fill="{INK}">one day at a time</text>',
        f'<text class="u"{at(0.95)} x="{cx:.0f}" y="{y3}" text-anchor="middle" font-family="{SANS}" font-size="15" fill="{MUTED}">{escape(caption)}</text>',
    ]
    label = f"{total_str} contributions, one day at a time. {caption}"
    return svg(W, h, "".join(body), ["serif", "serif-i", "sans"], label)


def _local_date(stamp, tz):
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz).date().isoformat()


def climb_card(data):
    """Editorial climb card: left Jan-to-current monthly contributions + running line, right daily stacked types."""
    card_h = 360
    h = card_h + GAP
    days = data.get("days") or []
    ref = datetime.date.fromisoformat(days[-1]["date"]) if days else datetime.date.today()
    ym = ref.strftime("%Y-%m")
    mname = ref.strftime("%B")
    ndays = calendar.monthrange(ref.year, ref.month)[1]

    lx, lw = 46, 398
    rx = 472
    rw = W - 46 - rx
    top, base = 120, 264
    chart_h = base - top

    mcounts = [0] * ref.month
    for d in days:
        if d["date"][:4] == str(ref.year):
            idx = int(d["date"][5:7]) - 1
            if 0 <= idx < ref.month:
                mcounts[idx] += d["count"]
    left_cap = f"{ref.year} · contributions per month, running total"
    m_total = sum(d["count"] for d in days if d["date"].startswith(ym))

    b = [
        card(W, h),
        f'<text class="stand"{at(0.05)} x="{W/2:.0f}" y="62" text-anchor="middle" '
        f'font-family="{SERIF}" font-size="42" fill="{INK}">The climb, month by month</text>',
        f'<text class="i"{at(0.25)} x="{lx}" y="100" font-family="{SANS}" font-size="13.5" fill="{MUTED}">'
        f'{escape(left_cap)}</text>',
        f'<text class="i"{at(0.25)} x="{rx}" y="100" font-family="{SANS}" font-size="13.5" fill="{MUTED}">'
        f'This month · <tspan fill="{INK}">{escape(mname)}</tspan> · <tspan fill="{INK}">{m_total:,}</tspan> so far</text>',
    ]

    # Left: monthly bars Jan -> current month + running total line
    slot = lw / 12
    bw = slot * 0.64
    bx_off = (slot - bw) / 2
    max_m = max(mcounts) or 1
    tot_m = sum(mcounts)
    tot_denom = tot_m or 1
    cum = 0
    pts = []
    month_bars = []
    best_i = mcounts.index(max_m) if any(mcounts) else -1
    for i, c in enumerate(mcounts):
        bx = lx + i * slot + bx_off
        if c == 0:
            month_bars.append(
                f'<rect class="b"{at(0.55 + i * 0.07)} x="{bx:.1f}" y="{base - 3}" '
                f'width="{bw:.1f}" height="3" rx="1.5" fill="{EMPTY}"/>'
            )
        else:
            bh = max(4.0, c / max_m * (chart_h - 28))
            fill = BLUE if i == ref.month - 1 else ACCENT if i == best_i else MUSTARD
            op = "" if i == ref.month - 1 else ' fill-opacity="0.88"'
            month_bars.append(
                f'<rect class="b"{at(0.55 + i * 0.07)} x="{bx:.1f}" y="{base - bh:.1f}" '
                f'width="{bw:.1f}" height="{bh:.1f}" rx="3" fill="{fill}"{op}>'
                f'<title>{c:,} in {datetime.date(ref.year, i + 1, 1):%B}</title></rect>'
            )
        cum += c
        pts.append((lx + i * slot + slot / 2, base - (cum / tot_denom) * (chart_h - 18)))

    b.append(f'<rect x="{lx}" y="{base}" width="{lw}" height="1" fill="{EMPTY}"/>')
    b.append(f'<g class="climb-months">{"".join(month_bars)}</g>')
    peak_m_lbl = ""
    if tot_m:
        # Number on the tallest month, so the bars have a scale. The current
        # month carries the running-total dot and label, so there the number
        # goes inside the top of its (blue) bar instead of above it.
        pi = mcounts.index(max_m)
        p_top = base - (chart_h - 28)
        p_txt = f"{max_m:,}"
        p_x = lx + pi * slot + slot / 2
        p_at = at(0.55 + pi * 0.07 + 0.3)
        if pi == ref.month - 1:
            fs = min(10.5, (bw - 2) / (len(p_txt) * 0.6))
            peak_m_lbl = (f'<text class="i"{p_at} x="{p_x:.1f}" y="{p_top + 4 + fs:.1f}" text-anchor="middle" '
                          f'font-family="{MONO}" font-size="{fs:.1f}" fill="{PAPER}">{p_txt}</text>')
        else:
            peak_m_lbl = (f'<text class="i"{p_at} x="{p_x:.1f}" y="{p_top - 6:.1f}" text-anchor="middle" '
                          f'font-family="{MONO}" font-size="10.5" fill="{MUTED}" stroke="{PAPER}" '
                          f'stroke-width="3" stroke-linejoin="round" paint-order="stroke">{p_txt}</text>')
    for i in range(12):
        col_l = BLUE if i == ref.month - 1 else MUTED
        op_l = ' opacity="0.45"' if i >= ref.month else ""
        b.append(
            f'<text class="i"{at(0.30)} x="{lx + i * slot + slot / 2:.1f}" y="{base + 19}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="12" fill="{col_l}"{op_l}>'
            f'{"JFMAMJJASOND"[i]}</text>'
        )

    # Year in three numbers under the axis: ink + one main colour each, like the cover chips
    if tot_m:
        active_m = sum(1 for c in mcounts if c)  # out of the months so far, not 12
        active_d = sum(1 for d in days if d["date"][:4] == str(ref.year) and d["count"])
        year_stats = (  # the year total is already on the cover and the orbit card
            ("PER MONTH", f'<tspan font-style="italic" fill="{BLUE}">{round(tot_m / ref.month):,}</tspan> · avg'),
            ("ACTIVE DAYS", f'<tspan font-style="italic" fill="{GREEN}">{active_d}</tspan> · of {ref.timetuple().tm_yday}'),
            ("ACTIVE MONTHS", f'<tspan font-style="italic" fill="{MUSTARD_INK}">{active_m}</tspan> · of {ref.month}'),
        )
        sy_at = at(0.55 + ref.month * 0.07 + 0.4)
        stats_svg = "".join(
            # centred under each third of the chart (Jan-Apr, May-Aug, Sep-Dec)
            f'<text x="{lx + (j + 0.5) * lw / 3:.1f}" y="324" text-anchor="middle" font-family="{SERIF}" font-size="22" fill="{INK}">{val}</text>'
            f'<text x="{lx + (j + 0.5) * lw / 3:.1f}" y="342" text-anchor="middle" font-family="{MONO}" font-size="10" letter-spacing="1.1" '
            f'fill="{MUTED}">{lbl}</text>'
            for j, (lbl, val) in enumerate(year_stats)
        )
        b.append(f'<g class="u"{sy_at}>{stats_svg}</g>')

    comet_dur = 4.8
    kt_arr = _kt(2.2 / comet_dur)  # the comet lands on the tip here
    kt_fire = _kt(2.21 / comet_dur)
    kt_ring = _kt(3.6 / comet_dur)  # ring fully spread and faded
    if len(pts) >= 2:
        line_delay = 0.55 + ref.month * 0.07 + 0.08
        pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        b.append(
            f'<polyline class="draw"{at(line_delay)} pathLength="1" points="{pts_str}" '
            f'fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        )
        comet_path = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        b.append(
            f'<circle class="comet" r="3" fill="{INK}" opacity="0">'
            f'<animateMotion path="{comet_path}" begin="3.2s" dur="{comet_dur:g}s" repeatCount="indefinite" '
            f'calcMode="spline" keyPoints="0;1;1" keyTimes="0;{kt_arr};1" '
            f'keySplines="0.2 0.7 0.2 1;0 0 1 1"/>'
            f'<animate attributeName="opacity" values="0;1;1;0;0" '
            f'keyTimes="0;{_kt(0.15 / comet_dur)};{_kt(2.0 / comet_dur)};{kt_arr};1" '
            f'begin="3.2s" dur="{comet_dur:g}s" repeatCount="indefinite"/>'
            f'</circle>'
        )
        dot_delay = line_delay + 1.15
    else:
        dot_delay = 1.25
    b.append(peak_m_lbl)  # after the line, so the line passes behind it

    ex, ey = pts[-1]
    # SMIL, not CSS: same clock and cycle as the comet, so the ring fires the moment it lands
    ring = (f'begin="3.2s" dur="{comet_dur:g}s" repeatCount="indefinite" '
            f'keyTimes="0;{kt_arr};{kt_fire};{kt_ring};1" calcMode="spline" '
            f'keySplines="0 0 1 1;0 0 1 1;0.2 0.7 0.2 1;0 0 1 1"')
    b.append(
        f'<circle class="pulse" cx="{ex:.1f}" cy="{ey:.1f}" r="4" '
        f'fill="none" stroke="{INK}" stroke-width="1.5" opacity="0">'
        f'<animate attributeName="r" values="4;4;4;16;16" {ring}/>'
        f'<animate attributeName="opacity" values="0;0;0.6;0;0" {ring}/>'
        f'</circle>'
    )
    b.append(f'<circle class="d"{at(dot_delay)} cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{INK}"/>')

    # Right: this month day-by-day stacked by type + legend with last-month comparison
    mdays = {d["date"]: d["count"] for d in days if d["date"].startswith(ym)}
    tz = datetime.timezone(datetime.timedelta(hours=data.get("tz_offset", 7)))
    m_cfg = data.get("month") or {}
    raw_counts = dict(m_cfg["counts"]) if m_cfg.get("month") == ym else None
    prev_cfg = m_cfg.get("prev") or {}
    prev = dict(prev_cfg.get("counts") or {}) if raw_counts is not None else None
    pname = datetime.date.fromisoformat(prev_cfg["month"] + "-01").strftime("%b") if prev and prev_cfg.get("month") else ""
    monthly = {x["month"]: x["count"] for x in (data.get("stats") or {}).get("monthly") or []}

    def with_other(c_map, cal_total):
        known = sum(c_map.get(k, 0) for k, _, _ in MONTH_KINDS[:5])
        c_map["other"] = max(0, (cal_total if cal_total is not None else known) - known)
        return c_map

    ev_key_to_field = {"commit": "commits", "pr": "pull_requests", "review": "reviews",
                       "issue": "issues", "repo": "repos", "other": "other"}
    ym_events = [e for e in (data.get("month_events") or []) if _local_date(e[0], tz).startswith(ym)]
    if raw_counts is not None:
        legend_counts = with_other(raw_counts, m_total)
    else:
        by_type = type_counts({**data, "month_events": ym_events}, ym, m_total)
        legend_counts = {ev_key_to_field[k]: v for k, v in by_type.items() if k in ev_key_to_field}

    if prev:
        prev = with_other(prev, monthly.get(prev_cfg.get("month")))
    prev_ym = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    prev_total = monthly.get(prev_ym)
    if prev_total is not None:
        pm = (ref.replace(day=1) - datetime.timedelta(days=1)).strftime("%B")
        b.append(
            f'<text class="i"{at(0.45)} x="{W - 46}" y="100" text-anchor="end" font-family="{SANS}" '
            f'font-size="11.5" fill="{MUTED}">{prev_total:,} in all of {escape(pm)}</text>'
        )

    ev_by_day = {}
    for stamp, kind in ym_events:
        ds = _local_date(stamp, tz)
        field = ev_key_to_field.get(kind, "other")
        day_map = ev_by_day.setdefault(ds, {})
        day_map[field] = day_map.get(field, 0) + 1

    kind_color = {
        "commits": BLUE,
        "pull_requests": GREEN,
        "reviews": MUSTARD,
        "issues": ACCENT,
        "repos": MUTED,
        "other": EMPTY,
    }
    dslot = rw / ndays
    dw = dslot * 0.68
    dx_off = (dslot - dw) / 2
    peak = max(list(mdays.values()) + [1])
    has_events = bool(ev_by_day)
    legend_known = sum(legend_counts.get(k, 0) for k, _, _ in MONTH_KINDS)

    day_cols = []
    today_top = None
    peak_lbl = None
    for i in range(ndays):
        ds = f"{ym}-{i + 1:02d}"
        dx = rx + i * dslot + dx_off
        delay = 0.70 + (i / max(1, ndays - 1)) * 1.40
        if ds not in mdays or mdays[ds] == 0:
            op = ' opacity="0.45"' if ds not in mdays else ""
            day_cols.append(
                f'<g><rect class="i"{at(0.45 + i * 0.015)} x="{dx:.1f}" y="{base - 3}" '
                f'width="{dw:.1f}" height="3" rx="1.5" fill="{EMPTY}"{op}/></g>'
            )
            continue

        c = mdays[ds]
        col_h = max(4.0, c / peak * (chart_h - 14))
        day_map = dict(ev_by_day.get(ds) or {})
        if not has_events and raw_counts is not None and legend_known > 0:
            day_map = {k: legend_counts.get(k, 0) for k, _, _ in MONTH_KINDS if legend_counts.get(k, 0) > 0}
        day_sum = sum(day_map.values())
        if day_sum == 0:
            day_map = {"other": c}
            day_sum = c
        elif has_events and day_sum < c:
            day_map["other"] = day_map.get("other", 0) + (c - day_sum)
            day_sum = c

        segs = []
        cur_y = float(base)
        for field, _, _ in MONTH_KINDS:
            sc = day_map.get(field, 0)
            if sc <= 0:
                continue
            seg_h = sc / day_sum * col_h
            next_y = cur_y - seg_h
            col = kind_color[field]
            extra = f' stroke="{MUTED}" stroke-width="0.6"' if field == "other" else ""
            segs.append(
                f'<rect x="{dx:.1f}" y="{next_y:.1f}" width="{dw:.1f}" height="{max(1.0, cur_y - next_y):.1f}" '
                f'rx="1.5" fill="{col}"{extra}/>'
            )
            cur_y = next_y
        segs.append(f'<title>{c} on {ds}</title>')
        day_cols.append(f'<g class="b"{at(delay)}>{"".join(segs)}</g>')
        today_top = (dx + dw / 2, cur_y, delay)
        if c == peak and peak_lbl is None:
            peak_lbl = (dx + dw / 2, cur_y, delay, ds)

    b.append(f'<rect x="{rx}" y="{base}" width="{rw}" height="1" fill="{EMPTY}"/>')
    b.append(f'<g class="climb-days">{"".join(day_cols)}</g>')
    if today_top:
        # Idle: a small "recording" light blinking above today's column
        tx_, ty_, tdel = today_top
        b.append(f'<g class="i"{at(tdel + 0.8)}><path class="beat"{at(3.20)} '
                 f'd="M{tx_ - 4.5:.1f},{ty_ - 12:.1f}h9l-4.5,6z" fill="{MUSTARD}"/></g>')
    if peak_lbl:
        # Number on the busiest day; sits above the blinking light if that day is today
        px_, py_, pdel, pds = peak_lbl
        lift = 17 if today_top and abs(today_top[0] - px_) < 0.1 else 5
        b.append(
            f'<text class="i"{at(pdel + 0.3)} x="{px_:.1f}" y="{py_ - lift:.1f}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="10.5" fill="{MUTED}">{peak}</text>'
        )
    for d in range(1, ndays + 1, 5):
        b.append(
            f'<text class="i"{at(0.35)} x="{rx + (d - 1) * dslot + dslot / 2:.1f}" y="{base + 19}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="12" fill="{MUTED}">{d}</text>'
        )

    # Legend with month.counts and last-month comparison
    leg_items = []
    leg_rows = []
    for field, one, many in MONTH_KINDS:
        n = legend_counts.get(field, 0)
        if n <= 0:
            continue
        lbl = one if n == 1 else many
        main_txt = f"{lbl} {n:,}"
        comp_txt = ""
        comp_col = MUTED
        if prev is not None and field != "other":
            p = prev.get(field, 0)
            up = n > p
            comp_txt = f"{'↑ ' if up else ''}{pname} {p:,}"
            comp_col = BLUE if up else MUTED
        item_w = 14 + len(main_txt) * 6.4 + (8 + len(comp_txt) * 6.8 if comp_txt else 0) + 16
        leg_rows.append((field, main_txt, comp_txt, comp_col, item_w))
    # Lay the legend out as a two-column grid so the second column lines up.
    col0_w = max((r[4] for r in leg_rows[0::2]), default=0)
    col1_w = max((r[4] for r in leg_rows[1::2]), default=0)
    ncols = 2 if col0_w + col1_w <= rw + 4 else 1
    grid_w = (col0_w + col1_w if ncols == 2 else col0_w) - 16  # item_w carries 16px of trailing space
    leg_x = rx + max(0.0, (rw - grid_w) / 2)  # centred under the daily chart, like the year stats on the left
    for k, (field, main_txt, comp_txt, comp_col, item_w) in enumerate(leg_rows):
        cur_lx = leg_x + (col0_w if ncols == 2 and k % 2 else 0)
        cur_ly = float(base + 38) + (k // ncols) * 18
        stroke = f' stroke="{MUTED}" stroke-width="0.8"' if field == "other" else ""
        leg_items.append(
            f'<rect x="{cur_lx:.1f}" y="{cur_ly - 8:.1f}" width="8" height="8" rx="1.5" '
            f'fill="{kind_color[field]}"{stroke}/>'
            f'<text x="{cur_lx + 12:.1f}" y="{cur_ly:.1f}" font-family="{SANS}" font-size="12" fill="{INK}">'
            f'{escape(main_txt)}'
            + (f'<tspan font-family="{MONO}" font-size="11" fill="{comp_col}">  {escape(comp_txt)}</tspan>' if comp_txt else "")
            + '</text>'
        )
    if leg_items:
        b.append(f'<g class="u"{at(1.40)}>{"".join(leg_items)}</g>')
    else:
        b.append(
            f'<text class="u"{at(1.40)} x="{rx}" y="{base + 42}" font-family="{SANS}" '
            f'font-size="12.5" fill="{MUTED}">No contributions in {escape(mname)}</text>'
        )

    label = (f"The climb, month by month. {ref.year}: {tot_m:,} total. "
             f"This month ({mname}): {m_total:,} contributions.")
    return svg(W, h, "".join(b), ["serif", "serif-i", "sans", "mono"], label)


def _contiguous_run(cols):
    best = cur = [cols[0]]
    for c in cols[1:]:
        cur = cur + [c] if c == cur[-1] + 1 else [c]
        if len(cur) > len(best):
            best = cur
    return best[0], best[-1]


def _word_w(word, fs):
    return sum(0.28 if ch in "ilfjrt.,-!" else 0.68 if ch in "mwMW" else 0.46 for ch in word) * fs


def _clean_words(raw_words):
    """Keep ASCII words so Latin-only Instrument Serif never falls back to system fonts."""
    return sorted(((w, c) for w, c in raw_words if w and w.isascii()), key=lambda kv: -kv[1])


def rhythm_card(data):
    """Editorial rhythm card: left 7x24 dot grid with busiest-part band last, right commit words."""
    card_h = 360
    h = card_h + GAP

    if data.get("week_hours") or data.get("days"):
        grid, _, _ = week_grid(data)
    else:
        grid = [[0] * 24 for _ in range(7)]

    tz = data.get("tz_offset", 7)
    tzs = f"UTC{'+' if tz >= 0 else '-'}{abs(tz)}"
    total = sum(map(sum, grid))

    if sum(data.get("hours") or []) > 0:
        part = busiest_part(data)
    elif total > 0:
        part = busiest_part({"hours": [sum(r[hr] for r in grid) for hr in range(24)]})
    else:
        part = busiest_part(data)

    bwd, bhr = max(((wd, hr) for wd in range(7) for hr in range(24)), key=lambda wh: grid[wh[0]][wh[1]])
    if total > 0:
        insight_svg = (
            f'Mostly <tspan fill="{BLUE}">{escape(part)}</tspan>, '
            f'busiest {WEEKDAYS[bwd][:3]} · {hour_label(bhr).upper()}'
        )
        insight_txt = f"Mostly {part}, busiest {WEEKDAYS[bwd][:3]} · {hour_label(bhr).upper()}"
    else:
        insight_svg = f'<tspan fill="{MUTED}">No timed contributions yet</tspan>'
        insight_txt = "No timed contributions yet"

    lx = 46
    gx, gy = 84, 166
    col_step, row_step = 16.8, 16.5

    b = [
        card(W, h),
        f'<text class="stand"{at(0.05)} x="{W/2:.0f}" y="62" text-anchor="middle" '
        f'font-family="{SERIF}" font-size="42" fill="{INK}">How the week sounds</text>',
        f'<text class="u"{at(0.20)} x="{lx}" y="102" font-family="{MONO}" font-size="11" '
        f'letter-spacing="1.6" fill="{MUTED}">WHEN I COMMIT</text>',
        f'<text class="u"{at(0.30)} x="{lx}" y="132" font-family="{SERIF}" font-size="25" '
        f'fill="{INK}">{insight_svg}</text>',
    ]

    # Faint blue band behind the busiest part's columns (animates last at ~2.5s, label at ~2.85s)
    part_cols = sorted((hr - 6) % 24 for hr in PARTS[part])
    c0, c1 = _contiguous_run(part_cols)
    band_x = gx + c0 * col_step - 2
    band_w = (c1 - c0 + 1) * col_step + 4
    band_y = gy - 4
    band_h = 7 * row_step + 8
    b.append(
        f'<rect class="band"{at(1.35)} x="{band_x:.1f}" y="{band_y:.1f}" '
        f'width="{band_w:.1f}" height="{band_h:.1f}" rx="6" fill="{BLUE}" fill-opacity="0.09"/>'
    )
    b.append(
        f'<text class="u"{at(1.55)} x="{band_x + band_w / 2:.1f}" y="{gy - 10}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="11" letter-spacing="1.2" fill="{BLUE}">{escape(part.upper())}</text>'
    )

    # 7 x 24 dots, rows Mon..Sun, columns 6 AM -> 6 AM
    nz = sorted(c for r in grid for c in r if c)
    cuts = [nz[int(len(nz) * q)] for q in (.25, .55, .85)] if nz else [1, 2, 3]
    # GitHub shows cards as <img>, which repaints the whole SVG on every animated frame:
    # animate 7 rows instead of 168 dots; only the idle word wave and heartbeat loop.
    rows = []
    for wd in range(7):
        b.append(
            f'<text class="i"{at(0.25)} x="{gx - 10}" y="{gy + wd * row_step + row_step / 2 + 4:.1f}" '
            f'text-anchor="end" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{WEEKDAYS[wd][:3]}</text>'
        )
        dots = []
        for col in range(24):
            hr = (col + 6) % 24
            cnt = grid[wd][hr]
            lv = level_of(cnt, cuts)
            r = 2.8 + lv * 1.0
            cx = gx + col * col_step + col_step / 2
            cy = gy + wd * row_step + row_step / 2
            # Idle: the busiest weekday/hour beats like a heart
            beat = f' class="heart"{at(3.20)}' if (wd, hr) == (bwd, bhr) and cnt else ""
            dots.append(
                f'<circle{beat} cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{LEVELS[lv]}">'
                f'<title>{cnt} on {WEEKDAYS[wd]}s at {hour_label(hr)}</title></circle>'
            )
        rows.append(f'<g class="u"{at(0.30 + wd * 0.08)}>{"".join(dots)}</g>')
    b.append(f'<g class="rhythm-dots">{"".join(rows)}</g>')

    # Hour axis: 6 AM · noon · 6 PM · midnight · 6 AM
    ay = gy + 7 * row_step + 17
    for col_idx, lbl, anchor in ((0, "6 AM", "start"), (6, "noon", "middle"),
                                 (12, "6 PM", "middle"), (18, "midnight", "middle"),
                                 (24, "6 AM", "end")):
        b.append(
            f'<text class="i"{at(0.25)} x="{gx + col_idx * col_step:.1f}" y="{ay:.1f}" '
            f'text-anchor="{anchor}" font-family="{MONO}" font-size="11.5" fill="{MUTED}">{lbl}</text>'
        )

    # Legend
    ly = 332
    leg = [f'<text x="{gx}" y="{ly}" font-family="{SANS}" font-size="12" fill="{MUTED}">fewer</text>']
    dot_x = gx + 38
    for lv_i, col in enumerate(LEVELS):
        leg.append(f'<circle cx="{dot_x + lv_i * 14:.1f}" cy="{ly - 3.5}" r="{2.5 + lv_i * 0.8:.1f}" fill="{col}"/>')
    leg.append(
        f'<text x="{dot_x + 5 * 14 - 2:.1f}" y="{ly}" font-family="{SANS}" font-size="12" fill="{MUTED}">'
        f'more · contributions per weekday and hour, {escape(tzs)}</text>'
    )
    b.append(f'<g class="i"{at(0.30)}>{"".join(leg)}</g>')

    # Right: WHAT I COMMIT
    rx = 524
    rw = W - 46 - rx
    b.append(
        f'<text class="u"{at(0.20)} x="{rx}" y="102" font-family="{MONO}" font-size="11.5" '
        f'letter-spacing="1.6" fill="{MUTED}">WHAT I COMMIT</text>'
    )

    words_sorted = _clean_words(data.get("words") or [])
    word_cols = (INK, BLUE, ACCENT, GREEN, MUSTARD_INK)
    placed = []
    if words_sorted:
        mx = words_sorted[0][1] or 1
        cur_x, cur_y = float(rx), 180
        for w, cnt in words_sorted[:14]:
            fs = round(20 + 28 * (cnt / mx))
            wpx = _word_w(w, fs)
            if cur_x + wpx > rx + rw:
                if cur_x == rx:
                    continue  # a single word wider than the column: skip it
                cur_x = float(rx)
                cur_y += 48
                if cur_y > 228:  # two rows only
                    break
            placed.append((w, fs, cur_x, cur_y, word_cols[len(placed) % len(word_cols)], wpx))
            cur_x += wpx + 16
        step_w = min(0.10, 0.70 / max(1, len(placed) - 1))
        for idx, (w, fs, wx, wy, wcol, wpx) in enumerate(placed):
            txt = (
                f'<text class="stand"{at(0.55 + idx * step_w)} x="{wx:.1f}" y="{wy}" '
                f'font-family="{SERIF}" font-size="{fs}" fill="{wcol}">{escape(w)}</text>'
            )
            b.append(f'<g class="word-idle"{at(1.80 + idx * 0.42)}>{txt}</g>')
    else:
        b.append(
            f'<text class="stand"{at(0.55)} x="{rx}" y="182" font-family="{SERIF}" '
            f'font-size="30" fill="{MUTED}">No commits yet this month</text>'
        )

    cap = "Most used words in this month's commit messages, bigger = more often"
    for j, ln in enumerate(wrap(cap, 40)):
        b.append(
            f'<text class="i"{at(1.15)} x="{rx}" y="{282 + j * 18}" font-family="{SANS}" '
            f'font-size="13.5" fill="{MUTED}">{escape(ln)}</text>'
        )

    label = f"How the week sounds. {insight_txt}."
    return svg(W, h, "".join(b), ["serif", "sans", "mono"], label)


# ---- shared data helpers -----------------------------------------------------
def level_of(count, cuts):
    if count == 0:
        return 0
    for i, c in enumerate(cuts):
        if count <= c:
            return i + 1
    return len(cuts) + 1


def year_total(data):
    """Contributions in the calendar year of the latest day (what the year labels promise)."""
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else ""
    return sum(d["count"] or 0 for d in days if d["date"][:4] == year)


def year_days(data):
    """This calendar year, 1 January to 31 December: the days so far with their
    counts, then the days still to come with a count of None."""
    known = {d["date"]: d["count"] for d in data["days"]}
    today = datetime.date.fromisoformat(data["days"][-1]["date"])
    day = datetime.date(today.year, 1, 1)
    out = []
    while day.year == today.year:
        out.append({"date": day.isoformat(), "count": known.get(day.isoformat(), 0) if day <= today else None})
        day += datetime.timedelta(days=1)
    return out, today


MONTH_KINDS = [("commits", "commit", "commits"), ("pull_requests", "pull request", "pull requests"),
               ("reviews", "review", "reviews"), ("issues", "issue", "issues"),
               ("repos", "new repo", "new repos"), ("other", "other", "other")]


def type_counts(data, ym, total):
    """This month's contributions counted by type. Anything GitHub counted but
    didn't break down (private repos, time unknown) goes in "other"."""
    ev = (data.get("month_events") or [])[:total]
    counts = {}
    for _, k in ev:
        counts[k] = counts.get(k, 0) + 1
    if total > len(ev):
        counts["other"] = counts.get("other", 0) + total - len(ev)
    return counts


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PARTS = {"late nights": [22, 23, 0, 1, 2, 3, 4], "mornings": [5, 6, 7, 8, 9, 10, 11],
         "afternoons": [12, 13, 14, 15, 16, 17], "evenings": [18, 19, 20, 21]}


def hour_label(h):
    return f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def week_grid(data):
    """7 x 24 counts (Monday first, local hours) and the span they cover.
    The year's grid comes from the fetch script; until it has run once, the
    card falls back to this month's timed contributions."""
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



# ---- footer links -------------------------------------------------------------
# GitHub strips CSS from READMEs, so the links are drawn as small images in the
# accent colour (transparent background: works on light and dark GitHub alike).
def link_svg(text, last):
    fs, cw = 14, 14 * 0.6           # Geist Mono: every glyph is 0.6em wide
    w = len(text) * cw + 14 + (0 if last else 30)
    b = [f'<text x="2" y="19" font-family="{MONO}" font-size="{fs}" fill="{ACCENT}">{escape(text)}</text>',
         f'<path transform="translate({len(text)*cw + 5:.1f} 8)" d="M1 8L8 1M3 1h5v5" fill="none" '
         f'stroke="{ACCENT}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>']
    if not last:
        b.append(f'<text x="{w - 14:.1f}" y="19" text-anchor="middle" font-family="{MONO}" font-size="{fs}" '
                 f'fill="{GREY_BAR}">/</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}" height="28" viewBox="0 0 {w:.1f} 28" '
            f'role="img" aria-label="{escape(text)}"><title>{escape(text)}</title>'
            f'<style>{font_css(["mono"])}</style>{"".join(b)}</svg>')


# ---- README block -------------------------------------------------------------
def card_url(name):
    """./cards/name?v=<short hash of the file>: the link changes whenever the card
    does, so GitHub and browsers fetch the new one instead of a cached copy."""
    import hashlib
    with open(os.path.join(OUT, name), "rb") as f:
        return f"./cards/{name}?v={hashlib.sha1(f.read()).hexdigest()[:8]}"


def readme_block(data):
    def img(src, alt):
        dark = src.replace(".svg", "-dark.svg")
        return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{card_url(dark)}" />'
                f'<img src="{card_url(src)}" width="100%" alt="{escape(alt)}" /></picture>')
    days = data.get("days") or []
    year = days[-1]["date"][:4] if days else str(datetime.date.today().year)
    stats = data.get("stats") or {}
    total = stats.get("total", 0)
    streak = stats.get("current_streak", 0)
    footer_html = " &nbsp;·&nbsp; ".join(
        f'<a href="{u}"><code>{escape(t)} ↗</code></a>'
        for t, u in FOOTER_LINKS
    )
    lines = [
        "<!-- cards:start (generated by scripts/render_cards.py; edit the script, not this block) -->",
        '<div align="center">',
        f'<a href="{LINK_URL}">{img("cover.svg", f"{FIRST} {LAST}, {TAGLINE}. {EYEBROW}. IEEE ISWTA 2026 (LogTransAD), UAV detection, {total:,} contributions, {streak}-day streak.")}</a><br>',
        img("orbit.svg", f"{total:,} contributions in {year}, one square per day") + "<br>",
        img("climb.svg", f"Contributions month by month in {year} and this month day by day") + "<br>",
        img("rhythm.svg", "When I commit, by weekday and hour, and the words I use most"),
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
        write(f"cover{sfx}.svg", cover(data))
        write(f"orbit{sfx}.svg", orbit_card(data))
        write(f"climb{sfx}.svg", climb_card(data))
        write(f"rhythm{sfx}.svg", rhythm_card(data))
    readme_block(data)


use_theme("light")

if __name__ == "__main__":
    main()
