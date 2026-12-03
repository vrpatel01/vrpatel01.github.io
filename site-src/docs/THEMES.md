# Themes

What a theme is, the contract it must meet, how the six existing themes work, and how to add or adapt one. Background: [ARCHITECTURE.md](ARCHITECTURE.md). Field-by-field data: [DATA-REFERENCE.md](DATA-REFERENCE.md).

## 1. What a theme is

A folder `site-src/themes/<id>/` with four files. The build turns the shared data into one page per theme.

| File | Purpose |
|---|---|
| `theme.json` | Identity and behaviour: `id`, `label`, `description`, `fonts_href` (a Google Fonts stylesheet URL), `default_mode` (`light` or `dark`), `modes`, `in_rotation`, `weight`, `inspiration`, `license` |
| `theme.css` | All styling. It is inlined into the page, so there is no separate file to load |
| `layout.html` | Composes the page: header, sections, order. Extends `base.html` and fills `{% block body %}` (and optionally `{% block scripts %}`) |
| `components.html` | Jinja macros that render the pieces |

`themes/_shared/` holds the page shell, header controls (`switcher.html` and `switcher.css`) and landing script. `themes/_template/` is the scaffold for a new theme. Folders starting with `_` are never built as themes.

### The contract

`components.html` must define these macros (a test checks the names): `hero`, `featured`, `projects`, `history`, `notes`, `credentials`, `contact`. A theme may add more (Bento adds `stat` and `now`; Dashboard adds `stats` and `stack`; Repo adds `folder` and `file`). Parameters are the theme's own choice, because `layout.html` decides what to pass.

`layout.html` must provide, on every page:

- exactly one `<h1>`;
- a skip link (`class="skip"`) to the main content;
- a light/dark toggle button with `id="theme"` (the shared script wires it up);
- visible keyboard focus;
- no horizontal overflow at 320, 390, 820 and 1440 px;
- real content only from the data (no facts, numbers, dates or links typed into a theme). Design wording such as "Let's talk about your systems" is allowed.

Everything else (palette, type, structure, motion) is free. Include `{% include "switcher.html" %}` once in the header; it supplies the theme menu and mode button. Leave enough room for both controls to wrap on narrow screens. Do not add a second switcher.

### Rules for writing templates

- **Use `{{ url | href }}` for every data link**, so site-relative links work from `/theme/`.
- **Strict mode:** reading a field that does not exist stops the build. That is a feature.
- **Name clash trap:** a macro named like a context variable (`projects`, `history`, `notes`, `credentials`, `featured`) hides that data inside the same file. Pass the data in as an argument (see Dashboard `history(items, creds, projs)`).
- **No `|safe` on data.** Autoescape is on for a reason.
- **No libraries or external scripts.** Small inline scripts are allowed (the Evidence wall has one). Fonts come only from the Google Fonts URL in `theme.json`.
- **Respect `prefers-reduced-motion`.** Every theme disables its transitions for it.
- **Contrast:** body text at least 4.5:1, large text at least 3:1, in both light and dark.
- **Light and dark** are switched with `data-theme` on `<html>`; define both palettes with CSS variables (see any `theme.css`).

## 2. The six themes

| Theme | Mood | Default | Weight | Fonts | Where it is strongest |
|---|---|---|---|---|---|
| `editorial` | Warm paper, serif headlines, magazine feature | light | 1.0 | Fraunces, Inter | A long, story-led case study. **Also the fallback theme at `/`** |
| `bento` | Modular tiles, glanceable | dark | 1.0 | Bricolage Grotesque, Inter, JetBrains Mono | Range at a glance |
| `swiss` | Giant type, hard grid, one signal colour | light | 0.5 | Space Grotesk, Space Mono | A bold first impression (polarising, so half weight) |
| `dashboard` | Monitoring board: stat panels, table, timeline | dark | 1.0 | Inter, JetBrains Mono | Platform and infrastructure positioning |
| `repo` | Laid out like a source repository | dark | 1.0 | Inter, JetBrains Mono | Readers who live on GitHub |
| `evidence-wall` | Pinned cards joined by red string | dark | 1.0 | Inter, Caveat, JetBrains Mono | Showing how projects and decisions connect |

### editorial
- Structure: masthead, hero (headline, lead, facts list), "Selected work" (the featured case study: problem, what I built, principle quote, stats, pride and stack), "More builds" rows, "Earlier work" rows, "Engineering notes" beside credentials, contact band.
- Uses the featured project's `case_study` fields and **all** its facts. The only theme that reads `headline_lead` / `headline_em`.
- Buttons come from the first two links of the featured project; with no links there are none.

