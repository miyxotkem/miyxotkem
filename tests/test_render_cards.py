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


def assert_safe_svg(testcase, content):
    root = ET.fromstring(content)
    testcase.assertEqual(root.tag, f"{SVG_NS}svg")
    for el in root.iter():
        testcase.assertFalse(el.tag.lower().endswith("script"), f"unexpected script element: {el.tag}")
    testcase.assertNotIn("<script", content.lower())
    without_xmlns = re.sub(r'xmlns(?::[\w-]+)?="https?://[^"]*"', "", content, flags=re.I)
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


class TestPaletteAndMotion(unittest.TestCase):
    TOKENS = ("INK", "PAPER_INK", "MUTED", "PAPER", "CREAM", "PAPER_EDGE", "SAGE", "CORAL", "MUSTARD")

    def tearDown(self):
        render_cards.use_theme("light")

    def test_theme_tokens_and_transparent_canvas_contrast(self):
        for name in ("light", "dark"):
            theme = render_cards.THEMES[name]
            for tok in self.TOKENS:
                self.assertIn(tok, theme, f"{tok} missing in theme {name}")
            render_cards.use_theme(name)
            for tok in self.TOKENS:
                self.assertEqual(getattr(render_cards, tok), theme[tok])

        # Transparent foreground ink flips between charcoal (light) and butter cream (dark)
        self.assertEqual(render_cards.THEMES["light"]["INK"], "#2E2924")
        self.assertEqual(render_cards.THEMES["dark"]["INK"], "#FBF6D6")
        self.assertNotEqual(render_cards.THEMES["light"]["INK"], render_cards.THEMES["dark"]["INK"])

    def test_reduced_motion_covers_every_animated_class(self):
        rm = _reduced_motion_block(render_cards.BASE_CSS)
        self.assertTrue(rm)
        for cls in (".wobble", ".twinkle", ".fade-in", ".stamp", ".car-track", ".car-static"):
            self.assertIn(cls, render_cards.BASE_CSS)
            self.assertIn(cls, rm)


