"""Project images (ADR-002): the data rules, the file checks and the shared figure component.

Offline and fast. The image files here are tiny and made by hand, so the tests need no imaging library.
"""
from __future__ import annotations

import copy
import re
import shutil
import struct
import tempfile
import unittest
import zlib
from html.parser import HTMLParser
from pathlib import Path

import build
import imagecheck

ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parent


def png(width: int, height: int, exif: bool = False, extra: int = 0) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    if exif:
        out += chunk(b"eXIf", b"MM\x00*")
    return out + chunk(b"IDAT", zlib.compress(b"\0" * 4) + bytes(extra)) + chunk(b"IEND", b"")


def jpeg(width: int, height: int, exif: bool = False) -> bytes:
    out = b"\xff\xd8"
    if exif:
        body = b"Exif\x00\x00MM\x00*"
        out += b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body
    sof = struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00"
    return out + b"\xff\xc0" + struct.pack(">H", len(sof) + 2) + sof + b"\xff\xd9"


def webp_lossless(width: int, height: int) -> bytes:
    bits = (width - 1) | ((height - 1) << 14)
    body = b"\x2f" + struct.pack("<I", bits) + b"\0\0\0\0"
    return b"RIFF" + struct.pack("<I", 4 + 8 + len(body)) + b"WEBP" + b"VP8L" + struct.pack("<I", len(body)) + body


