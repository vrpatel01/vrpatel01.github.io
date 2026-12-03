"""The site must scale to many projects (ADR-004): every theme renders them, each gets its card, and the Dashboard timeline grows."""
from __future__ import annotations

import copy
import re
import unittest

import build

COUNT = 16


def crowded(count: int = COUNT) -> dict:
    data = build.load_data()
    originals = [p for p in data["projects"] if not p["featured"]]
    extra = []
    for k in range(1, count - len(data["projects"]) + 1):
        clone = copy.deepcopy(originals[k % len(originals)])
        clone.update({"id": f"sample-{k}", "title": f"Sample project {k}", "related": [], "images": [], "start": f"2027-0{1 + k % 9}", "end": f"2028-0{1 + k % 9}"})
        extra.append(clone)
    data["projects"] = data["projects"] + extra
    return data


class ManyProjects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = crowded()
        cls.themes = build.load_themes()
        cls.pages = {t["id"]: build.render(cls.data, cls.themes, t, False) for t in cls.themes}

    def test_the_crowded_data_is_valid_and_really_has_many_projects(self):
        self.assertEqual(build.validate_data(self.data), [])
        self.assertEqual(len(self.data["projects"]), COUNT)

    def test_every_theme_renders_every_project_and_its_details_card(self):
        for theme, html in self.pages.items():
            for p in self.data["projects"]:
                if p["featured"]:
                    continue
                self.assertIn(f'id="pd-{p["id"]}"', html, f"{theme}: {p['id']}")
                self.assertIn(p["title"], html, f"{theme}: {p['id']}")

    def test_bento_has_no_fixed_slot_per_project(self):
        css = (build.THEMES / "bento" / "theme.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"\.p-[a-z-]+\{grid-area")
        self.assertIn(".plist{", css)

    def test_the_dashboard_timeline_reaches_the_latest_year_and_grows_with_the_projects(self):
        html = self.pages["dashboard"]
        self.assertIn("2020 – 2028", html)
        self.assertRegex(html, r">2028</text>")
        height = int(re.search(r'viewBox="0 0 960 (\d+)"', html).group(1))
        dated = [p for p in self.data["projects"] if "start" in p]
        self.assertGreaterEqual(height, 190 + (len(dated) - 1) * 22)

    def test_the_dashboard_timeline_is_unchanged_in_size_when_dates_stay_within_2026(self):
        plain = build.render(build.load_data(), self.themes, next(t for t in self.themes if t["id"] == "dashboard"), False)
        self.assertIn("2020 – 2026", plain)


if __name__ == "__main__":
    unittest.main()
