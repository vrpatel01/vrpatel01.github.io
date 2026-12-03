# Architecture

How the portfolio site is built, what each part does, and why. Written 2026-12-02 from the code as it is. If code and this document disagree, the code wins: fix the document.

Related: [DATA-REFERENCE.md](DATA-REFERENCE.md) (every data field), [THEMES.md](THEMES.md) (theme contract and the six themes), [FLOWS.md](FLOWS.md) (step-by-step flows), [OPERATIONS.md](OPERATIONS.md) (setup, commands, troubleshooting), [UPDATING.md](UPDATING.md) (the runbook for editors), [adr/](adr/) (decisions).

## 1. What this is

A personal portfolio served by GitHub Pages at https://vrpatel01.github.io/. GitHub Pages serves static files only, so there is no server code. The site has three properties the design exists to deliver:

1. **Content is separate from looks.** All facts live in JSON files. Six themes turn the same data into six different pages.
2. **A visitor lands on a random theme.** The choice is made in the browser, once per session, and can be overridden.
3. **Nothing unreviewed or unverifiable reaches the page.** The build refuses bad data, and tests check the output.

## 2. Repository layout

```
vrpatel01.github.io/
├── index.html              GENERATED  landing page (fallback theme + random-landing script)
├── <theme>/index.html      GENERATED  one page per theme: bento, dashboard, editorial, evidence-wall, repo, swiss
├── .nojekyll               GENERATED  tells GitHub Pages not to run Jekyll
├── inbox-tracker/          hand-kept  home, privacy, terms pages used for a Google OAuth consent screen
├── pdf/                    hand-kept  papers and certificates linked from the site
├── README.md               public description of the repo
├── AGENTS.md, CLAUDE.md    entry points for AI sessions (CLAUDE.md just imports AGENTS.md)
├── .gitattributes          pins line endings to LF
└── site-src/               SOURCE of everything above that is generated
    ├── build.py            the builder (Python + Jinja2)
    ├── data/               content (JSON)
    ├── themes/             looks (one folder per theme, plus _shared and _template)
    ├── tests/              unit tests
    ├── scripts/            check_browser.py (browser checks), field_usage.py (which theme reads which field)
    ├── docs/               this documentation and the ADRs
    ├── README.md, AGENTS.md
    └── .banned.json        LOCAL ONLY, gitignored (private strings the output must never contain)
```

Rule of thumb: **edit `site-src/`, never the generated files.** A test fails if the committed pages differ from a fresh build.

## 3. The build pipeline

`python site-src/build.py build` runs, in order (function names are in `build.py`):

```mermaid
flowchart TD
  A[load_data: 7 JSON files] --> B[load_themes: each themes/name/theme.json]
  B --> C[validate_data + validate_theme]
  C -->|any error| X[Build refused: all errors listed, nothing written]
  C --> D[fallback theme exists and is in rotation?]
  D -->|no| X
  D --> E[prepare output folder]
  E --> F[render each theme to name/index.html]
  F --> G[render the fallback theme to index.html with the chooser script]
  G --> H[write .nojekyll]
  H --> I[passthrough: inbox-tracker, pdf]
  I --> J[print report]
```

Details that matter:

- **Validation first, writing second.** If anything fails, the build prints every error and writes nothing. Rules are in [DATA-REFERENCE.md](DATA-REFERENCE.md) and `validate_data` / `validate_theme`.
- **Output folder.** `site.json` sets `output_dir`. In this repo it is `..` (the repo root). The build then removes only what it generates (`index.html`, `.nojekyll`, one folder per theme id) and never anything else. A theme id that matches a site folder (`pdf`, `inbox-tracker`, `images`, `docs`...) is refused (`RESERVED_IDS`). If `output_dir` is the local `dist/` folder, that folder is wiped and recreated.
- **Details card.** `themes/_shared/details.html` and `details.css` (included by `base.html`) give every non-featured project a native `<dialog>`; any element with `data-project="<id>"` opens it ([adr/ADR-003-project-details-card.md](adr/ADR-003-project-details-card.md)).
- **Images.** `images/<project-id>/` at the repo root holds project images. When the build writes into the repo root they are already in place; when it writes elsewhere (a temporary `dist/`) the build copies the folder. `imagecheck.py` validates them.
- **Passthrough.** `inbox-tracker/` and `pdf/` are copied from `passthrough_from`. In this repo that is the repo root itself, so the build skips the copy; they are never touched. Tests check `inbox-tracker/` is byte-identical.
- **Same renderer for every page.** Theme pages are rendered with `is_index = false` (links back to the site use `../`). The landing page renders the **fallback theme** with `is_index = true` and gets the random-landing script in its `<head>`.
- **Line endings.** Pages are written with LF on every platform so builds are identical on Windows and Linux.

### Template environment (Jinja2)