### bento
- Opening a project: the whole tile opens the details card; the title is the stretched link (or button) that does it.
- A CSS grid with **named areas** for the fixed tiles: `intro`, `daka`, `plist`, `early`, `research`, `cred`, `now`, `principle`, `contact`. The projects are not placed one by one: they flow inside `plist`, a grid of their own (four columns, two on a tablet, one on a phone) that starts with the big number tile. A project with an image spans two columns and two rows. Any number of projects fits ([adr/ADR-004-many-projects.md](adr/ADR-004-many-projects.md)).
- The featured tile carries a hand-drawn flow diagram (Find, Reach, Prepare, you decide, Send/Submit). It is a design asset inside the theme, not data.
- The big number tile uses the first fact of the featured project. The research tile appears for any history entry that has `research_note`.
- Tiles become links only when the project has a link; otherwise they are plain boxes.
- Images: the first image appears at full width inside its (larger) project tile; no caption.

### swiss
- Numbered sections 01 Work, 02 Before, 03 Notes, 04 Credentials. First and last name as huge type. Rows invert colours on hover.
- Credentials were added to this theme when it was built from data; the original prototype had none.
- Images: all of a project's images, with captions, in a row of their own under the title and text (spanning both columns, at most 68 rem wide), so the left column is not left empty.

### dashboard
- Panels in a 12-column grid. **Stat panels show the facts whose ids are `tests`, `adrs`, `readers`, `nodes`** (set in `layout.html`). A new fact needs a layout change to appear here.
- **Career timeline** is drawn as SVG from data, starting in 2020 and ending in the year of the latest date (840 px shared between the years). Certificates are short marks at their `date`; internships are bars from `start` to `end`; early projects are dashed bars; projects with `start`/`end` are solid bars. Each project with dates has its own row, so the chart grows taller with many projects.
- The "Guardrails" panel reads `guardrails` from the featured project.
- Images: the first image as a thumbnail under the description in the projects table. That column is hidden below the small breakpoint, so the thumbnail is too.

### repo
- Header with a repository-style path, tabs, a file-tree table, the README body (Projects, Decisions, History, Credentials, Contact) and an About sidebar. No GitHub logo or branding.
- The file tree is an index of page sections. Its rows link to real anchors, not commits or file modification dates.
- Images: every image of a project, with captions, under the projects table, like images in a README. On a phone the projects table stacks into one card per project, and a project name stays on one line when there is room.

### evidence-wall
- A pinboard. Cards have ids `c-<project id>` and `c-ADR-xxx`. Red strings are drawn by an inline script from `data-links`: each decision note links to its `project`, and a project links to its `related` projects.
- The script (in `layout.html`, `{% block scripts %}`) redraws on resize and font load. **Below 1000 px wide the strings are hidden** and the cards stack.
- Strings run from the bottom of the upper card to the pin of the lower card so they do not cross text.
- Images: the first image is pinned as a white-bordered photograph at the top of the project card. A card with a photograph spans two rows (one on a tablet or phone) and the wall packs densely, so its neighbours fill the space beside it.

## 3. Adding a new theme

```bash
python site-src/build.py new-theme my-theme     # lowercase letters, digits, hyphens
```

This copies `themes/_template/` to `themes/my-theme/` with `in_rotation: false`, so it can be built and previewed but no visitor is sent to it.

1. **Write the design contract first** in `theme.json` (`inspiration`): what the source is, what you took from it (hierarchy, density, controls), and the licence. If the inspiration is another site, **rebuild it in our own markup and CSS**; copy code or assets only if the licence allows, and record the licence.
2. Fill `theme.css`, `layout.html`, `components.html`. Start from the template's plain, readable page.
3. Build, then preview: `python site-src/build.py build`, open `my-theme/index.html` (or `python site-src/build.py serve 8123` and visit `/my-theme/`).
4. Check at 390, 820 and 1440 px, in both light and dark, with the keyboard.
5. Run the unit tests and the browser checks ([OPERATIONS.md](OPERATIONS.md)).
6. Set `"in_rotation": true` (and a `weight`) only when it passes. Write an ADR for it if it changes the structure.

Acceptance checklist:

- [ ] Seven macros present, `layout.html` calls them in a sensible order
- [ ] One `h1`, skip link, `id="theme"` toggle, visible focus
- [ ] Works with the data as it is now and still looks right if a project is added or a list is empty
- [ ] No fact, number, date or link typed into the theme
- [ ] No overflow at 390 / 820 / 1440 px; no console errors
- [ ] Contrast checked in light and dark; reduced motion respected
- [ ] `theme.json` records inspiration and licence
- [ ] `FIELD-USAGE.md` regenerated

## 4. Changing an existing theme

Edit only that theme's files. Look at the page afterwards at phone and desktop width. If a change should apply to every theme (the theme menu, the page shell, the landing script), it belongs in `themes/_shared/`, and then all six pages must be re-checked.

## 5. Adapting a design you saw elsewhere

1. Capture what you liked as a short description or screenshot reference (kept out of the repo unless you own it).
2. Describe it as a contract: hierarchy, density, navigation, controls, colour roles, type roles.
3. Check what data the design needs. If it needs a field we do not have, add the field once, for every theme ([DATA-REFERENCE.md](DATA-REFERENCE.md), "Adding a field").
4. Scaffold, build, check, then switch on (steps in section 3).
