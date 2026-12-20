import json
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

SVG_NS = "{http://www.w3.org/2000/svg}"


def load_data():
    with open(os.path.join(REPO, "tests", "fixtures", "contributions.json"), encoding="utf-8") as f:
        return json.load(f)


def assert_safe_svg(testcase, svg_text):
    root = ET.fromstring(svg_text)
    testcase.assertEqual(root.tag, f"{SVG_NS}svg")
    for el in root.iter():
        testcase.assertFalse(el.tag.lower().endswith("script"), f"unexpected script element: {el.tag}")
    testcase.assertNotIn("<script", svg_text.lower())
    without_xmlns = re.sub(r'xmlns(?::[\w-]+)?="https?://[^"]*"', "", svg_text, flags=re.I)
    testcase.assertNotIn("http", without_xmlns.lower())
    return root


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


class TestThemeFontsAndMotion(unittest.TestCase):
    TOKENS = (
        "DESK", "DESK_EDGE", "DOT", "HALFTONE_1", "HALFTONE_2",
        "MAT_INK", "MAT_MUTED", "PAPER_INK", "PAPER_MUTED",
        "NOTE_YELLOW", "NOTE_CREAM", "CARD_BG", "RED_PEN", "BLUE_PEN",
        "GREEN_INK", "MUSTARD", "HILITE", "COVER_BOARD", "PAGE", "LEVELS",
    )
    INTRO_CLASSES = {"u", "i", "pop", "draw", "wipe", "rise"}
    IDLE_CLASSES = {"beat", "bob", "steam"}

    def tearDown(self):
        render_cards.use_theme("light")

    def test_palettes_and_theme_switching(self):
        for name in ("light", "dark"):
            theme = render_cards.THEMES[name]
            for tok in self.TOKENS:
                self.assertIn(tok, theme, f"{tok} missing in {name}")
            self.assertEqual(len(theme["LEVELS"]), 5)
            render_cards.use_theme(name)
            for tok in self.TOKENS:
                self.assertEqual(getattr(render_cards, tok), theme[tok])

        self.assertEqual(render_cards.THEMES["light"]["DESK"], "#f6f2e7")
        self.assertEqual(render_cards.THEMES["dark"]["DESK"], "#1a1917")

    def test_offline_ofl_fonts_and_sticker_exist(self):
        for _, _, _, fn in render_cards.FONT_FILES.values():
            path = os.path.join(render_cards.FONTS, fn)
            self.assertTrue(os.path.isfile(path), f"missing font file: {fn}")
        for lic in ("OFL-Mansalva.txt", "OFL-Caveat.txt", "OFL-Geist.txt"):
            self.assertTrue(os.path.isfile(os.path.join(render_cards.FONTS, lic)), f"missing license: {lic}")
        sticker = os.path.join(render_cards.ASSETS, "portrait-sticker.png")
        self.assertTrue(os.path.isfile(sticker))

    def test_reduced_motion_and_no_transform_animation_collisions(self):
        rm = _reduced_motion_block(render_cards.CSS)
        self.assertTrue(rm, "prefers-reduced-motion block missing")
        all_anim = self.INTRO_CLASSES | self.IDLE_CLASSES
        for cls in all_anim:
            self.assertIn(f".{cls}", render_cards.CSS)
            self.assertIn(f".{cls}", rm)

        data = load_data()
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            for builder in (render_cards.desk_card, render_cards.notebook_card):
                out = builder(data)
                root = assert_safe_svg(self, out)
                for el in root.iter():
                    classes = set((el.attrib.get("class") or "").split())
                    self.assertFalse(
                        (classes & self.INTRO_CLASSES) and (classes & self.IDLE_CLASSES),
                        f"element mixes intro and idle classes: {classes}",
                    )
                    if "transform" in el.attrib:
                        self.assertFalse(
                            classes & all_anim,
                            f"transform attribute collides with animated CSS class: {classes}",
                        )


class TestDeskCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_desk_content_and_embedded_portrait(self):
        data = load_data()
        out = render_cards.desk_card(data)
        root = assert_safe_svg(self, out)
        self.assertEqual(root.attrib.get("width"), "880")
        self.assertLess(len(out), 400_000)
        self.assertIn("data:image/png;base64,", out)
        self.assertIn("data:font/woff;base64,", out)

        total_str = f"{render_cards.year_total(data):,}"
        streak = data["stats"]["current_streak"]
        for needle in (
            "hey, i'm phat!",
            "thinh phat ho",
            "builds machines that see",
            "software engineering student at UIT (hcmc)",
            "GPA 8.77/10",
            f"{total_str} contribs",
            f"{streak}d streak",
            "Python", "PyTorch", "TypeScript", "JavaScript",
            "C# / .NET", "Docker", "PostgreSQL", "Claude",
            "LogTransAD", "0.804 F1 · 0.995 recall", "ACCEPTED", "IEEE 2026", "ISWTA",
            "Multi-VLM UAV Labeling", "drone 0.98", "Qwen · Gemma · InternVL", "Slurm HPC",
            "SmartEdu Microservices", "7 services", "YARP", "RabbitMQ", "Redis",
        ):
            self.assertIn(needle, out)

    def test_desk_dark_and_edge_cases(self):
        data = load_data()
        render_cards.use_theme("dark")
        dark_svg = render_cards.desk_card(data)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["DESK"], dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["NOTE_YELLOW"], dark_svg)

        render_cards.use_theme("light")
        edge = {
            **data,
            "days": [{"date": "2026-05-01", "count": 12345}],
            "stats": {**data["stats"], "current_streak": 365},
        }
        edge_svg = render_cards.desk_card(edge)
        assert_safe_svg(self, edge_svg)
        self.assertIn("12,345 contribs", edge_svg)
        self.assertIn("365d streak", edge_svg)

        empty_svg = render_cards.desk_card({"days": [], "stats": {}})
        assert_safe_svg(self, empty_svg)
        self.assertIn("0 contribs", empty_svg)


class TestNotebookCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_busiest_part_detection(self):
        late = {"hours": [0] * 24}
        late["hours"][23] = 20
        self.assertEqual(render_cards.busiest_part(late), "late nights")

        morn = {"hours": [0] * 24}
        morn["hours"][9] = 20
        self.assertEqual(render_cards.busiest_part(morn), "mornings")

    def test_notebook_live_metrics_and_sections(self):
        data = load_data()
        out = render_cards.notebook_card(data)
        root = assert_safe_svg(self, out)
        self.assertEqual(root.attrib.get("width"), "880")
        self.assertLess(len(out), 400_000)

        total_str = f"{render_cards.year_total(data):,}"
        streak = data["stats"]["current_streak"]
        for needle in (
            "field log · 2026",
            "clock &amp; margins",
            total_str,
            f"{streak}d",
            "current streak",
            "active days",
            "month by month",
            "peak: Nov",
            "this month · November",
            "when i usually code:",
            "mostly evenings",
            "6am", "noon", "6pm", "midnight",
            "UTC+7",
            "words in my commits",
            ">log<", ">pr<", ">docs<", ">fix<",
            "p. 042", "p. 043",
        ):
            self.assertIn(needle, out)

        # Non-ASCII words in fixture ("phòng") are filtered out so Latin handwriting font stays clean
        self.assertNotIn("phòng", out)

    def test_notebook_best_day_in_and_out_of_month(self):
        base = load_data()
        in_mo = {
            **base,
            "stats": {**base["stats"], "best_day": {"date": "2026-11-20", "count": 53}},
        }
        svg_in = render_cards.notebook_card(in_mo)
        assert_safe_svg(self, svg_in)
        self.assertIn("best day: Nov 20 (53)", svg_in)

        out_mo = {
            **base,
            "stats": {**base["stats"], "best_day": {"date": "2026-10-21", "count": 99}},
        }
        svg_out = render_cards.notebook_card(out_mo)
        assert_safe_svg(self, svg_out)
        self.assertIn("year record: Oct 21 (99)", svg_out)
        self.assertIn("top this mo:", svg_out)

    def test_notebook_edge_cases_and_dark(self):
        base = load_data()

        # January single-month + zero contributions + negative timezone + empty words
        zero_jan = {
            **base,
            "tz_offset": -5,
            "hours": [0] * 24,
            "week_hours": [[0] * 24 for _ in range(7)],
            "words": [],
            "month_events": [],
            "days": [{"date": f"2026-01-{d:02d}", "count": 0} for d in range(1, 12)],
            "stats": {"total": 0, "current_streak": 0, "best_day": {"date": "", "count": 0}},
        }
        z_svg = render_cards.notebook_card(zero_jan)
        assert_safe_svg(self, z_svg)
        self.assertIn("this month · January", z_svg)
        self.assertIn("0 so far", z_svg)
        self.assertIn("no timed contributions yet (UTC-5)", z_svg)
        self.assertIn("no commit words yet this month", z_svg)

        # Leap year February (29 days) + mornings sun doodle + missing week_hours fallback
        morn_hours = [0] * 24
        morn_hours[8] = 40
        leap_feb = {
            k: v for k, v in base.items() if k != "week_hours"
        }
        leap_feb.update({
            "hours": morn_hours,
            "days": [{"date": "2028-02-10", "count": 7}, {"date": "2028-02-29", "count": 12}],
            "stats": {"total": 19, "current_streak": 1, "best_day": {"date": "2028-02-29", "count": 12}},
        })
        l_svg = render_cards.notebook_card(leap_feb)
        assert_safe_svg(self, l_svg)
        self.assertIn("this month · February", l_svg)
        self.assertIn(">29<", l_svg)
        self.assertIn("mostly mornings", l_svg)

        render_cards.use_theme("dark")
        dark_svg = render_cards.notebook_card(base)
        assert_safe_svg(self, dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["DESK"], dark_svg)
        self.assertIn(render_cards.THEMES["dark"]["PAGE"], dark_svg)