- `autoescape=True`: all data is HTML-escaped. Nothing in `data/` is trusted as markup, and no template uses `|safe` on data.
- `undefined=StrictUndefined`: using a field that does not exist is an error, not a blank.
- `trim_blocks` and `lstrip_blocks` keep template tags from leaving blank lines.
- Loader search path: the theme's own folder first, then `themes/_shared/`. So a theme can override a shared file by using the same name.
- Filters: `href` (see below) and `status` (`active` becomes "Active", `in_progress` becomes "In progress").

### Variables every template can use

| Name | What |
|---|---|
| `profile`, `site` | the `profile.json` and `site.json` objects |
| `projects` | all projects, with links that have no URL removed |
| `featured` | the one project with `featured: true` |
| `others` | all other projects, in file order |
| `facts`, `facts_for(project_id)` | all facts, and the facts of one project |
| `history`, `notes`, `credentials` | the matching JSON lists |
| `theme` | this theme's `theme.json` (plus its folder) |
| `themes`, `theme_ids` | themes currently in rotation (used by the theme menu) |
| `root` | `""` on the landing page, `"../"` on theme pages; prefix for site-relative links |
| `is_index` | true only for `/index.html` |
| `css` | the theme's `theme.css` (inlined into the page) |
| `chooser_js` | the random-landing script with its settings filled in |

The `href` filter turns a data link into a safe URL: empty becomes `#`, `http(s):`, `mailto:` and `#...` stay as they are, anything else is site-relative and gets `root` in front. Because links with no URL are removed before themes see them, no theme can render a dead `#` link (a test enforces it).

## 4. Anatomy of a generated page

Every page is one self-contained HTML file built from `themes/_shared/base.html`:

```
<head>   [landing page only: random-landing script]
         title, description, meta portfolio-theme, canonical link to the base URL
         restore this theme's saved colour mode, if present
         Google Fonts link (from theme.json)   <style> theme.css inlined </style>
<body>   {% block body %}  <- each theme includes _shared/switcher.html in its header
         light/dark toggle script (key pt-mode-<theme>)
         {% block scripts %} <- optional theme-specific script (only the Evidence wall uses it)
```

- **Self-contained:** CSS is inlined, there is no stylesheet or script file to fetch, and the only external requests are the Google Fonts stylesheet and font files.
- **`canonical`** on every page points to the site root, so search engines treat the six themes as one site.
- **`meta name="portfolio-theme"`** records which theme a page is. Tests and browser checks read it.
- **Light/dark toggle:** each theme has a button with `id="theme"`. The shared script flips `data-theme` on `<html>` and remembers the choice per theme in `localStorage` (`pt-mode-<id>`). Storage access is wrapped in try/catch, so a blocked browser store never breaks the page.

## 5. Random landing and the theme menu

Implemented in `themes/_shared/chooser.js` (landing page) and `themes/_shared/switcher.html` (every page).

```mermaid
sequenceDiagram
  participant V as Visitor
  participant I as / (index.html)
  participant T as /<theme>/
  V->>I: open the site
  Note over I: inline script runs before the page paints
  I->>I: ?theme=x given and valid? use it
  I->>I: else stored choice in sessionStorage "vp-theme"? use it
  I->>I: else weighted random pick among themes in rotation, store it
  alt chosen theme is the fallback (editorial)
    I-->>V: stay: the page is already that theme
  else another theme
    I->>T: location.replace(theme/)
    T-->>V: theme page (stores its own id in sessionStorage)
  end
```

- **Weights** come from `weight` in each `theme.json` (Swiss is 0.5, the rest 1.0). **Rotation** is `in_rotation`; a theme set to `false` is built and reachable at its URL but never picked.
- **Once per session.** The choice is stored in `sessionStorage`, so reloads and returning to `/` keep the theme; a new browser session re-rolls. The theme menu and every theme page also store the visited theme, so a shared link such as `/bento/` makes later visits to `/` stay on Bento.
- **Override:** `/?theme=repo` forces a theme. Each theme also has a direct URL (`/repo/`).
- **No JavaScript:** the landing page is a complete page in the fallback theme, so crawlers, link previews and visitors without JavaScript see real content. The theme menu is a list of plain links, so it works without JavaScript too; only **Shuffle** needs it.
- **Local files:** when opened from disk (`file://`), links use `index.html` explicitly because a folder URL would show a directory listing.
- **`location.replace`** is used so the Back button does not return to a page that immediately redirects again.
- **The fallback theme is configured in `site.json`** (`fallback_theme`) and must exist and be in rotation; the build refuses otherwise.

## 6. Quality gates

### Unit tests (`site-src/tests/test_site.py`, 25 tests when written, about 1.5 s)

