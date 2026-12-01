"""Report which data fields each theme actually reads.

Renders every theme with the data wrapped in objects that record each key access, then prints a table.
Use it before renaming or removing a data field, or to see what a new theme could use.

  python site-src/scripts/field_usage.py            print the table
  python site-src/scripts/field_usage.py --write    also write site-src/docs/FIELD-USAGE.md
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402


class Log(set):
    pass


def wrap(value, path: str, log: Log):
    if isinstance(value, dict) and not isinstance(value, TDict):
        return TDict(value, path, log)
    if isinstance(value, list) and not isinstance(value, TList):
        return TList(value, path, log)
    return value


class TDict(dict):
    def __init__(self, data, path, log):
        super().__init__(data)
        self._path, self._log = path, log

    def __getitem__(self, key):
        value = super().__getitem__(key)
        p = f"{self._path}.{key}"
        self._log.add(p)
        return wrap(value, p, self._log)

    def get(self, key, default=None):
        return self[key] if key in self else default


class TList(list):
    def __init__(self, data, path, log):
        super().__init__(data)
        self._path, self._log = path, log
        self._item = path + "[]"

    def __getitem__(self, i):
        v = super().__getitem__(i)
        if isinstance(i, slice):
            return TList(v, self._path, self._log)
        return wrap(v, self._item, self._log)

    def __iter__(self):
        for v in super().__iter__():
            yield wrap(v, self._item, self._log)


def leaf_paths(value, path: str, out: set):
    if isinstance(value, dict):
        for k, v in value.items():
            leaf_paths(v, f"{path}.{k}", out)
    elif isinstance(value, list):
        if value and isinstance(value[0], (dict, list)):
            for v in value:
                leaf_paths(v, path + "[]", out)
        else:
            out.add(path)
    else:
        out.add(path)


def collect(data, themes):
    all_paths: set[str] = set()
    for name in ("profile", "projects", "facts", "history", "notes", "credentials"):
        base = name + ("[]" if isinstance(data[name], list) else "")
        leaf_paths(data[name], name if not isinstance(data[name], list) else name, all_paths)
    # normalise: list-of-dict datasets use name[] .field
    used: dict[str, set[str]] = {}
    for t in themes:
        log = Log()
        ctx = build.context(data, themes, t, False)
        plain_facts = ctx["facts"]
        for name in ("profile", "history", "notes", "credentials"):
            ctx[name] = wrap(ctx[name], name, log)
        ctx["projects"] = wrap(ctx["projects"], "projects", log)
        ctx["featured"] = wrap(ctx["featured"], "projects[]", log)
        ctx["others"] = wrap(ctx["others"], "projects", log)
        ctx["facts"] = wrap(plain_facts, "facts", log)
        ctx["facts_for"] = lambda pid, f=plain_facts, lg=log: TList([x for x in f if x["project"] == pid], "facts", lg)
        env = build.make_env(t["_dir"])
        env.get_template("layout.html").render(**ctx)
        used[t["id"]] = set(log)
    return all_paths, used


# Fields read by build.py itself (validation, filters, the context), not by templates.
BUILD_READS = (
    "profile.name", "profile.role", "profile.lead", "profile.headline_lead", "profile.headline_em",
    "profile.links", "profile.focus", "profile.about",
    "projects[].id", "projects[].title", "projects[].status", "projects[].summary", "projects[].body",
    "projects[].tags", "projects[].links", "projects[].kind", "projects[].year", "projects[].featured",
    "facts[].id", "facts[].project", "facts[].value", "facts[].label", "facts[].as_of", "facts[].source",
)


def build_reads(path: str) -> bool:
    return any(path == r or path.startswith(r + ".") or path.startswith(r + "[]") for r in BUILD_READS)


def table(data, themes) -> str:
    all_paths, used = collect(data, themes)
    ids = [t["id"] for t in themes if t["in_rotation"]]
    rows = []
    for p in sorted(all_paths):
        marks = ["x" if (p in used[i]) else "" for i in ids]
        rows.append((p, build_reads(p), marks))
    head = "| Field | build | " + " | ".join(ids) + " |\n|---|---|" + "---|" * len(ids) + "\n"
    body = "\n".join(
        f"| `{p}` | {'x' if b else '-'} | " + " | ".join(m or "-" for m in marks) + " |" for p, b, marks in rows
    )
    unused = [p for p, b, m in rows if not b and not any(m)]
    out = head + body + "\n"
    out += "\nFields nothing reads (kept for future themes): " + (", ".join(f"`{u}`" for u in unused) if unused else "none") + "\n"
    return out


def main() -> int:
    data = build.load_data()
    themes = [t for t in build.load_themes()]
    text = table(data, themes)
    print(text)
    if "--write" in sys.argv:
        out = ROOT / "docs" / "FIELD-USAGE.md"
        out.write_text(
            "# Field usage by theme\n\n"
            f"Generated by `site-src/scripts/field_usage.py` on {dt.date.today().isoformat()}. Do not edit by hand; rerun the script.\n\n"
            "`x` means the theme's templates read that field when rendering the current data; `-` means it does not.\n"
            "The `build` column marks fields that `build.py` itself reads (validation, filters, the page context).\n"
            "List items are written `name[]`. Reads depend on the current data: a list that is empty now (for example a project with no links) shows no reads for its item fields.\n\n"
            + text,
            encoding="utf-8",
            newline="\n",
        )
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
