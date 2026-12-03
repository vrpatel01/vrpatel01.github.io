"""Check theme layouts and visitor journeys in Chromium. See --help for optional probes."""
from __future__ import annotations

import argparse
import functools
import http.server
import sys
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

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


def check_controls(pg, theme):
    audit = (Path(__file__).with_name("appearance_audit.js")).read_text(encoding="utf-8")
    def report_appearance():
        metrics = pg.evaluate(audit)
        mode = pg.locator("html").get_attribute("data-theme")
        print(f"INFO {theme} @390/{mode}: low-contrast samples {metrics['lowContrast']}/{metrics['compared']}, "
              f"controls below 44px {metrics['smallTargets']}")

    report_appearance()
    switch = pg.locator("#vp-switch")
    trigger = switch.locator("summary")
    trigger.focus()
    trigger.press("Enter")
    panel = switch.locator(".vp-panel")
    fits = panel.evaluate("el => { const r=el.getBoundingClientRect(); return r.left>=0 && r.right<=innerWidth }")
    check(panel.is_visible() and fits, f"{theme}: keyboard opens the menu within the viewport")
    controls = pg.locator("#theme, #vp-switch summary, #vp-switch a, #vp-switch button:not([hidden])")
    ample = controls.evaluate_all("els => els.every(el => {const r=el.getBoundingClientRect(); return r.width>=44 && r.height>=44})")
    check(ample, f"{theme}: appearance controls have 44px hit areas")
    pg.keyboard.press("Tab")
    pg.keyboard.press("Escape")
    check(not panel.is_visible() and trigger.evaluate("el => el === document.activeElement"),
          f"{theme}: Escape closes the menu and restores focus")
    trigger.click()
    pg.mouse.click(1, pg.viewport_size["height"] - 1)
    check(not panel.is_visible(), f"{theme}: outside click closes the menu")
    mode = pg.locator("html").get_attribute("data-theme")
    pg.locator("#theme").click()
    pg.reload(wait_until="domcontentloaded")
    check(pg.locator("html").get_attribute("data-theme") == ("light" if mode == "dark" else "dark"),
          f"{theme}: colour mode survives reload")
    report_appearance()


def check_details(pg, theme):
    """The project details card: opens from a visitor's click, fits the screen, closes on Escape and returns focus."""
    trigger = pg.locator('[data-project="resume-workshop"]:visible').first
    trigger.scroll_into_view_if_needed()
    before = pg.url
    trigger.click()
    card = pg.locator("dialog#pd-resume-workshop")
    pg.wait_for_timeout(150)
    check(card.evaluate("el => el.open") and pg.url == before, f"{theme}: clicking a project opens its details card without leaving the page")
    fits = card.evaluate("el => { const r=el.getBoundingClientRect(); return r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight }")
    check(fits, f"{theme}: the details card fits inside the viewport")
    link = card.locator("a.pd-main")
    check(link.is_visible() and (link.get_attribute("href") or "").startswith("https://github.com/"),
          f"{theme}: the details card shows the repository link without scrolling")
    pg.keyboard.press("Escape")
    check(not card.evaluate("el => el.open"), f"{theme}: Escape closes the details card")
    check(pg.evaluate("document.activeElement.hasAttribute('data-project')"), f"{theme}: focus returns to the project after closing")
    trigger.click()
    pg.mouse.click(2, 2)
    check(not card.evaluate("el => el.open"), f"{theme}: clicking outside closes the details card")


def weighted_landings(browser, base):
    rotation = [t for t in build.load_themes() if t["in_rotation"]]
    total = sum(t["weight"] for t in rotation)
    start = 0
    for theme in rotation:
        # Exercise both ends of each interval, just inside the floating-point boundaries.
        for fraction in (0.001, 0.999):
            draw = (start + fraction * theme["weight"]) / total
            ctx = nofonts(browser.new_context())
            ctx.add_init_script(f"Math.random = () => {draw!r}")
            pg = ctx.new_page()
            pg.goto(f"{base}/", wait_until="networkidle")
            actual = theme_of(pg)
            check(actual == theme["id"], f"weighted landing at {draw:.6f}: expected {theme['id']}, got {actual}")
            ctx.close()
        start += theme["weight"]