| Group | Tests | What they protect |
|---|---|---|
| Data rules | `test_data_is_valid`, `test_missing_field_is_reported`, `test_fact_without_date_or_source_is_refused`, `test_note_must_reference_a_real_project`, `test_related_must_reference_another_project`, `test_dates_must_be_year_month_and_iso`, `test_summaries_fit_small_tiles` | bad or incomplete data cannot build |
| Facts | `test_facts_are_not_stale` | a number older than 120 days fails until re-checked |
| Theme contract | `test_every_theme_meets_the_contract`, `test_missing_macro_is_caught`, `test_scaffold_builds_and_stays_out_of_rotation`, `test_fallback_must_be_in_rotation` | every theme has the required files and macros; new themes start switched off |
| Output | `test_pages_exist`, `test_each_page_is_a_complete_document`, `test_index_is_fallback_theme_with_chooser`, `test_theme_pages_do_not_redirect`, `test_rotation_weights_in_chooser` | one `h1`, language, title, canonical, skip link, theme menu and toggle on every page; the landing page is the fallback theme with real content |
| Privacy | `test_banned_strings_never_reach_output` | phone, address and employer name never appear (skipped if `.banned.json` is missing) |
| Links | `test_internal_links_resolve`, `test_no_dead_links_in_output`, `test_placeholder_links_are_counted` | every site-relative link has a target; no `#` links |
| Consistency | `test_committed_build_matches_source` | the pages GitHub serves equal a fresh build of the source |
| Untouched files | `test_inbox_tracker_is_byte_identical_to_live` | `inbox-tracker/` is exactly as it was |

### Browser checks (`site-src/scripts/check_browser.py`)

Playwright serves a temporary build over local HTTP and checks each theme at 320, 390, 820 and 1440 px: document width, console errors, one `h1`, and the page-edge gutter when native scrollbars can be demonstrated. At phone width it exercises the appearance controls, keyboard dismissal and saved mode. The chooser runs with fixed random draws just inside both ends of each theme's configured interval, in fresh browser contexts. Independent checks exercise session stickiness, `?theme=`, Shuffle and navigation without JavaScript. No visitor-facing random behaviour is changed. See [OPERATIONS.md](OPERATIONS.md) for screenshots, optional sampling and handling a skipped scrollbar check.

### Field usage report (`site-src/scripts/field_usage.py`)

Renders every theme with the data wrapped so each field read is recorded, and writes [FIELD-USAGE.md](FIELD-USAGE.md). Use it before renaming or removing a field.

## 7. Security and privacy

- **Private strings.** `site-src/.banned.json` lists a phone number, an address and an employer name that must never appear on the site. It is gitignored deliberately: if it were committed it would publish exactly what it forbids. Each machine keeps its own copy.
- **Links.** Only public targets are linked. A link with no URL is omitted.
- **Third parties.** The only requests to other origins are Google Fonts (a stylesheet and font files). There are no analytics, trackers, cookies or third-party scripts.
- **Browser storage.** `sessionStorage["vp-theme"]` (chosen theme, per session) and `localStorage["pt-mode-<theme>"]` (light or dark). No personal data.
- **Escaping.** Jinja autoescape is on; data is never rendered as markup.
- **Headers.** GitHub Pages does not let a site set its own HTTP headers, so there is no Content-Security-Policy.
- **Private-looking screenshots.** Image support (ADR-002) refuses unsafe files (EXIF metadata, SVG with script) but cannot read pixels, so a person reviews each image for private details before it is committed.

## 8. Publishing and hosting

GitHub Pages serves the `main` branch from the repo root. **Pushing `main` publishes** within about a minute. The build output is committed, so the commit that changes `site-src/` must also contain the rebuilt pages. See [FLOWS.md](FLOWS.md) for the publish and rollback flows.

## 9. Known limits

- **Images:** only Resume Workshop has any so far. Each theme places them differently (see [THEMES.md](THEMES.md)); Dashboard hides its thumbnail at phone width. One image serves both colour modes; the build does not resize.
- **Dashboard timeline** starts in 2020 and ends in the year of the latest date in the data; every dated project has its own row.
- **Many projects:** there is no limit. Bento flows projects in a grid and the Dashboard timeline grows ([adr/ADR-004-many-projects.md](adr/ADR-004-many-projects.md)). A very long list is a long page.
- **Evidence wall** hides its strings below 1000 px wide (cards stack instead).
- **Fonts need a network connection**; offline pages fall back to system fonts.
- **No analytics**, so nothing here claims any theme performs better than another.
- **Facts go stale** by design after 120 days and need a manual re-check.
- **`projects[].body`** is required by validation but no theme reads it today (see [FIELD-USAGE.md](FIELD-USAGE.md)); it is kept for future themes and image captions.
- **No continuous integration** in this repo yet; the checks run on the editor's machine.

## 10. Glossary

- **ADR** (architecture decision record): a short document that records one design decision and why it was taken.
- **Fallback theme:** the theme rendered at `/`; what search engines, link previews and no-JavaScript visitors see.
- **Macro (Jinja):** a reusable template function, like a function in code. Each theme defines seven.
- **Passthrough:** folders the build leaves alone or copies unchanged.
- **Canonical link:** a tag telling search engines which URL is the main one for a page.
- **StrictUndefined:** a Jinja setting that turns a missing variable into an error.
- **Rotation:** the set of themes a visitor can be sent to at random.
- **Generated file:** a file produced by the build; never edited by hand.
