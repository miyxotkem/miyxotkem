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
ANIM_CLASSES = {"u", "i", "draw", "pop", "b", "swipe", "bob", "peekbob", "steam", "bbox", "drift"}


def load_data():
    with open(os.path.join(REPO, "tests", "fixtures", "contributions.json"), encoding="utf-8") as f:
        return json.load(f)


def assert_safe_svg(testcase, svg_text):
    root = ET.fromstring(svg_text)
    testcase.assertEqual(root.tag, f"{SVG_NS}svg")
    for el in root.iter():
        testcase.assertFalse(el.tag.lower().endswith("script"), f"unexpected script element: {el.tag}")
        classes = set((el.attrib.get("class") or "").split())
        if "transform" in el.attrib:
            testcase.assertFalse(
                classes & ANIM_CLASSES,
                f"transform + animated class collision on {el.tag}: {classes} / {el.attrib.get('transform')}",
            )
    testcase.assertNotIn("<script", svg_text.lower())
    without_xmlns = re.sub(r'xmlns(?::[\w-]+)?="https?://[^"]*"', "", svg_text, flags=re.I)
    testcase.assertNotIn("http", without_xmlns.lower())
    testcase.assertLess(len(svg_text), 400_000)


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
    def tearDown(self):
        render_cards.use_theme("light")

    def test_themes_flip_canvas_ink_and_keep_warm_paper(self):
        light = render_cards.THEMES["light"]
        dark = render_cards.THEMES["dark"]
        self.assertEqual(light["CANVAS_INK"], "#2E2924")
        self.assertEqual(dark["CANVAS_INK"], "#FBF6D6")
        self.assertEqual(light["PAPER"], dark["PAPER"])
        self.assertEqual(light["PAPER_BUTTER"], dark["PAPER_BUTTER"])

        render_cards.use_theme("dark")
        self.assertEqual(render_cards.CANVAS_INK, "#FBF6D6")
        render_cards.use_theme("light")
        self.assertEqual(render_cards.CANVAS_INK, "#2E2924")

    def test_reduced_motion_covers_all_classes(self):
        rm = _reduced_motion_block(render_cards.CSS)
        self.assertTrue(rm)
        for cls in ANIM_CLASSES:
            self.assertIn(f".{cls}", render_cards.CSS)
            self.assertIn(f".{cls}", rm)

    def test_bundled_fonts_and_ofl_licenses_exist(self):
        for _, _, _, fn in render_cards.FONT_FILES.values():
            p = os.path.join(REPO, "fonts", fn)
            self.assertTrue(os.path.isfile(p), f"missing font: {fn}")
            with open(p, "rb") as f:
                self.assertEqual(f.read(4), b"wOFF", f"invalid WOFF header: {fn}")
        for lic in ("OFL-Mansalva.txt", "OFL-IndieFlower.txt", "OFL-Caveat.txt", "OFL-Geist.txt"):
            self.assertTrue(os.path.isfile(os.path.join(REPO, "fonts", lic)), f"missing license: {lic}")


