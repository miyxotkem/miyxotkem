import json
import math
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

import render_cards  # noqa: E402


def load_data():
    with open(os.path.join(REPO, "tests", "fixtures", "contributions.json"), encoding="utf-8") as f:
        return json.load(f)


def assert_safe_svg(testcase, svg):
    root = ET.fromstring(svg)
    testcase.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
    for el in root.iter():
        testcase.assertFalse(el.tag.lower().endswith("script"), f"unexpected script element: {el.tag}")
    testcase.assertNotIn("<script", svg.lower())
    without_xmlns = re.sub(r'xmlns(?::[\w-]+)?="https?://[^"]*"', "", svg, flags=re.I)
    testcase.assertNotIn("http", without_xmlns.lower())


def _reduced_motion_block(css):
    m = re.search(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{", css)
    if not m:
        return ""
    depth, i = 1, m.end()
    while i < len(css) and depth:
        if css[i] == "{":
            depth += 1
        elif css[i] == "}":
            depth -= 1
        i += 1
    return css[m.end():i - 1]


class TestTask1PaletteAndMotion(unittest.TestCase):
    TOKENS = ("PAPER", "INK", "MUTED", "EMPTY", "MUSTARD", "GREEN", "BLUE", "HILITE", "LEVELS")

    def tearDown(self):
        render_cards.use_theme("light")

    def test_palette_tokens_in_both_themes(self):
        for name in ("light", "dark"):
            theme = render_cards.THEMES[name]
            for tok in self.TOKENS:
                self.assertIn(tok, theme, f"{tok} missing in theme {name}")
            self.assertEqual(len(theme["LEVELS"]), 5)
            render_cards.use_theme(name)
            for tok in self.TOKENS:
                self.assertEqual(getattr(render_cards, tok), theme[tok])

        light = render_cards.THEMES["light"]
        self.assertEqual(light["PAPER"], "#f6f2ea")
        self.assertEqual(light["INK"], "#1a1916")
        self.assertEqual(light["MUTED"], "#6d675d")
        self.assertEqual(light["EMPTY"], "#e7e2d6")
        self.assertEqual(light["MUSTARD"], "#d9a63a")
        self.assertEqual(light["GREEN"], "#5c8a4a")
        self.assertEqual(light["BLUE"], "#2c5d8a")
        self.assertEqual(light["HILITE"], "#e3c04b")

    def test_reduced_motion_covers_new_classes(self):
        rm = _reduced_motion_block(render_cards.CSS)
        self.assertTrue(rm, "prefers-reduced-motion block missing from CSS")
        for cls in (".stand", ".pop", ".float", ".drift", ".band", ".pulse", ".comet", ".underline"):
            self.assertIn(cls, render_cards.CSS)
            self.assertIn(cls, rm)
        for removed in ("sweep", "breathe", "wave", "bob", "band-breathe", "cursor", "clock-sweep"):
            self.assertNotRegex(render_cards.CSS, rf"\.{re.escape(removed)}\b")
            self.assertNotRegex(render_cards.CSS, rf"@keyframes\s+{re.escape(removed)}\b")
        self.assertNotRegex(render_cards.CSS, r"@keyframes\s+bandbr\b")


class TestTask2CoverCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_busiest_part(self):
        late = {"hours": [0] * 24}
        late["hours"][23] = 10
        self.assertEqual(render_cards.busiest_part(late), "late nights")

        morn = {"hours": [0] * 24}
        morn["hours"][9] = 10
        self.assertEqual(render_cards.busiest_part(morn), "mornings")

    def test_cover_copy(self):
        data = load_data()
        self.assertEqual(render_cards.TAGLINE, "builds machines that see")
        out = render_cards.cover(data)
        assert_safe_svg(self, out)
        for needle in (
            ">Thinh Phat<",
            ">Ho<",
            ">builds machines that see<",
            "PORTFOLIO",
            "drone 0.98",
            ">RESEARCH<",
            ">PAPER<",
            ">BUILD<",
            f"{data['stats']['current_streak']}",
            f"{data['stats']['total']:,}",
            f"mostly {render_cards.busiest_part(data)}",
        ):
            self.assertIn(needle, out)
        for banned in ("THINH", "☾", "01 / 04", "01 ·", "02 ·", "03 ·"):
            self.assertNotIn(banned, out)

    def test_cover_dark_and_edge_cases(self):
        data = load_data()
        render_cards.use_theme("dark")
        dark_svg = render_cards.cover(data)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["PAPER"], dark_svg)

        render_cards.use_theme("light")
        big = {
            **data,
            "stats": {**data["stats"], "total": 12345, "current_streak": 365},
            "languages": [["Python", 50]],
            "days": [],
        }
        big_svg = render_cards.cover(big)
        assert_safe_svg(self, big_svg)
        self.assertIn("12,345", big_svg)
        self.assertIn("365", big_svg)
        self.assertIn("Python", big_svg)

    def test_cover_italics_only_for_numbers_and_reduced_motion(self):
        data = load_data()
        out = render_cards.cover(data)
        root = ET.fromstring(out)
        for el in root.iter():
            if el.attrib.get("font-style") == "italic":
                txt = (el.text or "").strip()
                self.assertRegex(txt, r"^[\d,]+$", f"non-number italic text: {txt!r}")
        rm = _reduced_motion_block(render_cards.CSS)
        self.assertIn(".ld", rm)

    def test_cover_pieces_pop_then_float_and_no_transform_collision(self):
        out = render_cards.cover(load_data())
        root = ET.fromstring(out)
        animated = {"u", "i", "b", "grow", "d", "drop", "t", "stand", "pop", "float", "drift", "band", "ld", "barin", "spin", "monoin", "beat"}
        intro_classes = {"u", "i", "b", "grow", "d", "drop", "t", "draw", "stand", "pop", "band", "ld", "barin", "monoin", "odo"}
        idle_classes = {"float", "drift", "beat"}
        pops = []
        piece_durs, sq_durs = [], []
        for el in root.iter():
            classes = set((el.attrib.get("class") or "").split())
            self.assertFalse(
                (classes & intro_classes) and (classes & idle_classes),
                f"element carries both intro and idle class: {classes}",
            )
            if "transform" in el.attrib:
                self.assertFalse(classes & animated, f"transform + animated class on same element: {classes}")
            if "pop" in classes:
                children = list(el)
                self.assertTrue(children and "float" in (children[0].attrib.get("class") or "").split())
                child_classes = set((children[0].attrib.get("class") or "").split())
                child_style = children[0].attrib.get("style", "")
                dm = re.search(r"animation-duration:([0-9.]+)s", child_style)
                dl = re.search(r"animation-delay:([0-9.]+)s", child_style)
                self.assertIsNotNone(dm, f"missing animation-duration on {child_classes}")
                self.assertIsNotNone(dl, f"missing animation-delay on {child_classes}")
                dur_val = float(dm.group(1))
                del_val = float(dl.group(1))
                self.assertGreaterEqual(del_val, 4.0)
                if "drift" in child_classes:
                    sq_durs.append(dur_val)
                else:
                    piece_durs.append(dur_val)
                m = re.search(r"animation-delay:([0-9.]+)s", el.attrib.get("style", ""))
                self.assertIsNotNone(m)
                pops.append(float(m.group(1)))
        self.assertGreaterEqual(len(pops), 12)
        self.assertAlmostEqual(pops[0], 2.80, places=2)
        for a, b in zip(pops, pops[1:]):
            self.assertAlmostEqual(b - a, 0.06, places=2)
        self.assertGreaterEqual(len(piece_durs), 6)
        self.assertGreaterEqual(len(sq_durs), 5)
        self.assertTrue(all(5.0 <= d <= 8.0 for d in piece_durs), f"piece durations out of 5..8s: {piece_durs}")
        self.assertGreater(len(set(piece_durs)), 1)
        self.assertTrue(all(9.0 <= d <= 12.0 for d in sq_durs), f"square durations out of 9..12s: {sq_durs}")

    def test_cover_overlap_and_lang_pill_position(self):
        data = load_data()
        out = render_cards.cover(data)
        root = ET.fromstring(out)

        langs = [name for name, _ in data["languages"][:4]]
        lang_text = " · ".join(langs)
        streak = data["stats"]["current_streak"]
        streak_w = max(116, len(f"{streak}-day streak") * 6.4 + 42)
        expected_streak_x = 682 - streak_w / 2

        piece_boxes = []
        square_boxes = []
        lang_box = None
        streak_box = None
        research_box = None
        paper_box = None
        portfolio_box = None

        for g in root.iter(f"{SVG_NS}g"):
            tr = g.attrib.get("transform", "")
            m = re.match(r"translate\(\s*(-?[0-9.]+)\s+(-?[0-9.]+)\s*\)", tr)
            if not m:
                continue
            gx, gy = float(m.group(1)), float(m.group(2))
            first_child = list(g)[0] if len(g) else None
            if first_child is None:
                continue
            fc_classes = set((first_child.attrib.get("class") or "").split())
            rect = first_child.find(f".//{SVG_NS}rect")
            if rect is None:
                continue
            rw, rh = float(rect.attrib["width"]), float(rect.attrib["height"])
            box = (gx, gy, gx + rw, gy + rh)
            if "pop" in fc_classes:
                txt = "".join(first_child.itertext())
                if lang_text in txt:
                    lang_box = box
                elif "day streak" in txt:
                    streak_box = box
                elif "RESEARCH" in txt:
                    research_box = box
                elif "PAPER" in txt:
                    paper_box = box
                if rw <= 30 and rh <= 30:
                    square_boxes.append(box)
                else:
                    piece_boxes.append(box)
            elif "u" in fc_classes and "PORTFOLIO" in "".join(first_child.itertext()):
                portfolio_box = box

        self.assertIsNotNone(lang_box)
        self.assertAlmostEqual(lang_box[0], 200.0, places=1)
        self.assertAlmostEqual(lang_box[1], 494.0, places=1)
        self.assertIsNotNone(streak_box)
        self.assertAlmostEqual(streak_box[0], expected_streak_x, places=1)
        self.assertAlmostEqual(streak_box[1], 398.0, places=1)
        self.assertIsNotNone(research_box)
        self.assertAlmostEqual(research_box[1], 208.0, places=1)
        self.assertIsNotNone(paper_box)
        self.assertAlmostEqual(paper_box[0], 248.0, places=1)
        self.assertIsNotNone(portfolio_box)
        self.assertAlmostEqual(portfolio_box[1], 594.0, places=1)
        self.assertGreaterEqual(len(square_boxes), 5)

        def overlaps(a, b):
            return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]

        headlines = [
            (120, 85, 810, 216),   # Thinh Phat
            (370, 250, 555, 398),  # Ho
        ]
        tagline_box = (95, 440, 785, 504)

        headline_hits = sum(1 for pb in piece_boxes if any(overlaps(pb, hb) for hb in headlines))
        self.assertGreaterEqual(headline_hits, 3)
        for hb in headlines:
            self.assertFalse(overlaps(streak_box, hb), f"streak {streak_box} touches headline {hb}")

        for pb in piece_boxes:
            if pb == lang_box:
                self.assertTrue(overlaps(pb, tagline_box), "lang pill should slightly overlap tagline")
                v_overlap = min(pb[3], tagline_box[3]) - max(pb[1], tagline_box[1])
                self.assertGreater(v_overlap, 0)
                self.assertLessEqual(v_overlap, 14)
            else:
                self.assertFalse(overlaps(pb, tagline_box), f"piece {pb} touches tagline")
            self.assertFalse(overlaps(pb, portfolio_box), f"piece {pb} touches PORTFOLIO")
            if pb != lang_box:
                self.assertFalse(overlaps(pb, lang_box), f"piece {pb} touches lang pill")

        for i in range(len(piece_boxes)):
            for j in range(i + 1, len(piece_boxes)):
                self.assertFalse(overlaps(piece_boxes[i], piece_boxes[j]), f"pieces overlap: {piece_boxes[i]} vs {piece_boxes[j]}")

        for sb in square_boxes:
            self.assertFalse(overlaps(sb, tagline_box), f"square {sb} touches tagline")
            self.assertFalse(overlaps(sb, portfolio_box), f"square {sb} touches PORTFOLIO")
            for pb in piece_boxes:
                self.assertFalse(overlaps(sb, pb), f"square {sb} collides with piece {pb}")