class TestZineCards(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_header_and_footer_light_dark(self):
        data = load_data()
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            hdr = render_cards.header_card(data)
            assert_safe_svg(self, hdr)
            self.assertIn("hey, i&#39;m phat!", hdr)
            self.assertIn("data:image/png;base64,", hdr)
            self.assertIn(render_cards.THEMES[theme]["INK"], hdr)
            self.assertIn("Mansalva", hdr)
            self.assertIn("wobble", hdr)

            ftr = render_cards.footer_card()
            assert_safe_svg(self, ftr)
            self.assertIn("thanks for stopping by!", ftr)
            self.assertIn("data:image/png;base64,", ftr)
            self.assertIn(render_cards.THEMES[theme]["INK"], ftr)

    def test_pills_self_contained(self):
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            for kind, text, _, tone in render_cards.PILLS:
                out = render_cards.pill_svg(kind, text, tone)
                assert_safe_svg(self, out)
                self.assertIn(text, out)
                self.assertNotIn("shields.io", out.lower())

    def test_about_torn_paper_note(self):
        data = load_data()
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            out = render_cards.about_card(data)
            assert_safe_svg(self, out)
            self.assertIn("software engineering @ uit", out)
            self.assertIn("machines that see", out)
            self.assertIn("backend microservices", out)
            self.assertIn(render_cards.busiest_part(data), out)
            self.assertIn("Indie Flower", out)

    def test_stack_featured_and_carousel(self):
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            stk = render_cards.stack_card()
            assert_safe_svg(self, stk)
            for _, label in render_cards.TOOLS:
                self.assertIn(f">{label}<", stk)

            feat = render_cards.featured_card()
            assert_safe_svg(self, feat)
            self.assertIn("LOGTRANSAD!", feat)
            self.assertIn("IEEE ISWTA 2026", feat)

            car = render_cards.carousel_card()
            assert_safe_svg(self, car)
            for needle in ("multi-vlm uav", "drone 0.98", "smartedu", "myinsight datathon", "uit projects", "mods"):
                self.assertIn(needle, car)
            self.assertIn("car-track", car)
            self.assertIn("car-static", car)


class TestReceiptCard(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_receipt_live_data_and_dark(self):
        data = load_data()
        out = render_cards.receipt_card(data)
        assert_safe_svg(self, out)
        self.assertLess(len(out), 250_000)

        total_str = f"{render_cards.year_total(data):,}"
        streak = data["stats"]["current_streak"]
        active = data["stats"]["active_days"]
        part = render_cards.busiest_part(data)
        for needle in (
            "MIYXOTKEM · CODING RECEIPT",
            total_str,
            f"{streak}-day streak",
            f"{active:,} days",
            f"mostly {part}",
            "12-MONTH PULSE",
            "TOP COMMIT WORDS",
            "UIT · HCMC",
            "UPDATED",
            "UTC+7",
            "log",
            "pr",
            "docs",
        ):
            self.assertIn(needle, out)

        render_cards.use_theme("dark")
        dark = render_cards.receipt_card(data)
        assert_safe_svg(self, dark)
        self.assertIn(render_cards.THEMES["dark"]["PAPER"], dark)
        self.assertIn(render_cards.THEMES["dark"]["PAPER_INK"], dark)

    def test_receipt_edge_cases(self):
        empty = {
            "days": [],
            "hours": [0] * 24,
            "words": [],
            "stats": {},
            "tz_offset": -5,
            "updated": "not-a-date",
        }
        out = render_cards.receipt_card(empty)
        assert_safe_svg(self, out)
        self.assertIn("0-day streak", out)
        self.assertIn("UTC-5", out)
        self.assertIn("no commits yet this month", out)

        base = load_data()
        big = {
            **base,
            "days": [{"date": "2026-06-01", "count": 12345}],
            "stats": {"current_streak": 365, "longest_streak": 365, "active_days": 365},
            "words": [["ảnh", 99], ["feat", 12], ["fix", 8]],
        }
        big_out = render_cards.receipt_card(big)
        assert_safe_svg(self, big_out)
        self.assertIn("12,345", big_out)
        self.assertIn("365-day streak", big_out)
        self.assertNotIn(">ảnh<", big_out)
        self.assertIn("feat", big_out)


class TestWireUp(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_main_generates_pairs_and_readme(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = os.path.join(tmp, "cards")
            os.makedirs(out_dir)
            with open(os.path.join(out_dir, "orbit.svg"), "w", encoding="utf-8") as f:
                f.write("<svg/>")
            readme_path = os.path.join(tmp, "README.md")
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write("<!-- cards:start --><!-- cards:end -->\n")

            with mock.patch.object(render_cards, "OUT", out_dir), \
                 mock.patch.object(render_cards, "README", readme_path):
                render_cards.main()

            basenames = [
                "header", "pill-portfolio", "pill-resume", "pill-email",
                "about", "stack", "featured", "carousel", "receipt", "footer",
            ]
            expected = {f"{n}{sfx}.svg" for n in basenames for sfx in ("", "-dark")}
            self.assertEqual(set(os.listdir(out_dir)), expected)

            for fn in expected:
                with open(os.path.join(out_dir, fn), encoding="utf-8") as f:
                    content = f.read()
                assert_safe_svg(self, content)
                self.assertLess(len(content), 400_000, f"{fn} too large: {len(content)}")

            with open(readme_path, encoding="utf-8") as f:
                readme = f.read()

            for section in (
                "## a little bit about me!",
                "### tools i reach for",
                "## things i've made",
                "## coding receipt",
            ):
                self.assertIn(section, readme)

            for name in basenames:
                self.assertIn(f"./cards/{name}.svg", readme)
                self.assertIn(f"./cards/{name}-dark.svg", readme)
            for old in ("cover.svg", "orbit.svg", "climb.svg", "rhythm.svg"):
                self.assertNotIn(old, readme)
            self.assertNotIn("shields.io", readme.lower())
            self.assertIn("blob/HEAD/resume.pdf", readme)
            self.assertNotIn("blob/main/resume.pdf", readme)
            for label, url in render_cards.FOOTER_LINKS:
                self.assertIn(f'<a href="{url}"><code>{label} ↗</code></a>', readme)


if __name__ == "__main__":
    unittest.main()