class TestMainAndReadme(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_main_writes_two_seamless_sheets_and_updates_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "cards")
            os.makedirs(out_dir)
            with open(os.path.join(out_dir, "cover.svg"), "w", encoding="utf-8") as f:
                f.write("<svg/>")
            readme_path = os.path.join(tmp, "README.md")
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write("<!-- cards:start --><!-- cards:end -->\n")

            with mock.patch.object(render_cards, "OUT", out_dir), \
                 mock.patch.object(render_cards, "README", readme_path):
                render_cards.main()

            expected = {
                "desk.svg", "desk-dark.svg",
                "notebook.svg", "notebook-dark.svg",
            }
            self.assertEqual(set(os.listdir(out_dir)), expected)

            for fn in expected:
                with open(os.path.join(out_dir, fn), encoding="utf-8") as f:
                    content = f.read()
                assert_safe_svg(self, content)
                self.assertLess(len(content), 400_000)

            with open(readme_path, encoding="utf-8") as f:
                readme = f.read()

            # Desk comes before notebook, no Markdown headings inserted between them
            self.assertLess(readme.index("./cards/desk.svg"), readme.index("./cards/notebook.svg"))
            self.assertIn("./cards/desk-dark.svg", readme)
            self.assertIn("./cards/notebook-dark.svg", readme)
            self.assertNotRegex(readme, r"^#+ ", "unexpected Markdown heading in seamless README")

            desk_link_re = (
                rf'<a href="{re.escape(render_cards.LINK_URL)}">'
                r'<picture><source[^>]*srcset="\./cards/desk-dark\.svg\?v=[0-9a-f]+"[^>]*/>'
                r'<img src="\./cards/desk\.svg\?v=[0-9a-f]+" width="100%"[^>]*/></picture></a>'
            )
            self.assertRegex(readme, desk_link_re)
            for t, u in render_cards.FOOTER_LINKS:
                self.assertIn(f'<a href="{u}"><code>{t} ↗</code></a>', readme)
            self.assertIn("blob/HEAD/resume.pdf", readme)
            self.assertNotIn("blob/main/resume.pdf", readme)
            self.assertLess(readme.index("./cards/notebook.svg"), readme.index("<code>portfolio ↗</code>"))


if __name__ == "__main__":
    unittest.main()