class TestSections(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_header_light_and_dark(self):
        data = load_data()
        expected_total = f"{render_cards.year_total(data):,}"
        streak = str(data["stats"]["current_streak"])

        light = render_cards.header_svg(data)
        assert_safe_svg(self, light)
        for needle in ("hey, i&#x27;m phat!", "thinh phat ho", "builds machines that see", expected_total, f"{streak}-day streak", "data:image/png;base64,", "#2E2924"):
            self.assertIn(needle, light)

        render_cards.use_theme("dark")
        dark = render_cards.header_svg(data)
        assert_safe_svg(self, dark)
        self.assertIn("#FBF6D6", dark)
        self.assertIn("data:image/png;base64,", dark)

    def test_about_and_tool_stickers(self):
        data = load_data()
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            out = render_cards.about_svg(data)
            assert_safe_svg(self, out)
            for needle in (
                "a little field note",
                "software engineering student",
                "ai / computer vision",
                "late at night",
                "EST. 2024 · UIT",
                "Python",
                "PyTorch",
                "TypeScript",
                "JavaScript",
                "Swift",
                "C# / .NET",
                "Docker",
                "PostgreSQL",
                "Redis",
                "RabbitMQ",
                "Claude",
                "Antigravity",
                "agy-grad",
            ):
                self.assertIn(needle, out)

    def test_projects_scraps(self):
        data = load_data()
        for theme in ("light", "dark"):
            render_cards.use_theme(theme)
            out = render_cards.projects_svg(data)
            assert_safe_svg(self, out)
            for needle in (
                "LogTransAD",
                "IEEE ISWTA 2026",
                "0.804 F1 · 0.995 recall",
                "Multi-VLM UAV Auto-Labeling",
                "drone 0.98",
                "Slurm HPC",
                "SmartEdu Backend",
                "SE361",
                "YARP",
                "RabbitMQ",
                "Redis",
                "7 services · .NET",
            ):
                self.assertIn(needle, out)

    def test_footer_contrast_and_peeking_sticker(self):
        data = load_data()
        light = render_cards.footer_svg(data)
        assert_safe_svg(self, light)
        self.assertIn("thanks for stopping by!", light)
        self.assertIn("data:image/png;base64,", light)
        self.assertIn('fill="#2E2924"', light)

        render_cards.use_theme("dark")
        dark = render_cards.footer_svg(data)
        assert_safe_svg(self, dark)
        self.assertIn('fill="#FBF6D6"', dark)
        self.assertIn("data:image/png;base64,", dark)

    def test_link_stamps(self):
        for lbl, _, skey in render_cards.LINK_STAMPS:
            for theme in ("light", "dark"):
                render_cards.use_theme(theme)
                out = render_cards.stamp_svg(lbl, skey)
                assert_safe_svg(self, out)
                self.assertIn(lbl, out)


class TestNotebook(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_notebook_live_data_and_determinism(self):
        data = load_data()
        out1 = render_cards.notebook_svg(data)
        out2 = render_cards.notebook_svg(data)
        self.assertEqual(out1, out2, "notebook SVG must be byte-deterministic for clean hourly diffs")
        assert_safe_svg(self, out1)

        total_str = f"{render_cards.year_total(data):,}"
        streak = data["stats"]["current_streak"]
        active = data["stats"]["active_days"]
        for needle in (
            "lab log · 2026",
            total_str,
            f"{streak}d",
            f">{active}<",
            "MONTH BY MONTH · 2026",
            "best day:",
            "WHEN I'M USUALLY AWAKE",
            "6am",
            "noon",
            "6pm",
            "midnight",
            "COMMIT SCRATCH NOTES",
            f"mostly {render_cards.busiest_part(data)}",
        ):
            self.assertIn(needle, out1)

        # Ensure non-ASCII Vietnamese words are excluded from Latin-only bundled fonts
        self.assertNotIn(">ảnh<", out1)
        self.assertNotIn(">nút<", out1)

        render_cards.use_theme("dark")
        dark = render_cards.notebook_svg(data)
        assert_safe_svg(self, dark)
        self.assertIn('fill="#FBF6D6"', dark)

    def test_notebook_edge_cases(self):
        base = load_data()

        # January (single month)
        jan = {**base, "days": [d for d in base["days"] if d["date"].startswith("2026-01")][:15]}
        assert_safe_svg(self, render_cards.notebook_svg(jan))

        # Leap year
        leap = {
            **base,
            "stats": {**base["stats"], "total": 42, "active_days": 2, "best_day": {"date": "2028-02-29", "count": 40}},
            "days": [{"date": "2028-02-29", "count": 40}, {"date": "2028-12-31", "count": 2}],
        }
        leap_svg = render_cards.notebook_svg(leap)
        assert_safe_svg(self, leap_svg)
        self.assertIn("lab log · 2028", leap_svg)
        self.assertIn("Feb 29", leap_svg)

        # Zero contributions, negative tz, missing week_hours/words
        zero = {
            "user": "miyxotkem",
            "tz_offset": -5,
            "hours": [0] * 24,
            "stats": {"total": 0, "current_streak": 0, "active_days": 0, "best_day": {}},
            "days": [{"date": "2026-03-01", "count": 0}],
            "words": [],
            "month_events": [],
        }
        zero_svg = render_cards.notebook_svg(zero)
        assert_safe_svg(self, zero_svg)
        self.assertIn("UTC-5", zero_svg)
        self.assertIn("no timed contributions yet", zero_svg)
        self.assertIn("no commit words yet", zero_svg)

        # Large numbers
        big = {
            **base,
            "stats": {**base["stats"], "total": 12345, "current_streak": 365, "active_days": 365},
            "days": [{"date": "2026-12-01", "count": 12345}],
        }
        big_svg = render_cards.notebook_svg(big)
        assert_safe_svg(self, big_svg)
        self.assertIn("12,345", big_svg)
        self.assertIn("365d", big_svg)


class TestWireUp(unittest.TestCase):
    def tearDown(self):
        render_cards.use_theme("light")

    def test_main_writes_frameless_spread_and_readme(self):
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

            sections = ("header", "about", "projects", "notebook", "footer")
            stamps = [f"stamp-{render_cards.stamp_slug(lbl)}" for lbl, _, _ in render_cards.LINK_STAMPS]
            expected = {f"{name}{sfx}.svg" for name in (*sections, *stamps) for sfx in ("", "-dark")}
            self.assertEqual(set(os.listdir(out_dir)), expected)

            for fn in expected:
                with open(os.path.join(out_dir, fn), encoding="utf-8") as f:
                    assert_safe_svg(self, f.read())

            with open(readme_path, encoding="utf-8") as f:
                readme = f.read()

            order = [readme.index(f"./cards/{name}.svg") for name in sections]
            self.assertEqual(order, sorted(order))
            for name in sections:
                self.assertIn(f"./cards/{name}-dark.svg", readme)
            for lbl, url, _ in render_cards.LINK_STAMPS:
                slug = render_cards.stamp_slug(lbl)
                self.assertIn(f'<a href="{url}">', readme)
                self.assertIn(f"./cards/stamp-{slug}.svg", readme)
                self.assertIn(f"./cards/stamp-{slug}-dark.svg", readme)
            for old in ("cover.svg", "orbit.svg", "climb.svg", "rhythm.svg"):
                self.assertNotIn(old, readme)
            self.assertIn("blob/HEAD/resume.pdf", readme)
            self.assertNotIn("blob/main/resume.pdf", readme)
            self.assertNotIn("<table", readme)

    def test_workflow_tracks_dynamic_default_branch(self):
        wf_path = os.path.join(REPO, ".github", "workflows", "profile-cards.yml")
        with open(wf_path, encoding="utf-8") as f:
            wf = f.read()
        self.assertIn("github.ref_name == github.event.repository.default_branch", wf)
        self.assertIn("--jq .default_branch", wf)
        self.assertIn('git push --quiet origin "HEAD:$branch"', wf)
        for hardcoded in ("origin main", "origin/main", "HEAD:main", "--ref main"):
            self.assertNotIn(hardcoded, wf)
        self.assertFalse(os.path.exists(os.path.join(REPO, ".github", "workflows", "profile-widgets.yml")))


if __name__ == "__main__":
    unittest.main()