class ImageRules(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.images = self.tmp / "images"
        (self.images / "demo").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def project(self, **image):
        base = {"src": "images/demo/shot.png", "alt": "A screen of the demo", "width": 40, "height": 30}
        return {"id": "demo", "images": [{**base, **image}]}

    def problems(self, **image):
        return imagecheck.check_project_images(self.project(**image), self.images)

    def put(self, name: str, content: bytes):
        (self.images / "demo" / name).write_bytes(content)

    def test_a_good_image_passes(self):
        self.put("shot.png", png(40, 30))
        self.assertEqual(self.problems(), [])

    def test_a_project_without_images_needs_nothing(self):
        self.assertEqual(imagecheck.check_project_images({"id": "demo"}, self.images), [])

    def test_dimensions_are_read_from_each_format(self):
        self.put("a.png", png(40, 30))
        self.put("b.jpg", jpeg(64, 48))
        self.put("c.webp", webp_lossless(120, 80))
        self.assertEqual(imagecheck.inspect(self.images / "demo" / "a.png")[:2], (40, 30))
        self.assertEqual(imagecheck.inspect(self.images / "demo" / "b.jpg")[:2], (64, 48))
        self.assertEqual(imagecheck.inspect(self.images / "demo" / "c.webp")[:2], (120, 80))

    def test_alt_text_is_required(self):
        self.put("shot.png", png(40, 30))
        self.assertTrue(any("alt text is required" in e for e in self.problems(alt="")))
        self.assertTrue(any("alt" in e for e in self.problems(alt="   ")))

    def test_width_and_height_must_match_the_file(self):
        self.put("shot.png", png(40, 30))
        self.assertTrue(any("width says 99 but images/demo/shot.png is 40" in e for e in self.problems(width=99)))
        self.assertTrue(any("height says 5 but images/demo/shot.png is 30" in e for e in self.problems(height=5)))

    def test_a_missing_file_is_reported(self):
        self.assertTrue(any("does not exist" in e for e in self.problems()))

    def test_the_path_must_be_inside_the_projects_own_folder(self):
        self.assertTrue(any("src must look like" in e for e in self.problems(src="images/other/shot.png")))
        self.assertTrue(any("src must look like" in e for e in self.problems(src="../secret.png")))
        self.assertTrue(any("src must look like" in e for e in self.problems(src="https://example.org/a.png")))

    def test_only_web_image_types_are_allowed(self):
        self.put("shot.gif", b"GIF89a")
        self.assertTrue(any("must be one of" in e for e in self.problems(src="images/demo/shot.gif")))

    def test_the_size_budget_is_enforced(self):
        self.put("shot.png", png(40, 30, extra=imagecheck.MAX_BYTES))
        self.assertTrue(any("over the 200 KB budget" in e for e in self.problems()))

    def test_images_wider_than_the_budget_are_refused(self):
        self.put("shot.png", png(1700, 30))
        self.assertTrue(any("wider than 1600" in e for e in self.problems(width=1700, height=30)))

    def test_exif_blocks_are_refused(self):
        self.put("shot.png", png(40, 30, exif=True))
        self.put("shot.jpg", jpeg(40, 30, exif=True))
        self.assertTrue(any("EXIF" in e for e in self.problems()))
        self.assertTrue(any("EXIF" in e for e in self.problems(src="images/demo/shot.jpg")))

    def test_a_renamed_file_is_not_trusted(self):
        self.put("shot.png", b"%PDF-1.4 not an image")
        self.assertTrue(any("not a valid PNG" in e for e in self.problems()))

    def test_an_svg_must_not_run_code_or_load_from_another_site(self):
        self.put("good.svg", b'<svg xmlns="http://www.w3.org/2000/svg" width="4" height="3"><rect width="4" height="3"/></svg>')
        self.put("script.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
        self.put("remote.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.org/x.png"/></svg>')
        self.assertEqual(self.problems(src="images/demo/good.svg", width=4, height=3), [])
        self.assertTrue(any("script" in e for e in self.problems(src="images/demo/script.svg")))
        self.assertTrue(any("another site" in e for e in self.problems(src="images/demo/remote.svg")))

    def test_a_still_is_checked_like_the_image_it_stands_in_for(self):
        self.put("shot.png", png(40, 30))
        self.put("still.png", png(40, 30))
        self.assertEqual(self.problems(still="images/demo/still.png"), [])
        self.assertTrue(any("does not exist" in e for e in self.problems(still="images/demo/gone.png")))
        self.put("small.png", png(20, 15))
        self.assertTrue(any("width says 40 but images/demo/small.png is 20" in e for e in self.problems(still="images/demo/small.png")))
        self.assertTrue(any("still must look like" in e for e in self.problems(still="images/other/still.png")))

    def test_a_still_is_not_an_orphan(self):
        self.put("shot.png", png(40, 30))
        self.put("still.png", png(40, 30))
        project = self.project(still="images/demo/still.png")
        self.assertEqual(imagecheck.orphans([project], self.images), [])

    def test_unlisted_files_are_reported_as_orphans(self):
        self.put("shot.png", png(40, 30))
        self.put("stray.png", png(40, 30))
        self.assertEqual(imagecheck.orphans([self.project()], self.images), ["images/demo/stray.png"])

    def test_the_build_refuses_bad_image_data(self):
        data = build.load_data()
        data["projects"][1] = {**data["projects"][1], "images": [{"src": "images/%s/x.png" % data["projects"][1]["id"], "alt": "", "width": 1, "height": 1}]}
        errors = build.validate_data(data, images_dir=self.images)
        self.assertTrue(any("alt" in e for e in errors) and any("does not exist" in e for e in errors))


class Imgs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.found.append(dict(attrs))


class FigureAndBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "dist"
        build.build(cls.out)
        cls.data = build.load_data()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def pages(self):
        return [self.out / "index.html"] + [self.out / th["id"] / "index.html" for th in build.load_themes()]

    def test_every_listed_image_exists_and_nothing_is_unlisted(self):
        self.assertEqual(imagecheck.orphans(self.data["projects"], REPO / "images"), [])
        self.assertEqual(build.validate_data(self.data), [])

    def test_every_image_in_every_page_has_alt_size_and_a_local_source(self):
        for page in self.pages():
            parser = Imgs()
            parser.feed(page.read_text(encoding="utf-8"))
            for img in parser.found:
                where = f"{page.relative_to(self.out)} {img.get('src')}"
                self.assertTrue(img.get("alt", "").strip(), where + ": alt missing")
                self.assertTrue(img.get("width") and img.get("height"), where + ": width/height missing")
                self.assertNotRegex(img.get("src", ""), r"^(https?:)?//", where + ": remote image")
                self.assertEqual(img.get("loading"), "lazy", where)
                self.assertTrue((page.parent / img["src"]).resolve().is_file(), where + ": file not in the build")
            for source in re.findall(r'<source[^>]*srcset="([^"]+)"', page.read_text(encoding="utf-8")):
                self.assertNotRegex(source, r"^(https?:)?//", f"{page.name}: remote still")
                self.assertTrue((page.parent / source).resolve().is_file(), f"{page.relative_to(self.out)} {source}: still not in the build")

    def test_listed_images_are_copied_next_to_the_pages(self):
        for project in self.data["projects"]:
            for image in project.get("images", []):
                self.assertTrue((self.out / image["src"]).is_file(), image["src"])

    def test_the_shared_figure_renders_size_alt_and_caption(self):
        env = build.make_env(build.THEMES / "bento")
        macro = env.from_string('{% from "figure.html" import figure %}{{ figure(i, "../") }}|{{ figure(i, "", false) }}')
        html = macro.render(i={"src": "images/demo/a.webp", "alt": "Alt <text>", "caption": "Cap", "width": 10, "height": 5})
        first, second = html.split("|")
        self.assertIn('src="../images/demo/a.webp"', first)
        self.assertIn('width="10" height="5" loading="lazy" decoding="async"', first)
        self.assertIn("Alt &lt;text&gt;", first)
        self.assertIn("<figcaption>Cap</figcaption>", first)
        self.assertNotIn("figcaption", second)

    def test_an_image_with_a_still_is_wrapped_for_people_who_prefer_reduced_motion(self):
        env = build.make_env(build.THEMES / "bento")
        macro = env.from_string('{% from "figure.html" import figure %}{{ figure(i, "../") }}')
        image = {"src": "images/demo/a.webp", "still": "images/demo/a-still.webp", "alt": "x", "width": 10, "height": 5}
        html = macro.render(i=image)
        self.assertIn('<source media="(prefers-reduced-motion: reduce)" srcset="../images/demo/a-still.webp">', html)
        self.assertIn('<img src="../images/demo/a.webp"', html)
        plain = macro.render(i={k: v for k, v in image.items() if k != "still"})
        self.assertNotIn("picture", plain)

    def test_every_project_gets_an_images_list_even_without_images(self):
        ctx = build.context(self.data, build.load_themes(), build.load_themes()[0], True)
        self.assertTrue(all(isinstance(p["images"], list) for p in ctx["projects"]))


if __name__ == "__main__":
    unittest.main()
