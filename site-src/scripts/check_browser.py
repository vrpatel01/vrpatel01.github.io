"""Browser checks for the built site (needs Playwright + Chromium). Run from site/:  python scripts/check_browser.py [--visits N]

1. Every theme page at 390, 820 and 1440 px: no horizontal overflow, no console errors, one h1.
2. Random landing over real HTTP: many fresh visitors, every theme in rotation appears, weights roughly respected.
3. Session stickiness, ?theme= override, shuffle button, and the no-JavaScript fallback.
Exit code 1 if anything fails.
"""
from __future__ import annotations

import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

failures: list[str] = []


def check(cond: bool, msg: str):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def serve(directory: Path):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass

    handler = functools.partial(Quiet, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def nofonts(ctx):
    """Landing logic does not depend on web fonts; blocking them keeps these phases fast."""
    ctx.route("**/fonts.g*/**", lambda r: r.abort())
    return ctx


def theme_of(page) -> str:
    return page.evaluate("document.querySelector('meta[name=portfolio-theme]').content")


def main() -> int:
    visits = int(sys.argv[sys.argv.index("--visits") + 1]) if "--visits" in sys.argv else 60
    report = build.build()
    themes = report["themes"]
    rotation = report["rotation"]
    srv = serve(Path(report["out"]))
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as p:
        b = p.chromium.launch()

        # 1. layout per theme
        for t in themes:
            for w in (390, 820, 1440):
                pg = b.new_page(viewport={"width": w, "height": 900})
                errs = []
                pg.on("console", lambda m, e=errs: e.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda x, e=errs: e.append(str(x)))
                pg.goto(f"{base}/{t}/", wait_until="networkidle")
                pg.wait_for_timeout(250)
                sw = pg.evaluate("document.documentElement.scrollWidth")
                h1 = pg.evaluate("document.querySelectorAll('h1').length")
                check(sw <= w + 1 and not errs and h1 == 1, f"{t} @{w}: scrollWidth {sw}, console errors {len(errs)}, h1 {h1}")
                pg.close()

        # 2. random landing
        counts: dict[str, int] = {}
        for _ in range(visits):
            ctx = nofonts(b.new_context())
            pg = ctx.new_page()
            pg.goto(f"{base}/", wait_until="load")
            pg.wait_for_function("document.querySelector('meta[name=portfolio-theme]')")
            pg.wait_for_timeout(120)
            tname = theme_of(pg)
            counts[tname] = counts.get(tname, 0) + 1
            ctx.close()
        print("landing counts:", dict(sorted(counts.items())))
        check(set(counts) <= set(rotation), "landing only ever picks a theme in rotation")
        check(set(counts) == set(rotation), f"every theme in rotation appeared in {visits} visits")
        if "swiss" in counts and visits >= 40:
            others = [v for k, v in counts.items() if k != "swiss"]
            check(counts["swiss"] <= max(others), "swiss (weight 0.5) is not the most common")

        # 3. stickiness, override, shuffle
        ctx = nofonts(b.new_context())
        pg = ctx.new_page()
        pg.goto(f"{base}/", wait_until="load")
        pg.wait_for_timeout(300)
        first = theme_of(pg)
        stuck = True
        for _ in range(5):
            pg.goto(f"{base}/", wait_until="load")
            pg.wait_for_timeout(250)
            stuck &= theme_of(pg) == first
        check(stuck, f"same visitor keeps their theme across reloads ({first})")
        pg.goto(f"{base}/?theme=repo", wait_until="load")
        pg.wait_for_timeout(300)
        check(theme_of(pg) == "repo", "?theme=repo forces the repo theme")
        pg.goto(f"{base}/repo/", wait_until="load")
        pg.click("#vp-switch summary")
        before = theme_of(pg)
        with pg.expect_navigation():
            pg.click("#vp-shuffle")
        check(theme_of(pg) != before, "shuffle moves to a different theme")
        pg.goto(f"{base}/", wait_until="load")
        pg.wait_for_timeout(300)
        check(theme_of(pg) == pg.evaluate("sessionStorage.getItem('vp-theme')"), "landing respects the stored choice after shuffle")
        ctx.close()

        # no-JS fallback
        ctx = nofonts(b.new_context(java_script_enabled=False))
        pg = ctx.new_page()
        pg.goto(f"{base}/", wait_until="load")
        check(theme_of_nojs(pg) == "editorial" and "I build backend and platform systems" in pg.content(), "no-JavaScript visitors get the full fallback theme at /")
        links = pg.query_selector_all("#vp-switch a")
        check(len(links) == len(rotation), "no-JS theme switcher still lists every theme as plain links")
        ctx.close()
        b.close()
    srv.shutdown()
    print("\n%d failure(s)" % len(failures))
    return 1 if failures else 0


def theme_of_nojs(page) -> str:
    return page.get_attribute("meta[name=portfolio-theme]", "content")


if __name__ == "__main__":
    sys.exit(main())
