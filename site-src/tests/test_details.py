"""The project details card (ADR-003): one dialog per project, opened by data-project triggers in every theme."""
from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

import build


class DetailsCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "dist"
        build.build(cls.out)
        cls.data = build.load_data()
        cls.others = [p for p in cls.data["projects"] if not p["featured"]]
        cls.featured = next(p for p in cls.data["projects"] if p["featured"])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def pages(self):
        return [self.out / "index.html"] + [self.out / th["id"] / "index.html" for th in build.load_themes()]

    def test_every_page_has_a_dialog_for_every_non_featured_project(self):
        for page in self.pages():
            html = page.read_text(encoding="utf-8")
            for p in self.others:
                self.assertIn(f'<dialog class="pd" id="pd-{p["id"]}"', html, f"{page.relative_to(self.out)}: {p['id']}")
            self.assertNotIn(f'id="pd-{self.featured["id"]}"', html)

    def test_every_trigger_points_at_a_dialog_on_the_same_page(self):
        for page in self.pages():
            html = page.read_text(encoding="utf-8")
            triggers = re.findall(r'data-project="([^"]+)"', html)
            self.assertTrue(triggers, f"{page.relative_to(self.out)} has no triggers")
            for pid in triggers:
                self.assertIn(f'id="pd-{pid}"', html, f"{page.relative_to(self.out)}: trigger {pid} has no dialog")
            self.assertNotIn(f'data-project="{self.featured["id"]}"', html)

    def test_a_trigger_that_is_a_link_still_goes_to_the_repository_without_javascript(self):
        for page in self.pages():
            html = page.read_text(encoding="utf-8")
            for tag in re.findall(r"<a [^>]*data-project=[^>]*>", html):
                self.assertRegex(tag, r'href="[^"#]', f"{page.relative_to(self.out)}: {tag}")

    def test_each_dialog_is_labelled_closable_and_shows_the_body_and_links(self):
        html = (self.out / "bento" / "index.html").read_text(encoding="utf-8")
        for p in self.others:
            start = html.index(f'<dialog class="pd" id="pd-{p["id"]}"')
            dialog = html[start:html.index("</dialog>", start)]
            self.assertIn(f'aria-labelledby="pd-{p["id"]}-t"', dialog)
            self.assertIn(f'<h2 id="pd-{p["id"]}-t">', dialog)
            self.assertIn("data-close", dialog)
            for paragraph in p["body"]:
                self.assertIn(build_escape(paragraph), dialog)
            for link in p["links"]:
                if link["url"]:
                    self.assertIn(link["label"], dialog)

    def test_the_first_link_is_the_main_button_and_comes_before_the_long_text(self):
        html = (self.out / "bento" / "index.html").read_text(encoding="utf-8")
        start = html.index('<dialog class="pd" id="pd-resume-workshop"')
        dialog = html[start:html.index("</dialog>", start)]
        self.assertLess(dialog.index("pd-main"), dialog.index("<p>A local site"))
        self.assertIn("https://github.com/vrpatel01/resume-workshop", dialog)

    def test_the_opener_script_ignores_modified_clicks_and_missing_dialogs(self):
        html = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn("e.metaKey||e.ctrlKey||e.shiftKey", html)
        self.assertIn("if(d&&d.showModal)", html)


def build_escape(text: str) -> str:
    """The way the template engine escapes text (apostrophes and quotes become entities)."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#39;").replace('"', "&#34;")


if __name__ == "__main__":
    unittest.main()
