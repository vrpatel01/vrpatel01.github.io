# Operations

Set-up, commands, preview, and troubleshooting. Process steps are in [FLOWS.md](FLOWS.md); structure is in [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Requirements

| Needed for | What |
|---|---|
| Build and unit tests | Python 3.12 and `pip install jinja2` (nothing else) |
| Browser checks (optional but expected before publishing) | `pip install playwright` and `python -m playwright install chromium` |
| Publishing | `git` with push access to `git@github.com:vrpatel01/vrpatel01.github.io.git` (SSH) |

## 2. First-time set-up on a machine

```bash
git clone git@github.com:vrpatel01/vrpatel01.github.io.git
cd vrpatel01.github.io
pip install jinja2
```

Then recreate the private-strings file, which is deliberately not in git:

```bash
# site-src/.banned.json: a JSON list of strings the output must never contain
# (a phone number, an address, an employer name). Ask the owner for the contents.
```

Without it the privacy test is skipped (the build still works). A skip does not clear a release. Get the file privately from the owner; do not guess its contents, print it or commit it. An actual match reports the affected page and the one-based list entry number, not the matched text.

## 3. Commands (from the repository root)

| Command | What it does |
|---|---|
| `python site-src/build.py build` | Validate, then write `index.html`, `<theme>/index.html` and `.nojekyll` into the repo root |
| `python site-src/build.py serve [port]` | Build, then serve the repo root at `http://localhost:<port>/` (default 8000) |
| `python site-src/build.py themes` | List themes with rotation, weight and default mode |
| `python site-src/build.py new-theme <name>` | Scaffold a new theme (starts out of rotation) |
| `python -m unittest discover -s site-src/tests -t site-src` | The unit tests (25 when written), about 2 seconds |
| `python site-src/scripts/check_browser.py` | Serve a temporary build on loopback; check layouts, theme selection, the details card and keyboard behaviour. Does not refresh the committed pages. Add `--stress 14` to run it on 14 projects |
| `python site-src/scripts/check_browser.py --help` | Options for native scrollbar verification, viewport screenshots and optional random visits |
| `python site-src/scripts/field_usage.py [--write]` | Which theme reads which data field; `--write` refreshes `docs/FIELD-USAGE.md` |

## 4. Preview

- Quick: open `index.html` or `<theme>/index.html` straight from disk. The theme menu and the random landing work from `file://`.
- Over HTTP: `python site-src/build.py serve 8123`. Pick a port that is free; on Windows, port 8000 is often taken by another tool and gives a permission error.
- Force a theme: `http://localhost:8123/?theme=bento`. Open a private window to get a fresh session (the landing choice is kept per session).

## 5. Before every commit

```bash
python site-src/build.py build
python -m unittest discover -s site-src/tests -t site-src
python site-src/scripts/check_browser.py                 # when markup, CSS or data affecting layout changed
git status                                                # source and rebuilt pages should both be listed
```

For Windows UI acceptance, run the browser check with these flags **instead of** the plain invocation:

```powershell
$shots = Join-Path $env:TEMP 'portfolio-review'
python site-src\scripts\check_browser.py --require-scrollbars --screenshots "$shots"
```

The probe must measure a non-zero native scrollbar. The page edge should then have no scrollbar gutter, and the Repo tabs should wrap. Inspect the viewport captures, not full-page screenshots. An overlay-scrollbar device can still run the ordinary checks, but a `SKIP native scrollbar check` is not Windows scrollbar acceptance. Toggle colour mode in the local preview and inspect the second palette too.

The `INFO` lines at 390 px are diagnostics, not release gates: they count small controls outside running text and sample text on solid backgrounds in each colour mode. They do not measure text over images, gradients, or SVGs and do not replace a keyboard or screen-reader review. `FAIL` lines affect the exit code.

**Handoff and release:** review `git diff --stat` and `git status --short`. Commit only the intended source, matching pages and documentation on the topic branch. Record the commit, commands, results, skips and any remaining manual checks. This is local acceptance, not proof of a deployment. Only after owner-authorised publication, follow [FLOWS.md, sections 6 and 7](FLOWS.md) to verify the live routes and the visible change or roll back with a revert.

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `Build refused: ...` | Data or theme rule broken | Read the list; see FLOWS.md section 9 |
| Jinja `'foo' is undefined` | A theme reads a field missing from some entry | Add the field everywhere it is read, or change the template |
| `test_committed_build_matches_source` fails | Source changed but pages were not rebuilt, or a page was hand-edited | Run the build and commit the result. Never edit generated pages |
| `test_facts_are_not_stale` fails | A fact is over 120 days old | Re-check the number (FLOWS.md section 4) |
| `test_banned_strings_never_reach_output` is skipped | `site-src/.banned.json` missing | Get it from the owner (section 2) |
| `test_banned_strings_never_reach_output` fails | A private string is in the data or a theme | Remove it from the source. Do not paste the string into messages or commits |
| `test_internal_links_resolve` fails | A site-relative link has no file (for example a new PDF is not in `pdf/`) | Add the file or fix the link |
| `test_inbox_tracker_is_byte_identical_to_live` fails | Something changed `inbox-tracker/` | Restore it with `git checkout -- inbox-tracker` |
| The landing check reports an unexpected theme | A known draw near one end of a configured weight interval selected the wrong page | Inspect the rotation, weights and chooser. Extra `--visits N` counts are diagnostic; do not keep rerunning until a distribution looks right |
| Native scrollbar probe measures zero | Browser or OS uses hidden or overlay bars | Record the limitation and repeat on Windows with native bars; do not waive a non-zero page gutter |
| Browser check slow | Web fonts load for every layout visit | Landing checks block fonts, layout checks do not; use the local unit suite for fast feedback |
| Browser check cannot start | Playwright or Chromium not installed | Install them (section 1), or report that the check was not run |
| Always the same theme on `/` | The choice is kept per browser session | Use a private window, pass `?theme=...`, or press Shuffle |
| Page looks old after a push | GitHub Pages lag or a cached copy | Wait a minute; add `?nocache=123` to the URL |
| `git status` lists every generated page as modified with no content change | Line-ending noise on Windows | `.gitattributes` pins LF; run `git add --renormalize .` once |
| `LF will be replaced by CRLF` warnings | Windows autocrlf | Harmless |
| `PermissionError ... socket` when serving | The port is in use or reserved | Choose another port |
| `curl` returns 000 | A network proxy blocks `curl` | Use PowerShell `Invoke-WebRequest` (FLOWS.md section 6) |

## 7. What runs where

There is no continuous integration yet. All checks run on the editor's machine, and `main` is published by GitHub Pages straight from the repository. Adding a GitHub Actions workflow that runs the build and tests on every pull request would be a sensible next step (record it as an ADR).

## 8. Ownership and approvals

Anything that changes the live site (a push to `main`), `site.json`, the fallback theme, the private-strings file, a new third-party request, or a link to a repository needs the owner's explicit agreement.
