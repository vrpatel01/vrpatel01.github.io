# Updating the portfolio safely

This is the runbook for anyone (a person or an AI session) who changes this site. Read it fully before editing. It is short on purpose.

More detail when you need it: [ARCHITECTURE.md](ARCHITECTURE.md) (how it works), [DATA-REFERENCE.md](DATA-REFERENCE.md) (every field), [THEMES.md](THEMES.md), [FLOWS.md](FLOWS.md) (step by step), [OPERATIONS.md](OPERATIONS.md) (commands and fixes). Index: [README.md](README.md).

## Paste this into a new session

```text
You are updating the portfolio repository at <path to vrpatel01.github.io>.
Read site-src/docs/UPDATING.md in full, then site-src/AGENTS.md. Follow them exactly.

Task: <what to add or change, with the facts and where they come from>

Rules for this session:
- Edit only source files (site-src/data, site-src/themes). Never edit the generated pages (index.html and the theme folders at the repo root).
- Rebuild, run the tests, and commit source and rebuilt pages together.
- Work on a branch. Do not push to main and do not publish unless I say "publish".
- Do not invent facts. Every number needs a source and a date.
- Finish with the report format in section 10 of UPDATING.md.
```

## 1. How the site works (one minute)

```
site-src/data/*.json   content: projects, facts, history, notes, credentials, profile, site config
site-src/themes/<t>/   looks: theme.css, layout.html, components.html, theme.json (six themes)
site-src/build.py      turns data + themes into pages
index.html, <theme>/   GENERATED pages that GitHub Pages serves (the build overwrites them)
inbox-tracker/, pdf/   hand-kept files; the build never touches them
```

One set of content renders in six themes. A visitor lands on a random theme. So **a change to content shows up in all six at once, and a change to a theme only affects that theme.** Pushing `main` publishes the site.

## 2. Golden rules

