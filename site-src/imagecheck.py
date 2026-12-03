"""Checks for project images (see docs/adr/ADR-002-images.md). Standard library only, so the build still needs just Jinja2.

An image listed in data/projects.json must exist under images/<project-id>/, stay inside the size and dimension budget,
carry no EXIF block, and say what it shows (alt text). Pixels cannot be scanned for private details: the owner reviews
each image by eye before it is committed.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

ALLOWED = {".webp", ".jpg", ".jpeg", ".png", ".svg"}
MAX_BYTES = 200 * 1024
MAX_WIDTH = 1600
NAME = re.compile(r"^images/(?P<project>[a-z0-9-]+)/(?P<file>[a-z0-9][a-z0-9._-]*)$")
WEBP_CHUNKS = (b"VP8 ", b"VP8L", b"VP8X")


class ImageProblem(Exception):
    pass


def _png(raw: bytes) -> tuple[int, int, bool]:
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
        raise ImageProblem("is not a valid PNG")
    width, height = struct.unpack(">II", raw[16:24])
    exif, pos = False, 8
    while pos + 8 <= len(raw):
        length, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        exif = exif or kind == b"eXIf"
        pos += 12 + length
    return width, height, exif


def _jpeg(raw: bytes) -> tuple[int, int, bool]:
    if raw[:2] != b"\xff\xd8":
        raise ImageProblem("is not a valid JPEG")
    exif, pos = False, 2
    while pos + 4 <= len(raw):
        if raw[pos] != 0xFF:
            raise ImageProblem("is not a valid JPEG")
        marker = raw[pos + 1]
        if marker == 0xFF:
            pos += 1
            continue
        length = struct.unpack(">H", raw[pos + 2:pos + 4])[0]
        if marker == 0xE1 and raw[pos + 4:pos + 10] == b"Exif\x00\x00":
            exif = True
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", raw[pos + 5:pos + 9])
            return width, height, exif
        pos += 2 + length
    raise ImageProblem("is not a valid JPEG")


def _webp(raw: bytes) -> tuple[int, int, bool]:
    if raw[:4] != b"RIFF" or raw[8:12] != b"WEBP" or raw[12:16] not in WEBP_CHUNKS:
        raise ImageProblem("is not a valid WebP")
    kind = raw[12:16]
    if kind == b"VP8 ":
        width, height = struct.unpack("<HH", raw[26:30])
        width, height = width & 0x3FFF, height & 0x3FFF
    elif kind == b"VP8L":
        bits = struct.unpack("<I", raw[21:25])[0]
        width, height = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    else:
        width = int.from_bytes(raw[24:27], "little") + 1
        height = int.from_bytes(raw[27:30], "little") + 1
    exif, pos = False, 12
    while pos + 8 <= len(raw):
        tag, size = raw[pos:pos + 4], struct.unpack("<I", raw[pos + 4:pos + 8])[0]
        exif = exif or tag == b"EXIF"
        pos += 8 + size + (size & 1)
    return width, height, exif


def _svg(raw: bytes) -> None:
    text = raw.decode("utf-8", errors="replace").lower()
    if "<svg" not in text:
        raise ImageProblem("is not a valid SVG")
    if "<script" in text or re.search(r"\son\w+\s*=", text) or "javascript:" in text:
        raise ImageProblem("contains script, which an image must never do")
    if re.search(r"(?:href|src)\s*=\s*[\"']\s*(?:https?:)?//", text) or "@import" in text or "url(http" in text:
        raise ImageProblem("loads something from another site")


def inspect(path: Path) -> tuple[int | None, int | None, bool]:
    """(width, height, has_exif) from the file header; width and height are None for an SVG. Raises ImageProblem."""
    raw = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".png":
        return _png(raw)
    if suffix in (".jpg", ".jpeg"):
        return _jpeg(raw)
    if suffix == ".webp":
        return _webp(raw)
    if suffix == ".svg":
        _svg(raw)
        return None, None, False
    raise ImageProblem("has an unsupported type")


def _check_file(who: str, field: str, src: str, image: dict, pid: str, images_dir: Path, seen: set, errs: list[str]) -> None:
    """The file rules for one image path: `src`, or the optional `still` that stands in for it. Both use the listed size."""
    found = NAME.match(src)
    if not found or found["project"] != pid:
        errs.append(f"{who}: {field} must look like images/{pid}/<file name>, got {src!r}")
        return
    if src in seen:
        errs.append(f"{who}: {src} is listed twice")
    seen.add(src)
    path = images_dir.parent / src
    if path.suffix.lower() not in ALLOWED:
        errs.append(f"{who}: {src} must be one of {', '.join(sorted(ALLOWED))}")
        return
    if not path.is_file():
        errs.append(f"{who}: file {src} does not exist")
        return
    if path.stat().st_size > MAX_BYTES:
        errs.append(f"{who}: {src} is {path.stat().st_size // 1024} KB, over the {MAX_BYTES // 1024} KB budget")
    try:
        width, height, exif = inspect(path)
    except ImageProblem as problem:
        errs.append(f"{who}: {src} {problem}")
        return
    if exif:
        errs.append(f"{who}: {src} carries an EXIF block (camera, time, place); strip it")
    for key, real in (("width", width), ("height", height)):
        given = image.get(key)
        if not isinstance(given, int) or given <= 0:
            errs.append(f"{who}: {key} must be a positive whole number")
        elif real is not None and given != real:
            errs.append(f"{who}: {key} says {given} but {src} is {real}")
    if isinstance(image.get("width"), int) and image["width"] > MAX_WIDTH:
        errs.append(f"{who}: wider than {MAX_WIDTH} px")


def check_project_images(project: dict, images_dir: Path) -> list[str]:
    """Problems with one project's `images` list, as readable sentences. `images_dir` is the repository's images/ folder."""
    pid, images, errs = project.get("id", "?"), project.get("images", []), []
    if not isinstance(images, list):
        return [f"project {pid}: images must be a list"]
    seen = set()
    for number, image in enumerate(images, 1):
        who = f"project {pid}: image {number}"
        if not isinstance(image, dict):
            errs.append(f"{who} must be an object with src, alt, width and height")
            continue
        for key in ("src", "alt", "width", "height"):
            if image.get(key) in (None, "", 0):
                errs.append(f"{who}: {key} missing" + (" (alt text is required)" if key == "alt" else ""))
        alt = image.get("alt")
        if alt is not None and (not isinstance(alt, str) or (alt != "" and not alt.strip())):
            errs.append(f"{who}: alt must be text that describes the image")
        if "caption" in image and not isinstance(image["caption"], str):
            errs.append(f"{who}: caption must be text")
        for field in ("src", "still"):
            if field == "still" and "still" not in image:
                continue
            _check_file(who, field, str(image.get(field) or ""), image, pid, images_dir, seen, errs)
    return errs


def orphans(projects: list[dict], images_dir: Path) -> list[str]:
    """Files under images/ that no project lists (they would be published for nothing)."""
    if not images_dir.is_dir():
        return []
    listed = {i.get(k) for p in projects for i in p.get("images", []) if isinstance(i, dict) for k in ("src", "still")}
    root = images_dir.parent
    return sorted(f.relative_to(root).as_posix() for f in images_dir.rglob("*")
                  if f.is_file() and f.relative_to(root).as_posix() not in listed)