def stress_projects(total: int) -> None:
    """Make the build see `total` projects: the real ones plus copies (with the real project's images), with dates running
    into 2027 and 2028 and some long titles. Only this process is affected; nothing on disk changes."""
    import copy

    import imagecheck

    real = build.load_data

    def stressed():
        data = real()
        projects = data["projects"]
        originals = [p for p in projects if not p["featured"]]
        extra, k = [], 0
        while len(projects) + len(extra) < total:
            k += 1
            src = originals[k % len(originals)]
            clone = copy.deepcopy(src)
            clone.update({"id": f"{src['id']}-sample-{k}", "related": [], "start": f"{2026 + k % 3}-0{1 + k % 9}", "end": f"{2027 + k % 2}-1{k % 3}"})
            clone["title"] = src["title"] + (" with a deliberately long project name to test wrapping" if k % 4 == 0 else f" {k}")
            extra.append(clone)
        data["projects"] = projects + extra
        return data

    build.load_data = stressed
    imagecheck.check_project_images = lambda project, images_dir: []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visits", type=int, default=0, metavar="N",
                        help="also sample N unmodified fresh visits; counts are informational")
    parser.add_argument("--require-scrollbars", action="store_true",
                        help="fail if Chromium cannot demonstrate a visible native scrollbar")
    parser.add_argument("--stress", type=int, default=0, metavar="N",
                        help="build with N projects in total (copies of the real ones, with their images, later dates and some long titles) to check "
                             "that every theme scales; the committed pages are not touched")
    parser.add_argument("--screenshots", type=Path, metavar="DIR",
                        help="save viewport PNGs for each theme/width (use a directory outside the checkout)")
    args = parser.parse_args()
    if args.visits < 0:
        parser.error("--visits must be non-negative")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    if args.stress:
        stress_projects(args.stress)
    with TemporaryDirectory() as tmp:
        report = build.build(Path(tmp))
        with serve(Path(tmp)) as srv:
            try:
                return run(report, srv, args)
            finally:
                srv.shutdown()


def run(report, srv, args) -> int:
    themes = report["themes"]
    rotation = report["rotation"]
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as p:
        b = p.chromium.launch(ignore_default_args=["--hide-scrollbars"])
        probe = b.new_page()
        probe.set_content('<div id="probe" style="width:100px;height:100px;overflow:scroll"></div>')
        gutter = probe.locator("#probe").evaluate("el => el.offsetWidth - el.clientWidth")
        probe.close()
        if gutter or args.require_scrollbars:
            check(gutter > 0, f"native scrollbar probe: {gutter}px")
        else:
            print("SKIP native scrollbar check: overlay or hidden bars; repeat on Windows with --require-scrollbars")

        # 1. layout per theme
        for t in themes:
            for w in (320, 390, 820, 1440):
                pg = b.new_page(viewport={"width": w, "height": 900})
                errs = []
                pg.on("console", lambda m, e=errs: e.append(m.text) if m.type == "error" else None)
                pg.on("pageerror", lambda x, e=errs: e.append(str(x)))
                pg.goto(f"{base}/{t}/", wait_until="networkidle")
                pg.wait_for_timeout(250)
                sw = pg.evaluate("document.documentElement.scrollWidth")
                h1 = pg.evaluate("document.querySelectorAll('h1').length")
                check(sw <= w + 1 and not errs and h1 == 1, f"{t} @{w}: scrollWidth {sw}, console errors {len(errs)}, h1 {h1}")
                if gutter:
                    root_bar = pg.evaluate("innerWidth - document.documentElement.clientWidth")
                    check(root_bar == 0, f"{t} @{w}: page scrollbar gutter {root_bar}px")
                if t == "repo":
                    fits = pg.locator(".tabs").evaluate("el => el.scrollWidth <= el.clientWidth")
                    check(fits, f"repo @{w}: all section tabs fit without horizontal scrolling")
                if args.screenshots:
                    pg.screenshot(path=args.screenshots / f"{t}-{w}.png")
                if w == 390:
                    check_controls(pg, t)
                    check_details(pg, t)
                pg.close()

        # 2. random landing
        weighted_landings(b, base)
        counts: dict[str, int] = {}
        for _ in range(args.visits):
            ctx = nofonts(b.new_context())
            pg = ctx.new_page()
            pg.goto(f"{base}/", wait_until="load")
            pg.wait_for_function("document.querySelector('meta[name=portfolio-theme]')")
            pg.wait_for_timeout(120)
            tname = theme_of(pg)
            counts[tname] = counts.get(tname, 0) + 1
            ctx.close()
        if args.visits:
            print("sampled landing counts:", dict(sorted(counts.items())))
            check(set(counts) <= set(rotation), "sampled landings only picked themes in rotation")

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
        after = theme_of(pg)
        check(after != before, "shuffle moves to a different theme")
        pg.goto(f"{base}/", wait_until="load")
        pg.wait_for_timeout(300)
        check(theme_of(pg) == after, "landing respects the stored choice after shuffle")
        ctx.close()

        # no-JS fallback
        ctx = nofonts(b.new_context(java_script_enabled=False))
        pg = ctx.new_page()
        pg.goto(f"{base}/", wait_until="load")
        check(theme_of_nojs(pg) == "editorial" and "I build backend and platform systems" in pg.content(), "no-JavaScript visitors get the full fallback theme at /")
        links = pg.query_selector_all("#vp-switch a")
        check(len(links) == len(rotation), "no-JS theme switcher still lists every theme as plain links")
        pg.locator("#vp-switch summary").click()
        check(pg.locator("#theme").is_hidden() and pg.locator("#vp-shuffle").is_hidden(),
              "no-JavaScript visitors see no inert appearance buttons")
        pg.locator('#vp-switch a[href="repo/"]').click()
        check(theme_of_nojs(pg) == "repo", "no-JavaScript visitors can select a theme")
        ctx.close()
        b.close()
    print("\n%d failure(s)" % len(failures))
    return 1 if failures else 0


def theme_of_nojs(page) -> str:
    return page.get_attribute("meta[name=portfolio-theme]", "content")


if __name__ == "__main__":
    sys.exit(main())