1. **Never edit generated files.** Change `site-src/` and rebuild. A test fails if the pages differ from a fresh build.
2. **Content goes in `data/`, never in a theme.** Themes may contain design wording ("Let's talk about your systems") but no facts, numbers, dates or links.
3. **No invented facts.** Every number lives in `data/facts.json` with `as_of` (date you checked it) and `source` (how to re-check). Numbers older than 120 days fail the tests.
4. **Honesty:** claim only what is evidenced. SQL and JavaScript are not claimed skills. The homelab shows only what is built. Unfinished work is `in_progress`.
5. **Privacy:** never put a phone number, street address, employer name or any private detail on the site, in data, in commit messages or in comments. The checked list is `site-src/.banned.json` (gitignored on purpose). If it is missing on your machine, ask the owner; do not create it from memory and do not commit it.
6. **Links:** only link a repository or page you have confirmed is public (open it logged out, or check for HTTP 200). A link with `"url": null` is simply left out.
7. **`inbox-tracker/` and `pdf/` are off limits** unless the task is about them (Google's OAuth consent screen uses `inbox-tracker/`). A test checks they are unchanged.
8. **No new fonts, libraries, trackers or third-party scripts.** Fonts come from Google Fonts as in each `theme.json`.
9. **Consistency of voice:** plain, specific, short sentences, British spelling as already used ("practise", "organise"), no hype words, no first-person boasting. Refer to the owner as "I" only where the existing copy already does; use "they" or no pronoun elsewhere.

## 3. Recipes

### Update an existing project
1. Edit its entry in `data/projects.json`: `summary` (one line, 160 characters at most, because small tiles use it), `body`, `status`, `tags`, `links`.
2. `status` is only `active` or `in_progress`. Do not invent others (themes translate them to labels).
3. If a number changed, update it in `data/facts.json` too, with a new `as_of` and `source`.
4. Rebuild and check (section 4).

### Add a project
1. Add an object to `data/projects.json`. Copy an existing non-featured project and change every field. Required: `id` (lowercase, hyphens, unique), `title`, `status`, `kind` (one or two words, e.g. "Tool", "Platform"), `year`, `summary`, `body` (list of paragraphs), `tags`, `links`, `featured: false`.
2. Order in the file is the order on the page. Newest first.
3. Exactly one project is `featured: true` (it has the long `case_study`). Do not add a second.
4. Optional: `start` / `end` as `YYYY-MM` (Dashboard timeline), `related: ["other-project-id"]` (a string on the Evidence wall), `images` (see "Add an image to a project").
5. Layout limits (tested with a fifth project): all six themes render it without overflow. Bento is built on fixed tile areas named after project ids (the four existing ones plus `resume-workshop`), so any other new project drops onto a row of its own and leaves empty space beside it, and needs its own area in `themes/bento/theme.css`; Evidence wall adds one more pinned card. Check the pages at 390 and 1440 px and tell the owner what you see. More than six projects: ask first.
6. Add its numbers to `data/facts.json` only if a theme should show them. Facts are shown for the featured project and a few named ones; check where `facts` is used before assuming a new fact appears.

### Change a number or claim
Re-measure it from the real source, then edit `facts.json` (`value`, `as_of`, `source`). Never round up. Record how you measured it in `source`.

### Add history, a credential or a decision note
`data/history.json`, `data/credentials.json`, `data/notes.json`. Keep the same fields as the neighbouring entries. History needs `start`/`end` (`YYYY-MM`) for the Dashboard timeline; mark uncertain dates `"approx": true`. A note's `project` must be an existing project id.

### Change a theme's look
Edit only that theme's `theme.css`, `layout.html` or `components.html`. Rules:
- Keep the seven required macros: `hero`, `featured`, `projects`, `history`, `notes`, `credentials`, `contact`. A test checks this.
- Keep one `h1`, a skip link and visible focus. Include `switcher.html` once in the header for the shared controls. Check 320, 390, 820 and 1440 px. Let page content grow, wrap navigation instead of nesting a scroller, and keep page scrolling usable without a default scrollbar.
- A macro named like a data variable (`projects`, `history`, `notes`, `credentials`, `featured`) hides that data inside its own file. Pass data in as macro arguments.
- Something every theme should share goes in `themes/_shared/` or in the data, not copied into one theme.

### Add a theme
`python site-src/build.py new-theme <name>`. It starts out of rotation. Rebuild designs from a description in your own markup; copy another site's code or assets only if the licence allows it, and record it in `theme.json` (`inspiration`, `license`). Switch it on with `"in_rotation": true` only after all checks pass. Record the decision in a new ADR under `docs/adr/`.

### The project details card
Every project except the featured one has a details card (`themes/_shared/details.html`) with its kind, title, links, images, `body` and tags. Do not add card markup to a theme. A theme only needs an element with `data-project="{{ p.id }}"` to open it; see [adr/ADR-003-project-details-card.md](adr/ADR-003-project-details-card.md). The first link is the main button, so put the repository first. `body` is public copy.

### Add an image to a project
Images are built ([adr/ADR-002-images.md](adr/ADR-002-images.md)). Do not paste `<img>` tags into a theme and do not put files anywhere except `images/<project-id>/`.
1. Prepare the final file yourself: `webp`, `jpg`, `png` or `svg`, at most 1600 px wide and 200 KB, no EXIF data. One file serves both colour modes. The build does not resize or convert. An animated WebP is allowed within the same budget; give it a `still` (a still frame of the same size) for visitors who prefer reduced motion, and make it stop after a few plays instead of looping forever.
2. **Look at it first.** The build cannot see pixels. Check for tokens, email addresses, phone numbers, names of people or employers, internal addresses and anything else private. Prefer images made from fictional demo data.
3. Save it as `images/<project-id>/<name>.<ext>` (lowercase letters, digits, hyphens) and list it on the project in `data/projects.json`:
   `"images": [{"src": "images/<project-id>/<name>.webp", "alt": "What it shows", "caption": "Optional line", "still": "images/<project-id>/<name>-still.webp", "width": 1360, "height": 900}]` (`caption` and `still` are optional)
   `alt` is required. `width` and `height` must equal the real file size. Order matters: some themes show only the first image.
4. Rebuild and run the checks (section 4). The build refuses a bad file and lists why; a test fails on any file under `images/` that no project lists.
5. Inspect every theme at 390 and 1440 px, in both colour modes. Dashboard hides the image at phone width by design.
6. Commit the image, the data and the rebuilt pages together.

## 4. Verify before you finish

From the repository root:

```bash
python site-src/build.py build
python -m unittest discover -s site-src/tests -t site-src
python site-src/scripts/check_browser.py --require-scrollbars  # on Windows with native bars
```

- `build` must print no error. It refuses bad data (missing fields, a number without date or source, two featured projects).
- All tests must pass. A skipped private-list test is not a privacy pass. For a match, use the page and list entry number to find the source locally. Never paste the value, the page dump or the private list into a report.
- The browser check builds a temporary copy. It tests each weight interval directly; `--visits N` adds an optional sample, not a requirement to see every theme by chance. It also checks layouts, saved mode, theme selection and the no-JavaScript path.
- For a UI change, keep viewport screenshots outside the checkout and inspect the affected views in both colours. See [OPERATIONS.md](OPERATIONS.md) for the Windows capture command, the scrollbar probe and the release checklist. Report missing checks rather than counting them as passes.

Windows notes: `LF will be replaced by CRLF` warnings are harmless. If port 8000 is busy, use another port for previews (`python site-src/build.py serve 8123`).

## 5. Commit and publish

- Commit **source and rebuilt pages together** in one commit, with a message that says what changed in plain words.
- Work on a branch such as `content/<topic>`. The owner merges. Pushing `main` publishes within about a minute.
- Never force-push and never rewrite history. To undo a publish: `git revert <commit>` and push.
- After a publish, check the live site: the homepage, the touched theme page, `/inbox-tracker/`.

## 6. Do not

- Edit `index.html` or a theme folder at the repo root by hand.
- Add a dead link, a placeholder, lorem ipsum or a made-up number.
- Mention an employer, a phone number or an address anywhere.
- Weaken or delete a test to make it pass. If a test is wrong, say why and ask.
- Change `site.json` (`fallback_theme`, `banned_file`, `output_dir`, `passthrough*`) without the owner's say.
- Add personal opinions about hiring, companies or colleagues.

## 7. Known traps

- A fact older than 120 days fails `test_facts_are_not_stale`. Re-check the number; do not just change the date.
- `summary` over 160 characters fails validation.
- A theme id that matches a site folder (`pdf`, `inbox-tracker`, `images`...) is refused.
- Null link URLs are dropped from every page. Add the URL when the target is public.
- Random landing means every theme is seen by real visitors. A bug in one theme is a live bug.

## 8. Decisions and history

[adr/ADR-001-data-theme-separation.md](adr/ADR-001-data-theme-separation.md) explains why the site is built this way, and [adr/ADR-002-images.md](adr/ADR-002-images.md) is the proposed image design. Write a new ADR for any structural change.

## 9. When something is unclear

Stop and ask the owner. A short question is cheaper than a wrong publish.

## 10. Report format when you finish

1. What changed (files, in one line each).
2. For every number or claim added or changed: the source and how you checked it.
3. The result of each check you ran (build, tests, browser check), with the exact command. Say plainly what you did not run.
4. Anything you could not verify, and any link you left out.
5. Whether anything was pushed, and to which branch.
