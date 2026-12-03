#!/usr/bin/env python3
"""Static site builder: data/*.json + themes/<name>/ -> dist/.

Usage:
  python build.py build                 build everything into dist/
  python build.py new-theme <name>      scaffold themes/<name>/ from themes/_template/
  python build.py serve [port]          build, then serve dist/ on localhost
  python build.py themes                list themes and whether they are in rotation

Every theme renders the same data. A theme is a folder holding:
  theme.json      id, label, fonts_href, default_mode, in_rotation, weight, inspiration, license
  theme.css       all styling (inlined into the page)
  layout.html     page composition (extends base.html)
  components.html Jinja macros: hero, featured, projects, history, notes, credentials, contact
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, pass_context

import imagecheck

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
THEMES = ROOT / "themes"
SHARED = THEMES / "_shared"
DIST = ROOT / "dist"
IMAGES = ROOT.parent / "images"  # project images live at the repository root (ADR-002)

RESERVED_IDS = {"inbox-tracker", "pdf", "site-src", "assets", "images", "docs", "dist", "tests", "themes", "data", "scripts"}
REQUIRED_MACROS = ["hero", "featured", "projects", "history", "notes", "credentials", "contact"]
THEME_KEYS = {"id", "label", "description", "fonts_href", "default_mode", "in_rotation", "weight", "inspiration", "license"}
STATUS = {"active": "Active", "in_progress": "In progress"}
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")  # YYYY-MM, used by the Dashboard timeline


def load_json(name: str):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def load_data() -> dict:
    d = {n: load_json(n) for n in ("profile", "projects", "facts", "history", "notes", "credentials", "site")}
    return d


def load_themes() -> list[dict]:
    out = []
    for p in sorted(THEMES.iterdir()):
        if not p.is_dir() or p.name.startswith("_"):
            continue
        meta = json.loads((p / "theme.json").read_text(encoding="utf-8"))
        meta["_dir"] = p
        out.append(meta)
    return out


def make_env(theme_dir: Path) -> Environment:
    env = Environment(
        loader=FileSystemLoader([str(theme_dir), str(SHARED)]),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )

    @pass_context
    def href(ctx, url):
        """Resolve a data link: None -> '#', absolute stays, site-relative gets the root prefix."""
        if not url:
            return "#"
        if re.match(r"^(https?:|mailto:|#)", url):
            return url
        return ctx.get("root", "") + url

    env.filters["href"] = href
    env.filters["status"] = lambda s: STATUS[s]
    return env


def context(data: dict, themes: list[dict], theme: dict, is_index: bool) -> dict:
    projects = data["projects"]
    facts = data["facts"]
    rotation = [t for t in themes if t["in_rotation"]]
    css = (theme["_dir"] / "theme.css").read_text(encoding="utf-8")
    chooser = (SHARED / "chooser.js").read_text(encoding="utf-8")
    chooser = (
        chooser.replace("__ROTATION__", json.dumps([{"id": t["id"], "weight": t["weight"]} for t in rotation]))
        .replace("__FALLBACK__", json.dumps(data["site"]["fallback_theme"]))
        .replace("__KEY__", json.dumps(data["site"]["session_key"]))
    )
    # Links without a URL are dropped from what themes see, so no theme can render a dead link.
    # Every project also gets an `images` list (possibly empty), so a theme can always read p.images.
    projects = [{**p, "links": [l for l in p["links"] if l["url"]], "images": p.get("images", [])} for p in projects]
    return {
        "profile": data["profile"],
        "site": data["site"],
        "projects": projects,
        "featured": next(p for p in projects if p["featured"]),
        "others": [p for p in projects if not p["featured"]],
        "facts": facts,
        "facts_for": lambda pid: [f for f in facts if f["project"] == pid],
        "history": data["history"],
        "notes": data["notes"],
        "credentials": data["credentials"],
        "themes": rotation,
        "theme_ids": [t["id"] for t in rotation],
        "theme": theme,
        "root": "" if is_index else "../",
        "is_index": is_index,
        "css": css,
        "chooser_js": chooser,
    }


def render(data: dict, themes: list[dict], theme: dict, is_index: bool) -> str:
    env = make_env(theme["_dir"])
    return env.get_template("layout.html").render(**context(data, themes, theme, is_index))


def validate_data(data: dict, images_dir: Path | None = None) -> list[str]:
    errs = []
    images_dir = IMAGES if images_dir is None else images_dir
    prof = data["profile"]
    for k in ("name", "role", "lead", "headline_lead", "headline_em", "links", "focus", "about"):
        if k not in prof:
            errs.append(f"profile.{k} missing")
    ids = set()
    for p in data["projects"]:
        for k in ("id", "title", "status", "summary", "body", "tags", "links", "kind", "year", "featured"):
            if k not in p:
                errs.append(f"project {p.get('id', '?')}: {k} missing")
        if p.get("status") not in STATUS:
            errs.append(f"project {p.get('id')}: unknown status {p.get('status')!r}")
        if len(p.get("summary", "")) > 160:
            errs.append(f"project {p.get('id')}: summary over 160 chars (Bento needs short text)")
        if p.get("id") in ids:
            errs.append(f"duplicate project id {p.get('id')}")
        ids.add(p.get("id"))
        errs += imagecheck.check_project_images(p, images_dir)
    if sum(1 for p in data["projects"] if p.get("featured")) != 1:
        errs.append("exactly one project must be featured")
    for p in data["projects"]:
        for k in ("start", "end"):
            if k in p and not MONTH.match(str(p[k])):
                errs.append(f"project {p.get('id')}: {k} must be YYYY-MM, got {p[k]!r}")
        for r in p.get("related", []):
            if r not in ids or r == p.get("id"):
                errs.append(f"project {p.get('id')}: related {r!r} is not another project id")
    for h in data["history"]:
        for k in ("start", "end"):
            if not MONTH.match(str(h.get(k, ""))):
                errs.append(f"history {h.get('id', '?')}: {k} must be YYYY-MM, got {h.get(k)!r}")
    for c in data["credentials"]:
        if not MONTH.match(str(c.get("date", ""))):
            errs.append(f"credential {c.get('title', '?')}: date must be YYYY-MM, got {c.get('date')!r}")
    for n in data["notes"]:
        if n.get("project") not in ids:
            errs.append(f"note {n.get('id', '?')}: project {n.get('project')!r} is not a project id")
    for f in data["facts"]:
        try:
            dt.date.fromisoformat(str(f.get("as_of", "")))
        except ValueError:
            errs.append(f"fact {f.get('id', '?')}: as_of must be an ISO date (YYYY-MM-DD), got {f.get('as_of')!r}")
        for k in ("id", "project", "value", "label", "as_of", "source"):
            if not f.get(k):
                errs.append(f"fact {f.get('id', '?')}: {k} missing (every number needs a date and a source)")
        if f.get("project") not in ids:
            errs.append(f"fact {f.get('id')}: unknown project {f.get('project')!r}")
    return errs


def validate_theme(theme: dict) -> list[str]:
    errs = []
    missing = THEME_KEYS - theme.keys()
    if missing:
        errs.append(f"theme {theme.get('id')}: theme.json missing {sorted(missing)}")
    for f in ("theme.css", "layout.html", "components.html"):
        if not (theme["_dir"] / f).exists():
            errs.append(f"theme {theme['id']}: {f} missing")
    comp = theme["_dir"] / "components.html"
    if comp.exists():
        text = comp.read_text(encoding="utf-8")
        for m in REQUIRED_MACROS:
            if not re.search(r"{%-?\s*macro\s+" + m + r"\(", text):
                errs.append(f"theme {theme['id']}: components.html is missing macro {m}()")
    if theme.get("id") in RESERVED_IDS:
        errs.append(f"theme id {theme.get('id')!r} is reserved (it would overwrite a site folder)")
    if theme.get("default_mode") not in ("light", "dark"):
        errs.append(f"theme {theme['id']}: default_mode must be light or dark")
    return errs


def passthrough(site: dict, out: Path) -> list[str]:
    notes = []
    src = (ROOT / site["passthrough_from"]).resolve()
    if src == out.resolve():
        return notes  # building in place: these folders are already where they belong
    for name in site["passthrough"]:
        s = src / name
        if s.exists():
            shutil.copytree(s, out / name, dirs_exist_ok=True)
        else:
            notes.append(f"passthrough {name!r} not found at {s}")
    return notes


def copy_images(out: Path) -> None:
    """Put images/ next to the pages. Building into the repository root needs no copy: the folder is already there."""
    if IMAGES.is_dir() and (out / "images").resolve() != IMAGES.resolve():
        shutil.copytree(IMAGES, out / "images", dirs_exist_ok=True)


def build(out: Path | None = None) -> dict:
    data = load_data()
    if out is None:
        out = (ROOT / data["site"].get("output_dir", "dist")).resolve()
    themes = load_themes()
    errs = validate_data(data)
    for t in themes:
        errs += validate_theme(t)
    if errs:
        raise SystemExit("Build refused:\n  " + "\n  ".join(errs))
    fallback = data["site"]["fallback_theme"]
    by_id = {t["id"]: t for t in themes}
    if fallback not in by_id or not by_id[fallback]["in_rotation"]:
        raise SystemExit(f"fallback_theme {fallback!r} must exist and be in rotation")
    out.mkdir(parents=True, exist_ok=True)
    if out == DIST.resolve():
        shutil.rmtree(out)
        out.mkdir(parents=True)
    else:
        # Building into a live folder (the repo root): remove only what a build generates, never anything else.
        for name in [t["id"] for t in themes] + ["index.html", ".nojekyll"]:
            target = out / name
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
    for t in themes:
        d = out / t["id"]
        d.mkdir()
        (d / "index.html").write_text(render(data, themes, t, False), encoding="utf-8", newline="\n")
    (out / "index.html").write_text(render(data, themes, by_id[fallback], True), encoding="utf-8", newline="\n")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    copy_images(out)
    notes = passthrough(data["site"], out)
    todo = sum(1 for p in data["projects"] for l in p["links"] if not l["url"])
    return {"themes": [t["id"] for t in themes], "rotation": [t["id"] for t in themes if t["in_rotation"]],
            "placeholder_links": todo, "notes": notes, "out": str(out)}


def new_theme(name: str) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", name):
        raise SystemExit("theme name: lowercase letters, digits, hyphens")
    dest = THEMES / name
    if dest.exists():
        raise SystemExit(f"themes/{name} already exists")
    shutil.copytree(THEMES / "_template", dest)
    meta = json.loads((dest / "theme.json").read_text(encoding="utf-8"))
    meta.update({"id": name, "label": name.replace("-", " ").title(), "in_rotation": False})
    (dest / "theme.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Created themes/{name}/ (in_rotation is false until you switch it on).")
    print("Next: edit theme.css, layout.html, components.html, then `python build.py build` and `python -m unittest discover -s tests`.")


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "build"
    if cmd == "build":
        r = build()
        print(f"Built {len(r['themes'])} themes ({', '.join(r['themes'])}) -> {r['out']}")
        print(f"In rotation: {', '.join(r['rotation'])}")
        if r["placeholder_links"]:
            print(f"Note: {r['placeholder_links']} links have no URL yet and are left out of every page.")
        for n in r["notes"]:
            print("Note:", n)
        return 0
    if cmd == "new-theme" and len(argv) > 2:
        new_theme(argv[2])
        return 0
    if cmd == "themes":
        for t in load_themes():
            print(f"{t['id']:<14} rotation={t['in_rotation']!s:<5} weight={t['weight']} mode={t['default_mode']}  {t['label']}")
        return 0
    if cmd == "serve":
        import functools
        import http.server
        port = int(argv[2]) if len(argv) > 2 else 8000
        out = build()["out"]
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=out)
        print(f"Serving {out} at http://localhost:{port}/")
        http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