SVG_NS = "{http://www.w3.org/2000/svg}"


def _path_points(path):
    nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", path)]
    return list(zip(nums[0::2], nums[1::2]))


class TestTask3OrbitCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_spiral_path_ends(self):
        cx, cy, rx, ry = 440.0, 280.0, 300.0, 180.0
        p = render_cards.spiral_path(math.pi / 2 + 2 * math.pi, rx, ry, cx, cy)
        self.assertTrue(p.startswith("M"))
        self.assertIn("L", p)
        pts = _path_points(p)
        self.assertEqual(len(pts), 25)
        self.assertAlmostEqual(pts[0][0], cx, delta=0.2)
        self.assertAlmostEqual(pts[0][1], cy + 1.45 * ry, delta=0.2)
        self.assertAlmostEqual(pts[-1][0], cx, delta=0.2)
        self.assertAlmostEqual(pts[-1][1], cy + ry, delta=0.2)

        # Jan 1 (12 o'clock, -pi/2): starts at 6 o'clock, travels clockwise through 9 o'clock to 12 o'clock
        p_jan = render_cards.spiral_path(-math.pi / 2, rx, ry, cx, cy)
        pts_jan = _path_points(p_jan)
        self.assertAlmostEqual(pts_jan[0][0], cx, delta=0.2)
        self.assertAlmostEqual(pts_jan[0][1], cy + 1.45 * ry, delta=0.2)
        self.assertAlmostEqual(pts_jan[-1][0], cx, delta=0.2)
        self.assertAlmostEqual(pts_jan[-1][1], cy - ry, delta=0.2)
        mid = pts_jan[len(pts_jan) // 2]
        self.assertLess(mid[0], cx - rx)

    def test_orbit_counts(self):
        data = load_data()
        expected_days, _ = render_cards.year_days(data)
        out = render_cards.orbit_card(data)
        assert_safe_svg(self, out)
        self.assertLess(len(out), 400_000)

        root = ET.fromstring(out)
        motions = root.findall(f".//{SVG_NS}animateMotion")
        self.assertEqual(len(motions), len(expected_days))
        still_group = next(
            (el for el in root.iter(f"{SVG_NS}g") if "orb-still" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(still_group)
        self.assertEqual(len(still_group.findall(f".//{SVG_NS}rect")), len(expected_days))

        # Every square loops over ORBIT_PERIOD, wheels in to land at 2.9s, holds, and fades out
        period = render_cards.ORBIT_PERIOD
        self.assertEqual(period, 14.0)
        anim_group = next(
            (el for el in root.iter(f"{SVG_NS}g") if "orb-anim" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(anim_group)
        anim_rects = anim_group.findall(f"{SVG_NS}rect")
        self.assertEqual(len(anim_rects), len(expected_days))
        for rect in anim_rects:
            m = rect.find(f"{SVG_NS}animateMotion")
            op = rect.find(f"{SVG_NS}animate")
            self.assertIsNotNone(m)
            self.assertIsNotNone(op)
            self.assertEqual(m.attrib.get("begin"), "0s")
            self.assertEqual(float(m.attrib["dur"].rstrip("s")), period)
            self.assertEqual(m.attrib.get("repeatCount"), "indefinite")
            self.assertEqual(m.attrib.get("calcMode"), "spline")
            self.assertEqual(m.attrib.get("keyPoints"), "0;0;1;1")
            self.assertEqual(m.attrib.get("keySplines"), "0 0 1 1;0.35 0.15 0.2 1;0 0 1 1")
            kt = [float(x) for x in m.attrib["keyTimes"].split(";")]
            self.assertEqual(len(kt), 4)
            self.assertEqual(kt[0], 0.0)
            self.assertEqual(kt[-1], 1.0)
            self.assertEqual(kt, sorted(kt))
            self.assertGreaterEqual(kt[1], round(0.2 / period, 4))
            self.assertAlmostEqual(kt[2], 2.9 / period, delta=0.001)

            self.assertEqual(op.attrib.get("attributeName"), "opacity")
            self.assertEqual(op.attrib.get("begin"), "0s")
            self.assertEqual(float(op.attrib["dur"].rstrip("s")), period)
            self.assertEqual(op.attrib.get("repeatCount"), "indefinite")
            okt = [float(x) for x in op.attrib["keyTimes"].split(";")]
            self.assertEqual(len(okt), 6)
            self.assertEqual(okt[0], 0.0)
            self.assertEqual(okt[-1], 1.0)
            self.assertEqual(okt, sorted(okt))
            self.assertEqual(okt[1], kt[1])
            self.assertLess(okt[2], kt[2])
            self.assertLess(okt[3], okt[4])
            self.assertLess(okt[4], 1.0)
            vals = [float(x) for x in op.attrib["values"].split(";")]
            self.assertEqual(len(vals), 6)
            self.assertEqual((vals[0], vals[1], vals[4], vals[5]), (0.0, 0.0, 0.0, 0.0))
            self.assertGreater(vals[2], 0.0)
            self.assertEqual(vals[2], vals[3])

        # Title digits, copy, and italic-only-for-numbers
        total_str = f"{data['stats']['total']:,}"
        odo_texts = [
            el for el in root.iter(f"{SVG_NS}text")
            if el.attrib.get("font-style") == "italic"
        ]
        for el in odo_texts:
            self.assertRegex("".join(el.itertext()).strip(), r"^[\d,]+$")
        rendered_total = "".join(
            "".join(el.itertext()).strip()[-1] for el in odo_texts
        )
        self.assertEqual(rendered_total, total_str)

        self.assertIn("contributions,", out)
        self.assertIn("one day at a time", out)
        self.assertIn("Each square is a day in 2026. Busiest: November, mostly evenings.", out)
        for banned in ("[02]", "02 / 04"):
            self.assertNotIn(banned, out)

        # Reduced motion freezes odometer and swaps animated ring for static ring
        rm = _reduced_motion_block(render_cards.CSS)
        self.assertIn(".odo", rm)
        self.assertIn(".orb-anim", rm)
        self.assertIn(".orb-still", rm)

    def test_orbit_leap_year(self):
        base = load_data()
        hours = [0] * 24
        hours[23] = 50
        fake = {
            **base,
            "hours": hours,
            "stats": {**base["stats"], "total": 42},
            "days": [
                {"date": "2028-02-29", "count": 5},
                {"date": "2028-12-31", "count": 2},
            ],
        }
        out = render_cards.orbit_card(fake)
        assert_safe_svg(self, out)
        root = ET.fromstring(out)
        self.assertEqual(len(root.findall(f".//{SVG_NS}animateMotion")), 366)
        still_group = next(
            el for el in root.iter(f"{SVG_NS}g")
            if "orb-still" in (el.attrib.get("class") or "").split()
        )
        self.assertEqual(len(still_group.findall(f".//{SVG_NS}rect")), 366)
        self.assertIn("Each square is a day in 2028. Busiest: February, mostly late nights.", out)

    def test_orbit_edge_cases_and_dark(self):
        base = load_data()
        zero = {
            **base,
            "hours": [0] * 24,
            "stats": {**base["stats"], "total": 0},
            "days": [{"date": "2026-01-15", "count": 0}],
        }
        zero_svg = render_cards.orbit_card(zero)
        assert_safe_svg(self, zero_svg)
        self.assertEqual(len(ET.fromstring(zero_svg).findall(f".//{SVG_NS}animateMotion")), 365)
        self.assertIn("Each square is a day in 2026.", zero_svg)

        big = {**base, "stats": {**base["stats"], "total": 12345}}
        big_svg = render_cards.orbit_card(big)
        assert_safe_svg(self, big_svg)
        big_root = ET.fromstring(big_svg)
        odo_texts = [
            el for el in big_root.iter(f"{SVG_NS}text")
            if el.attrib.get("font-style") == "italic"
        ]
        self.assertEqual("".join("".join(el.itertext()).strip()[-1] for el in odo_texts), "12,345")

        render_cards.use_theme("dark")
        dark_svg = render_cards.orbit_card(base)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["PAPER"], dark_svg)
        self.assertLess(len(dark_svg), 400_000)


class TestTask4ClimbCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def _assert_italic_only_numbers(self, root):
        for el in root.iter():
            if el.attrib.get("font-style") == "italic":
                txt = "".join(el.itertext()).strip()
                self.assertRegex(txt, r"^[\d,]+$", f"non-number italic text: {txt!r}")

    def test_climb_bars(self):
        data = load_data()
        out = render_cards.climb_card(data)
        assert_safe_svg(self, out)
        self.assertLess(len(out), 400_000)
        self.assertIn("The climb, month by month", out)
        for banned in ("[03]", "03 / 04"):
            self.assertNotIn(banned, out)

        root = ET.fromstring(out)
        self._assert_italic_only_numbers(root)

        months_g = next(
            (el for el in root.iter(f"{SVG_NS}g") if "climb-months" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(months_g)
        month_rects = months_g.findall(f"{SVG_NS}rect")
        self.assertEqual(len(month_rects), 11)
        light = render_cards.THEMES["light"]
        self.assertEqual(month_rects[0].attrib.get("fill"), light["MUSTARD"])
        self.assertEqual(month_rects[1].attrib.get("fill"), light["EMPTY"])  # Feb has 0 commits
        self.assertEqual(month_rects[-1].attrib.get("fill"), light["BLUE"])

        # Running total line, comet, end dot, and italic total label (5+7+17+21+10+45+2+11+148+407 = 673)
        polylines = root.findall(f".//{SVG_NS}polyline")
        self.assertEqual(len(polylines), 1)
        self.assertIn("draw", (polylines[0].attrib.get("class") or "").split())
        self.assertEqual(len(_path_points(polylines[0].attrib["points"])), 11)
        self.assertEqual(len(root.findall(f".//{SVG_NS}circle")), 3)
        self.assertIn(">673<", out)
        self.assertIn("total", out)

        # Day columns: November has 30 days
        days_g = next(
            (el for el in root.iter(f"{SVG_NS}g") if "climb-days" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(days_g)
        self.assertEqual(len(list(days_g)), 30)

        # Every 5 days ticks, month.counts, and last-month comparison
        for tick in (">1<", ">6<", ">11<", ">16<", ">21<", ">26<"):
            self.assertIn(tick, out)
        for needle in ("407", "45", "27", "32", "8", "Oct 148", "204 in all of October"):
            self.assertIn(needle, out)

    def test_climb_january(self):
        base = load_data()
        jan_data = {
            **base,
            "days": [d for d in base["days"] if d["date"].startswith("2026-01")][:15],
            "month_commits": {"2026-01": 5},
        }
        out = render_cards.climb_card(jan_data)
        assert_safe_svg(self, out)
        root = ET.fromstring(out)
        self._assert_italic_only_numbers(root)

        months_g = next(
            el for el in root.iter(f"{SVG_NS}g") if "climb-months" in (el.attrib.get("class") or "").split()
        )
        month_rects = months_g.findall(f"{SVG_NS}rect")
        self.assertEqual(len(month_rects), 1)
        self.assertEqual(month_rects[0].attrib.get("fill"), render_cards.THEMES["light"]["BLUE"])

        # Line degrades to end dot only; total label sits inside the card to the right of the dot
        self.assertEqual(len(root.findall(f".//{SVG_NS}polyline")), 0)
        dots = root.findall(f".//{SVG_NS}circle")
        self.assertEqual(len(dots), 2)
        self.assertEqual(dots[0].attrib["cx"], dots[1].attrib["cx"])
        self.assertEqual(dots[0].attrib["cy"], dots[1].attrib["cy"])
        dot_cx = float(dots[0].attrib["cx"])
        total_txt = next(
            el for el in root.iter(f"{SVG_NS}text")
            if re.match(r"^[\d,]+\s+total$", "".join(el.itertext()).strip())
        )
        self.assertEqual(total_txt.attrib.get("text-anchor"), "start")
        self.assertGreater(float(total_txt.attrib["x"]), dot_cx)
        self.assertLess(float(total_txt.attrib["x"]), 880)

        days_g = next(
            el for el in root.iter(f"{SVG_NS}g") if "climb-days" in (el.attrib.get("class") or "").split()
        )
        self.assertEqual(len(list(days_g)), 31)

    def test_climb_edge_cases_and_dark(self):
        base = load_data()
        zero = {
            **base,
            "days": [{"date": f"2026-03-{d:02d}", "count": 0} for d in range(1, 16)],
            "month_commits": {},
            "month_events": [],
            "month": {
                "month": "2026-03",
                "counts": {"commits": 0, "pull_requests": 0, "reviews": 0, "issues": 0, "repos": 0},
                "prev": {"month": "2026-02", "counts": {"commits": 0, "pull_requests": 0, "reviews": 0, "issues": 0, "repos": 0}},
            },
        }
        zero_svg = render_cards.climb_card(zero)
        assert_safe_svg(self, zero_svg)
        zero_root = ET.fromstring(zero_svg)
        months_g = next(
            el for el in zero_root.iter(f"{SVG_NS}g") if "climb-months" in (el.attrib.get("class") or "").split()
        )
        self.assertEqual(len(months_g.findall(f"{SVG_NS}rect")), 3)
        for rect in months_g.findall(f"{SVG_NS}rect"):
            self.assertEqual(rect.attrib.get("fill"), render_cards.THEMES["light"]["EMPTY"])
        self.assertIn("No contributions in March", zero_svg)

        big = {
            **base,
            "month_commits": {**base["month_commits"], "2026-11": 12345},
            "month": {
                **base["month"],
                "counts": {**base["month"]["counts"], "commits": 12345},
            },
        }
        big_svg = render_cards.climb_card(big)
        assert_safe_svg(self, big_svg)
        self.assertIn("12,345", big_svg)

        no_mc = {k: v for k, v in base.items() if k != "month_commits"}
        no_mc_svg = render_cards.climb_card(no_mc)
        assert_safe_svg(self, no_mc_svg)
        no_mc_root = ET.fromstring(no_mc_svg)
        no_mc_months = next(
            el for el in no_mc_root.iter(f"{SVG_NS}g") if "climb-months" in (el.attrib.get("class") or "").split()
        )
        self.assertEqual(len(no_mc_months.findall(f"{SVG_NS}rect")), 11)

        render_cards.use_theme("dark")
        dark_svg = render_cards.climb_card(base)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["PAPER"], dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["BLUE"], dark_svg)


class TestTask5RhythmCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_rhythm_parts(self):
        data = load_data()
        out = render_cards.rhythm_card(data)
        assert_safe_svg(self, out)
        self.assertLess(len(out), 400_000)

        for needle in (
            "How the week sounds",
            "WHEN I COMMIT",
            "WHAT I COMMIT",
            "Mostly ",
            "evenings",
            "busiest ",
            "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun",
            "6 AM", "noon", "6 PM", "midnight",
            "fewer", "more", "contributions per weekday and hour, UTC+7",
            "EVENINGS",
            ">log<", ">pr<", ">docs<",
        ):
            self.assertIn(needle, out)

        for banned in ("☾", "[04]", "04 / 04"):
            self.assertNotIn(banned, out)

        root = ET.fromstring(out)
        dots_g = next(
            (el for el in root.iter(f"{SVG_NS}g") if "rhythm-dots" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(dots_g)
        self.assertEqual(len(dots_g.findall(f".//{SVG_NS}circle")), 168)

        # Every word is roman (no italics anywhere in rhythm_card) and no transform/animation collision
        animated = {"u", "i", "b", "grow", "d", "drop", "t", "draw", "stand", "pop", "float", "band", "clock-sweep", "underline"}
        for el in root.iter():
            self.assertNotEqual(el.attrib.get("font-style"), "italic")
            classes = set((el.attrib.get("class") or "").split())
            if "transform" in el.attrib:
                self.assertFalse(classes & animated, f"transform + animated class collision: {classes}")

    def test_band_last(self):
        base = load_data()
        out = render_cards.rhythm_card(base)
        root = ET.fromstring(out)

        idle = {"clock-sweep", "underline", "ping"}
        delays = []
        for el in root.iter():
            classes = set((el.attrib.get("class") or "").split())
            if classes & idle:
                continue
            m = re.search(r"animation-delay:([0-9.]+)s", el.attrib.get("style", ""))
            if m:
                delays.append((float(m.group(1)), el))

        self.assertTrue(delays)
        max_delay = max(d for d, _ in delays)
        top_els = [el for d, el in delays if d == max_delay]
        self.assertEqual(len(top_els), 1, f"expected unique max-delay element for band label, got {len(top_els)}")
        self.assertEqual((top_els[0].text or "").strip(), "EVENINGS")
        self.assertGreaterEqual(max_delay, 2.8)

        band_el = next(
            (el for el in root.iter() if "band" in (el.attrib.get("class") or "").split()),
            None,
        )
        self.assertIsNotNone(band_el)
        band_delay = float(re.search(r"animation-delay:([0-9.]+)s", band_el.attrib["style"]).group(1))
        self.assertGreaterEqual(band_delay, 2.45)
        self.assertLess(band_delay, max_delay)

        # Late nights & mornings bands follow busiest_part without wrapping all 24 cols
        late_hours = [0] * 24
        late_hours[23] = 50
        late_svg = render_cards.rhythm_card({**base, "hours": late_hours})
        self.assertIn("LATE NIGHTS", late_svg)

        morn_hours = [0] * 24
        morn_hours[9] = 50
        morn_svg = render_cards.rhythm_card({**base, "hours": morn_hours})
        self.assertIn("MORNINGS", morn_svg)
        morn_root = ET.fromstring(morn_svg)
        morn_band = next(el for el in morn_root.iter() if "band" in (el.attrib.get("class") or "").split())
        self.assertLess(float(morn_band.attrib["width"]), 150.0)

    def test_rhythm_no_week_hours(self):
        base = load_data()
        no_wh = {k: v for k, v in base.items() if k != "week_hours"}
        out = render_cards.rhythm_card(no_wh)
        assert_safe_svg(self, out)
        root = ET.fromstring(out)
        dots_g = next(
            el for el in root.iter(f"{SVG_NS}g") if "rhythm-dots" in (el.attrib.get("class") or "").split()
        )
        self.assertEqual(len(dots_g.findall(f".//{SVG_NS}circle")), 168)

    def test_rhythm_edge_cases_and_dark(self):
        base = load_data()
        zero = {
            **base,
            "tz_offset": -5,
            "hours": [0] * 24,
            "week_hours": [[0] * 24 for _ in range(7)],
            "words": [],
            "month_events": [],
        }
        zero_svg = render_cards.rhythm_card(zero)
        assert_safe_svg(self, zero_svg)
        self.assertIn("UTC-5", zero_svg)
        self.assertIn("No timed contributions yet", zero_svg)
        self.assertIn("No commits yet this month", zero_svg)
        zero_root = ET.fromstring(zero_svg)
        for el in zero_root.iter():
            self.assertNotEqual(el.attrib.get("font-style"), "italic")

        render_cards.use_theme("dark")
        dark_svg = render_cards.rhythm_card(base)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["PAPER"], dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["BLUE"], dark_svg)


class TestTask6WireUp(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_main_writes_four_cards(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "cards")
            os.makedirs(out_dir)
            with open(os.path.join(out_dir, "stale.svg"), "w", encoding="utf-8") as f:
                f.write("<svg/>")
            readme_path = os.path.join(tmp, "README.md")
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write("<!-- cards:start --><!-- cards:end -->\n")

            with mock.patch.object(render_cards, "OUT", out_dir), \
                 mock.patch.object(render_cards, "README", readme_path):
                render_cards.main()

            expected = {
                "cover.svg", "cover-dark.svg",
                "orbit.svg", "orbit-dark.svg",
                "climb.svg", "climb-dark.svg",
                "rhythm.svg", "rhythm-dark.svg",
                *(f"link-{t}.svg" for t, _ in render_cards.FOOTER_LINKS),
            }
            self.assertEqual(set(os.listdir(out_dir)), expected)

            for name in ("cover", "orbit", "climb", "rhythm"):
                for sfx in ("", "-dark"):
                    path = os.path.join(out_dir, f"{name}{sfx}.svg")
                    with open(path, encoding="utf-8") as f:
                        content = f.read()
                    assert_safe_svg(self, content)
                    self.assertLess(len(content), 400_000)

            with open(readme_path, encoding="utf-8") as f:
                readme = f.read()
            order = [readme.index(f"./cards/{name}.svg") for name in ("cover", "orbit", "climb", "rhythm")]
            self.assertEqual(order, sorted(order))
            for name in ("cover", "orbit", "climb", "rhythm"):
                self.assertIn(f"./cards/{name}-dark.svg", readme)

            cover_link_re = (
                rf'<a href="{re.escape(render_cards.LINK_URL)}">'
                r'<picture><source[^>]*srcset="\./cards/cover-dark\.svg\?v=[0-9a-f]+"[^>]*/>'
                r'<img src="\./cards/cover\.svg\?v=[0-9a-f]+" width="100%"[^>]*/></picture></a>'
            )
            self.assertRegex(readme, cover_link_re)
            for t, u in render_cards.FOOTER_LINKS:
                self.assertIn(f'<a href="{u}"><img src="./cards/link-{t}.svg?v=', readme)
            self.assertLess(readme.index("./cards/rhythm.svg"), readme.index("./cards/link-portfolio.svg"))


class TestTask7IdleAnimations(unittest.TestCase):
    INTRO_CLASSES = {"u", "i", "b", "grow", "d", "drop", "t", "draw", "stand", "pop", "band", "ld", "barin", "monoin", "odo"}
    REMOVED_IDLE = {"sweep", "breathe", "wave", "bob", "band-breathe"}
    CARD_IDLE = {
        "cover": ("float", "drift"),
        "climb": ("pulse", "beat"),
        "rhythm": ("underline", "ping"),
    }

    def tearDown(self):
        render_cards.use_theme("light")

    def test_idle_classes_infinite_reduced_motion_and_no_intro_collision(self):
        data = load_data()
        builders = {
            "cover": render_cards.cover,
            "climb": render_cards.climb_card,
            "rhythm": render_cards.rhythm_card,
        }
        all_idle = {c for cls_list in self.CARD_IDLE.values() for c in cls_list} | {"beat", "comet"}
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            for name, fn in builders.items():
                out = fn(data)
                assert_safe_svg(self, out)
                style_m = re.search(r"<style>(.*?)</style>", out, flags=re.S)
                self.assertIsNotNone(style_m)
                css = style_m.group(1)
                rm = _reduced_motion_block(css)
                self.assertTrue(rm)

                for dead in self.REMOVED_IDLE:
                    self.assertNotRegex(css, rf"\.{re.escape(dead)}\b", f"{name} ({theme}): stale .{dead} in CSS")

                root = ET.fromstring(out)
                seen_classes = set()
                for el in root.iter():
                    classes = set((el.attrib.get("class") or "").split())
                    self.assertFalse(
                        classes & self.REMOVED_IDLE,
                        f"{name} ({theme}): removed class found on element: {classes & self.REMOVED_IDLE}",
                    )
                    self.assertFalse(
                        (classes & self.INTRO_CLASSES) and (classes & all_idle),
                        f"{name} ({theme}): element has both intro and idle class: {classes}",
                    )
                    seen_classes.update(classes)
                    if classes & set(self.CARD_IDLE[name]):
                        m = re.search(r"animation-delay:([0-9.]+)s", el.attrib.get("style", ""))
                        self.assertIsNotNone(m, f"{name} ({theme}): missing animation-delay on {classes}")
                        self.assertGreaterEqual(float(m.group(1)), 3.20)

                for cls in self.CARD_IDLE[name]:
                    self.assertIn(cls, seen_classes, f"{name} ({theme}): missing idle class .{cls}")
                    self.assertRegex(css, rf"\.{re.escape(cls)}\{{[^}}]*infinite[^}}]*\}}")
                    self.assertIn(f".{cls}", rm)

                if name == "climb":
                    self.assertIn("comet", seen_classes, f"climb ({theme}): missing .comet")
                    self.assertIn(".comet", rm)

    def test_climb_idle_elements(self):
        data = load_data()
        out = render_cards.climb_card(data)
        root = ET.fromstring(out)
        css = re.search(r"<style>(.*?)</style>", out, flags=re.S).group(1)
        rm = _reduced_motion_block(css)

        circles = root.findall(f".//{SVG_NS}circle")
        self.assertEqual(len(circles), 3)
        pulse = next((c for c in circles if "pulse" in (c.attrib.get("class") or "").split()), None)
        dot = next((c for c in circles if "d" in (c.attrib.get("class") or "").split()), None)
        comet = next((c for c in circles if "comet" in (c.attrib.get("class") or "").split()), None)
        self.assertIsNotNone(pulse)
        self.assertIsNotNone(dot)
        self.assertIsNotNone(comet)
        self.assertEqual(pulse.attrib["cx"], dot.attrib["cx"])
        self.assertEqual(pulse.attrib["cy"], dot.attrib["cy"])
        self.assertEqual(pulse.attrib["stroke"], render_cards.THEMES["light"]["INK"])

        # Comet: INK circle r=3 traveling along running-total path, 2.2s ease-out in 4.8s loop
        self.assertEqual(comet.attrib["r"], "3")
        self.assertEqual(comet.attrib["fill"], render_cards.THEMES["light"]["INK"])
        motion = comet.find(f"{SVG_NS}animateMotion")
        op_anim = comet.find(f"{SVG_NS}animate")
        self.assertIsNotNone(motion)
        self.assertIsNotNone(op_anim)
        self.assertEqual(motion.attrib.get("begin"), "3.2s")
        self.assertEqual(motion.attrib.get("dur"), "4.8s")
        self.assertEqual(motion.attrib.get("repeatCount"), "indefinite")
        self.assertEqual(motion.attrib.get("calcMode"), "spline")
        self.assertEqual(motion.attrib.get("keyPoints"), "0;1;1")
        mkt = [float(x) for x in motion.attrib["keyTimes"].split(";")]
        self.assertEqual(len(mkt), 3)
        self.assertAlmostEqual(mkt[1], 2.2 / 4.8, delta=0.01)
        polyline = root.find(f".//{SVG_NS}polyline")
        self.assertEqual(_path_points(motion.attrib["path"]), _path_points(polyline.attrib["points"]))
        self.assertEqual(op_anim.attrib.get("attributeName"), "opacity")
        self.assertEqual(op_anim.attrib.get("begin"), "3.2s")
        self.assertEqual(op_anim.attrib.get("dur"), "4.8s")
        self.assertEqual(op_anim.attrib.get("repeatCount"), "indefinite")
        op_vals = [float(x) for x in op_anim.attrib["values"].split(";")]
        self.assertEqual(op_vals[0], 0.0)
        self.assertIn(1.0, op_vals)
        self.assertEqual(op_vals[-1], 0.0)
        self.assertIn(".comet", rm)

        # The ring fires only when the comet lands: same 4.8s cycle, silent until 2.2/4.8 of it
        self.assertRegex(css, r"\.pulse\{[^}]*4\.8s[^}]*infinite[^}]*\}")
        kf = re.search(r"@keyframes pulse\{(.*?)\}\}", css).group(1)
        self.assertRegex(kf, r"^0%,45\.8%\{[^}]*opacity:0")

        # Removed classes are absent
        # Today's column carries a blinking light
        beats = [el for el in root.iter(f"{SVG_NS}path") if "beat" in (el.attrib.get("class") or "").split()]
        self.assertEqual(len(beats), 1)
        self.assertEqual(beats[0].attrib["fill"], render_cards.THEMES["light"]["MUSTARD"])

        for dead in ("sweep", "breathe", "cursor"):
            self.assertEqual([el for el in root.iter() if dead in (el.attrib.get("class") or "").split()], [])

    def test_rhythm_idle_elements(self):
        data = load_data()
        out = render_cards.rhythm_card(data)
        root = ET.fromstring(out)
        css = re.search(r"<style>(.*?)</style>", out, flags=re.S).group(1)
        rm = _reduced_motion_block(css)

        # No clock sweep any more, and the words sit on two rows
        self.assertEqual([el for el in root.iter() if "clock-sweep" in (el.attrib.get("class") or "").split()], [])
        word_rows = {el.attrib["y"] for el in root.iter(f"{SVG_NS}text")
                     if "stand" in (el.attrib.get("class") or "").split() and float(el.attrib["x"]) >= 524}
        self.assertLessEqual(len(word_rows), 2)

        # A ring breathes out of the busiest weekday/hour dot
        pings = [el for el in root.iter(f"{SVG_NS}circle") if "ping" in (el.attrib.get("class") or "").split()]
        self.assertEqual(len(pings), 1)
        dots = [el for el in root.iter(f"{SVG_NS}circle") if "d" in (el.attrib.get("class") or "").split()]
        biggest = max(dots, key=lambda el: float(el.attrib["r"]))
        self.assertEqual(float(pings[0].attrib["r"]), float(biggest.attrib["r"]))
        self.assertRegex(css, r"\.ping\{[^}]*infinite[^}]*\}")
        self.assertIn(".ping", rm)

        # Word underlines: 5 biggest words, 1.5px stroke in word color, 4px below baseline, 2s each in 10s loop
        words_sorted = sorted(data["words"], key=lambda kv: -kv[1])[:5]
        word_texts = {}
        for el in root.iter(f"{SVG_NS}text"):
            if "stand" in (el.attrib.get("class") or "").split():
                word_texts[(el.text or "").strip()] = el

        ulines = [el for el in root.iter() if "underline" in (el.attrib.get("class") or "").split()]
        self.assertEqual(len(ulines), 5)
        delays = []
        for (w, _), ul in zip(words_sorted, ulines):
            wt = word_texts[w]
            wx = float(wt.attrib["x"])
            wy = float(wt.attrib["y"])
            fs = float(wt.attrib["font-size"])
            expected_w = render_cards._word_w(w, fs)
            self.assertEqual(ul.attrib.get("stroke"), wt.attrib.get("fill"))
            self.assertEqual(ul.attrib.get("stroke-width"), "1.5")
            pts = _path_points(ul.attrib["d"])
            self.assertEqual(len(pts), 2)
            self.assertAlmostEqual(pts[0][0], wx, delta=0.2)
            self.assertAlmostEqual(pts[1][0] - pts[0][0], expected_w, delta=0.2)
            self.assertAlmostEqual(pts[0][1], wy + 4, delta=0.1)
            self.assertAlmostEqual(pts[1][1], wy + 4, delta=0.1)
            delays.append(float(re.search(r"animation-delay:([0-9.]+)s", ul.attrib["style"]).group(1)))

        self.assertEqual(delays, [3.2, 5.2, 7.2, 9.2, 11.2])
        self.assertRegex(css, r"\.underline\{[^}]*10s[^}]*infinite[^}]*\}")
        self.assertIn(".underline", rm)

        # Dots, words, and evenings band stay still; removed classes are absent
        dots_g = next(el for el in root.iter(f"{SVG_NS}g") if "rhythm-dots" in (el.attrib.get("class") or "").split())
        self.assertEqual(len(list(dots_g)), 168)
        self.assertTrue(all(el.tag == f"{SVG_NS}circle" for el in dots_g))
        band = next(el for el in root.iter(f"{SVG_NS}rect") if "band" in (el.attrib.get("class") or "").split())
        self.assertNotIn("band-breathe", band.attrib.get("class", ""))
        for dead in ("wave", "bob", "band-breathe", "sweep"):
            self.assertEqual([el for el in root.iter() if dead in (el.attrib.get("class") or "").split()], [])


if __name__ == "__main__":
    unittest.main()
