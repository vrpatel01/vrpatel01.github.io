"""Tests for the data/theme static site. Run from site/:  python -m unittest discover -s tests -t .

Offline and fast. Browser checks (overflow, random landing) live in scripts/check_browser.py.
"""
from __future__ import annotations

import copy
import datetime as dt
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

import build

ROOT = Path(__file__).resolve().parent.parent
_SITE = __import__("json").loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
LIVE = (ROOT / _SITE["passthrough_from"]).resolve()
BANNED_FILE = ROOT / _SITE["banned_file"]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.h1, self.attrs = [], 0, {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and "href" in a:
            self.hrefs.append(a["href"])
        if tag == "h1":
            self.h1 += 1
        if tag == "html":
            self.attrs["lang"] = a.get("lang")
        if tag == "link" and a.get("rel") == "canonical":
            self.attrs["canonical"] = a.get("href")


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "dist"
        cls.report = build.build(cls.out)
        cls.data = build.load_data()
        cls.themes = build.load_themes()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---- data -----------------------------------------------------------
    def test_data_is_valid(self):
        self.assertEqual(build.validate_data(self.data), [])

    def test_missing_field_is_reported(self):
        d = copy.deepcopy(self.data)
        del d["projects"][0]["summary"]
        self.assertTrue(any("summary missing" in e for e in build.validate_data(d)))

    def test_fact_without_date_or_source_is_refused(self):
        d = copy.deepcopy(self.data)
        d["facts"][0]["as_of"] = ""
        self.assertTrue(any("needs a date and a source" in e for e in build.validate_data(d)))

    def test_note_must_reference_a_real_project(self):
        d = copy.deepcopy(self.data)
        d["notes"][0]["project"] = "no-such-project"
        self.assertTrue(any("not a project id" in e for e in build.validate_data(d)))

    def test_related_must_reference_another_project(self):
        d = copy.deepcopy(self.data)
        d["projects"][1]["related"] = ["no-such-project"]
        self.assertTrue(any("related" in e for e in build.validate_data(d)))

    def test_dates_must_be_year_month_and_iso(self):
        d = copy.deepcopy(self.data)
        d["history"][0]["start"] = "2022"
        d["credentials"][0]["date"] = "Nov 2022"
        d["facts"][0]["as_of"] = "17/11/2026"
        errs = " ".join(build.validate_data(d))
        self.assertIn("start must be YYYY-MM", errs)
        self.assertIn("date must be YYYY-MM", errs)
        self.assertIn("as_of must be an ISO date", errs)

    def test_facts_are_not_stale(self):
        limit = dt.date.today() - dt.timedelta(days=120)
        for f in self.data["facts"]:
            self.assertGreaterEqual(dt.date.fromisoformat(f["as_of"]), limit, f"fact {f['id']} is over 120 days old: re-check it")

    def test_summaries_fit_small_tiles(self):
        for p in self.data["projects"]:
            self.assertLessEqual(len(p["summary"]), 160, p["id"])

    # ---- themes ---------------------------------------------------------
    def test_every_theme_meets_the_contract(self):
        for t in self.themes:
            self.assertEqual(build.validate_theme(t), [], t["id"])

    def test_missing_macro_is_caught(self):
        t = copy.deepcopy(self.themes[0])
        tmp = self.tmp / "badtheme"
        shutil.copytree(t["_dir"], tmp)
        c = tmp / "components.html"
        c.write_text(c.read_text(encoding="utf-8").replace("macro contact(", "macro contactx("), encoding="utf-8")
        t["_dir"] = tmp
        self.assertTrue(any("missing macro contact()" in e for e in build.validate_theme(t)))

    def test_scaffold_builds_and_stays_out_of_rotation(self):
        themes_dir = self.tmp / "themes"
        shutil.copytree(build.THEMES, themes_dir)
        orig = build.THEMES
        build.THEMES = themes_dir
        try:
            build.new_theme("trial-theme")
            ts = build.load_themes()
            t = next(x for x in ts if x["id"] == "trial-theme")
            self.assertFalse(t["in_rotation"])
            self.assertEqual(build.validate_theme(t), [])
            html = build.render(self.data, ts, t, False)
            self.assertIn("<h1>Vipul Patel</h1>", html)
            ctx = build.context(self.data, ts, t, False)
            self.assertNotIn("trial-theme", ctx["theme_ids"])
        finally:
            build.THEMES = orig

    def test_fallback_must_be_in_rotation(self):
        themes = copy.deepcopy(self.themes)
        for t in themes:
            if t["id"] == self.data["site"]["fallback_theme"]:
                t["in_rotation"] = False
        out = self.tmp / "invalid-fallback"
        with patch.object(build, "load_themes", return_value=themes):
            with self.assertRaisesRegex(SystemExit, "must exist and be in rotation"):
                build.build(out)
        self.assertFalse(out.exists(), "an invalid fallback must be refused before writing")

    # ---- output ---------------------------------------------------------
    def pages(self):
        return [self.out / "index.html"] + [self.out / t["id"] / "index.html" for t in self.themes]

    def test_pages_exist(self):
        for p in self.pages():
            self.assertTrue(p.exists(), p)
        self.assertTrue((self.out / ".nojekyll").exists())

    def test_banned_strings_never_reach_output(self):
        if not BANNED_FILE.exists():
            self.skipTest(f"{BANNED_FILE.name} not present (it is deliberately never committed)")
        banned = __import__("json").loads(BANNED_FILE.read_text(encoding="utf-8"))
        self.assertTrue(banned, "banned list is empty")
        for p in self.out.rglob("*.html"):
            if "inbox-tracker" in p.parts:
                continue
            text = p.read_text(encoding="utf-8")
            for index, value in enumerate(banned, start=1):
                if value in text:
                    self.fail(f"{p.relative_to(self.out)} contains private-list entry {index}")

    def test_each_page_is_a_complete_document(self):
        for p in self.pages():
            html = p.read_text(encoding="utf-8")
            parser = Links()
            parser.feed(html)
            rel = p.relative_to(self.out)
            self.assertEqual(parser.h1, 1, f"{rel}: expected exactly one h1")
            self.assertEqual(parser.attrs.get("lang"), "en", rel)
            self.assertEqual(parser.attrs.get("canonical"), self.data["site"]["base_url"], rel)
            self.assertIn("<title>", html)
            self.assertIn('class="skip"', html, f"{rel}: no skip link")
            self.assertIn('id="vp-switch"', html, f"{rel}: no theme switcher")
            self.assertIn('id="theme"', html, f"{rel}: no light/dark toggle")

    def test_index_is_fallback_theme_with_chooser(self):
        html = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn("sessionStorage", html)
        self.assertIn('name="portfolio-theme" content="%s"' % self.data["site"]["fallback_theme"], html)
        self.assertIn("I build backend and platform systems", html)  # real content for crawlers and no-JS

    def test_theme_pages_do_not_redirect(self):
        for t in self.themes:
            html = (self.out / t["id"] / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("location.replace", html, t["id"])

    def test_rotation_weights_in_chooser(self):
        html = (self.out / "index.html").read_text(encoding="utf-8")
        m = re.search(r'var T=(\[.*?\]),F=', html, re.S)
        self.assertIsNotNone(m)
        import json
        T = json.loads(m.group(1))
        self.assertEqual({x["id"] for x in T}, {t["id"] for t in self.themes if t["in_rotation"]})
        self.assertEqual(next(x for x in T if x["id"] == "swiss")["weight"], 0.5)

    def test_internal_links_resolve(self):
        missing = []
        for p in self.pages():
            parser = Links()
            parser.feed(p.read_text(encoding="utf-8"))
            for h in parser.hrefs:
                if re.match(r"^(https?:|mailto:|#|javascript:)", h) or h == "":
                    continue
                path = unquote(urlparse(h).path)
                target = (p.parent / path).resolve()
                if target.is_dir():
                    target = target / "index.html"
                if not target.exists():
                    missing.append(f"{p.relative_to(self.out)} -> {h}")
        if not LIVE.exists():
            self.skipTest("live repo not present, so passthrough files (inbox-tracker, pdf) are not copied")
        self.assertEqual(missing, [])

    def test_committed_build_matches_source(self):
        """The pages served by GitHub Pages must be exactly what the source builds.

        Catches the two classic mistakes: changing data or a theme and forgetting to rebuild,
        and editing a generated page by hand. Fix: run `python site-src/build.py build` and commit the result.
        """
        out_dir = (ROOT / _SITE["output_dir"]).resolve()
        if out_dir == (ROOT / "dist").resolve() or not (out_dir / "index.html").exists():
            self.skipTest("no committed build to compare (output_dir is the local dist folder)")
        stale = []
        for rel in ["index.html"] + [f"{t['id']}/index.html" for t in self.themes]:
            built = (self.out / rel).read_bytes().replace(b"\r\n", b"\n")
            served = (out_dir / rel).read_bytes().replace(b"\r\n", b"\n")
            if built != served:
                stale.append(rel)
        self.assertEqual(stale, [], "these pages differ from a fresh build: run `python site-src/build.py build` and commit")

    def test_inbox_tracker_is_byte_identical_to_live(self):
        if not LIVE.exists():
            self.skipTest("live repo not present")
        for f in (LIVE / "inbox-tracker").rglob("*"):
            if f.is_file():
                out = self.out / "inbox-tracker" / f.relative_to(LIVE / "inbox-tracker")
                self.assertEqual(out.read_bytes(), f.read_bytes(), out.name)

    def test_no_dead_links_in_output(self):
        for p in self.pages():
            parser = Links()
            parser.feed(p.read_text(encoding="utf-8"))
            self.assertNotIn("#", parser.hrefs, f"{p.relative_to(self.out)} has a dead '#' link")

    def test_doc_links_resolve(self):
        """Relative links in the project's markdown documents must point at files that exist."""
        repo_root = ROOT.parent
        docs = [repo_root / "README.md", repo_root / "AGENTS.md", ROOT / "README.md", ROOT / "AGENTS.md"] + list((ROOT / "docs").rglob("*.md"))
        broken = []
        for md in docs:
            if not md.exists():
                continue
            for target in re.findall(r"\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")):
                if re.match(r"^(https?:|mailto:|#)", target):
                    continue
                path = unquote(target.split("#")[0])
                if path and not (md.parent / path).resolve().exists():
                    broken.append(f"{md.relative_to(repo_root)} -> {target}")
        self.assertEqual(broken, [])

    def test_field_usage_doc_is_current(self):
        """docs/FIELD-USAGE.md is generated; it must match what the themes read right now."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("field_usage", ROOT / "scripts" / "field_usage.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        generated = mod.table(self.data, self.themes)
        doc = (ROOT / "docs" / "FIELD-USAGE.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertTrue(generated in doc, "docs/FIELD-USAGE.md is out of date: run `python site-src/scripts/field_usage.py --write`")

    def test_placeholder_links_are_counted(self):
        self.assertEqual(self.report["placeholder_links"], sum(1 for p in self.data["projects"] for l in p["links"] if not l["url"]))


if __name__ == "__main__":
    unittest.main()
