# Portfolio site: data + themes

A static site for GitHub Pages. **Content lives in `data/`, looks live in `themes/`.** One build turns the same data into one page per theme, and a landing page that picks a theme at random.

Status: **live** at https://vrpatel01.github.io/. Source is in `site-src/` of the `vrpatel01.github.io` repo; a build writes the pages into the repo root, which GitHub Pages serves from `main`.

## Documentation

Start at [docs/README.md](docs/README.md). Editors and AI sessions: [docs/UPDATING.md](docs/UPDATING.md). How it works: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Every data field: [docs/DATA-REFERENCE.md](docs/DATA-REFERENCE.md). Themes: [docs/THEMES.md](docs/THEMES.md). Step-by-step flows: [docs/FLOWS.md](docs/FLOWS.md). Commands and fixes: [docs/OPERATIONS.md](docs/OPERATIONS.md).

## Use it

```bash
cd site-src                           # from the portfolio repository root
pip install jinja2                    # only dependency
python build.py build                 # writes the generated pages into the repo root
python build.py serve                 # build + http://localhost:8000
python build.py themes                # list themes, rotation and weights
python build.py new-theme my-theme    # scaffold a new theme (out of rotation)
python -m unittest discover -s tests -t .       # fast offline tests
python scripts/check_browser.py                 # overflow, random landing, no-JS (needs Playwright)
```

## What gets built

```
repo root/
  index.html          fallback theme (full content for crawlers, link previews, no-JS) + the random-landing script
  <theme>/index.html  one page per theme, each with its own light/dark toggle and a theme switcher
  inbox-tracker/, pdf/  left in place, unchanged
  .nojekyll
```

### Random landing

`/index.html` is a complete page in the fallback theme (`site.json`). A small inline script runs first and sends the visitor to a theme chosen **once per session**:

- weighted random among themes with `in_rotation: true` (`weight` in `theme.json`; Swiss is 0.5)
- stored in `sessionStorage` (`vp-theme`), so reloads and returning to `/` keep the same theme; a new session re-rolls
- `/?theme=repo` forces a theme (use it for links you send to a specific audience), and `/repo/` is also a direct URL
- the header **Themes** menu lists the themes in rotation as plain links (also works without JavaScript); **Shuffle** and **Light / dark** appear when JavaScript is available

## Data (`data/*.json`)

| File | What |
|---|---|
| `profile.json` | name, role, focus, headline parts, lead, links, stack, now, principle |
| `projects.json` | each project: `status` (`active`/`in_progress`), `summary` (<=160 chars, for small tiles), `body`, tags, links, one `featured` with `case_study` and `guardrails` |
| `facts.json` | every number on the site: `value`, `label`, `project`, **`as_of`**, **`source`** |
| `history.json` | internships and earlier projects (`start`/`end` drive the Dashboard timeline; `approx` marks uncertain dates) |
| `notes.json` | ADRs (`project` links a decision to a project) |
| `credentials.json` | courses and certificates |
| `site.json` | base URL, fallback theme, session key, passthrough folders, **banned strings** |

Project images are separate files in `images/<project-id>/` at the repository root, listed in `projects.json` (`images`). See `docs/DATA-REFERENCE.md`.

Rules the build and tests enforce: every fact has a date and a source and is under 120 days old; exactly one featured project; summaries stay short; phone, address and employer name never reach the output.

A link with a null URL is left out of every page and counted in the build output, so no theme can show a dead link.

## Themes (`themes/<name>/`)

| File | Role |
|---|---|
| `theme.json` | `id`, `label`, `fonts_href`, `default_mode`, `in_rotation`, `weight`, `inspiration`, `license` |
| `theme.css` | all styling, inlined into the page |
| `components.html` | Jinja macros. **Required:** `hero`, `featured`, `projects`, `history`, `notes`, `credentials`, `contact`. Add extra macros freely. |
| `layout.html` | composes the components into a page (extends `_shared/base.html`) |

`_shared/` holds the page shell, theme switcher and landing script. `_template/` is the scaffold.

**Trap:** a macro named like context data (`projects`, `history`, `notes`, `credentials`, `featured`) shadows that data inside its own file. Pass data in as macro arguments (see the Dashboard `history`).

## Adding or adapting a theme

1. `python build.py new-theme <name>` (starts with `in_rotation: false`).
2. Describe the source design in `theme.json` -> `inspiration`. **Rebuild it in our own markup and CSS.** Copy another site's code or assets only if its licence allows it, and record the licence.
3. Fill `theme.css`, `components.html`, `layout.html`. A theme can only use the data above; if it needs a new field, add it to the data once so every theme can use it.
4. `python build.py build`, `python -m unittest discover -s tests -t .`, `python scripts/check_browser.py`.
5. Set `in_rotation: true` when happy.

Every theme needs one `h1`, a skip link, working appearance controls, no horizontal overflow at 320/390/820/1440, no console errors and no private-list matches.

## Publishing

From the repo root:

```bash
python site-src/build.py build      # writes index.html, <theme>/ folders and .nojekyll into the repo root
python -m unittest discover -s site-src/tests -t site-src
python site-src/scripts/check_browser.py --require-scrollbars   # Windows release check
git status --short                  # review source and generated changes together
```

Commit the reviewed source and rebuilt output together on a topic branch. Do not push `main` unless the owner says "publish". The [operations guide](docs/OPERATIONS.md) separates local acceptance, live checks and rollback. The build only replaces what it generates (`index.html`, one folder per theme, `.nojekyll`); `inbox-tracker/` and `pdf/` are left untouched.

`site-src/.banned.json` (phone, address, employer name) is gitignored. Recreate it on a new machine, or the banned-strings test is skipped.

Open: links for the DAKA case study, architecture notes and ADRs (omitted from every page until a public target exists).
