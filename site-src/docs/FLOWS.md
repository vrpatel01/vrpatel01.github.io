# Flows

Every recurring process, step by step. For the reasons behind them see [ARCHITECTURE.md](ARCHITECTURE.md); for commands and fixes see [OPERATIONS.md](OPERATIONS.md). Paths are from the repository root.

Contents: 1 Visitor, 2 Edit content, 3 Add a project, 4 Refresh the numbers, 5 Add or adapt a theme, 6 Publish and verify, 7 Roll back, 8 Add images, 9 When the build refuses.

## 1. A visitor opens the site

```mermaid
flowchart LR
  V[Visitor opens vrpatel01.github.io] --> S{JavaScript on?}
  S -- no --> E[Sees the full Editorial page, theme menu works as plain links]
  S -- yes --> Q{?theme= valid?}
  Q -- yes --> T[Go to that theme]
  Q -- no --> M{Theme stored for this session?}
  M -- yes --> T
  M -- no --> R[Weighted random pick, store it] --> T
  T --> P[Reads the page; can switch with the Theme menu or Shuffle; light/dark toggle]
```

Details are in ARCHITECTURE.md, section 5. Crawlers and link previews always receive the Editorial page at `/`.

## 2. Edit content (the standard change)

```mermaid
flowchart TD
  A[Create a branch: content/topic] --> B[Edit site-src/data/*.json]
  B --> C[python site-src/build.py build]
  C -->|Build refused| D[Read the message, fix the data, rebuild]
  D --> C
  C --> E[python -m unittest discover -s site-src/tests -t site-src]
  E -->|failure| F[Fix the cause, never the test]
  F --> C
  E --> G[python site-src/scripts/check_browser.py]
  G --> H[Look at the touched pages at phone and desktop width]
  H --> I[Commit source and rebuilt pages together]
  I --> J[Push the branch]
  J --> K[Owner reviews and merges to main]
  K --> L[Publish and verify: flow 6]
```

Rules that apply throughout:

- Edit only `site-src/`. Generated pages change only by running the build.
- Every number has `as_of` and `source`. Do not invent.
- No phone number, address or employer name anywhere.
- One commit contains the source change **and** the rebuilt pages. `test_committed_build_matches_source` fails otherwise.
- Pushing `main` publishes. Until the owner says "publish", work on a branch.

## 3. Add a project

1. Copy a non-featured entry in `site-src/data/projects.json` and place the new one at the top (newest first). Change every field. Keep `summary` to one sentence of at most 160 characters. Use `status` `active` or `in_progress`.
2. Link only to a public page (check it logged out). If there is no public page yet, use an empty `links` list or a link with `"url": null`.
3. If the project has numbers worth showing, add facts to `facts.json` with `as_of` and `source`. Remember where facts appear: [DATA-REFERENCE.md](DATA-REFERENCE.md).
4. Optional: `start` and `end` (`YYYY-MM`) for the Dashboard timeline; `related` (other project ids) for Evidence wall strings.
5. Build, test, look at all six themes at 390 and 1440 px, then commit and continue with flow 2. Any number of projects fits: Bento flows them in a grid and the Dashboard timeline grows ([adr/ADR-004-many-projects.md](adr/ADR-004-many-projects.md)).

Updating an existing project is the same flow with fewer edits. Remember to refresh any fact that changed.

## 4. Refresh the numbers (at least every 120 days)

`test_facts_are_not_stale` fails when a fact's `as_of` is over 120 days old. That is the reminder.

1. For each fact in `data/facts.json`, re-measure it from its `source` (re-count the tests, re-read the decision records, and so on).
2. Update `value`, `as_of` (today) and `source` if the method changed. If the value is unchanged, still change `as_of`: you re-checked it.
3. If a number can no longer be verified, remove the fact rather than keeping a stale claim.
4. Build, test, commit with flow 2.

## 5. Add or adapt a theme

```mermaid
flowchart TD
  A[Idea or reference design] --> B[Write the design contract in theme.json inspiration + licence]
  B --> C[python site-src/build.py new-theme name]
  C --> D[Fill theme.css, layout.html, components.html]
  D --> E[Build and preview the theme URL]
  E --> F{Meets the checklist in THEMES.md?}
  F -- no --> D
  F -- yes --> G[Tests + browser checks]
  G --> H[Set in_rotation true and a weight]
  H --> I[Regenerate FIELD-USAGE.md, write an ADR if structure changed]
  I --> J[Commit source and pages; flow 2 from the commit step]
```

A theme can be built, previewed and committed with `in_rotation: false` long before it goes live. Full steps and the checklist: [THEMES.md](THEMES.md), section 3.

## 6. Publish and verify

Only when the owner has said "publish".

1. Make sure the working tree is clean and the branch is up to date with `main`.
2. Run build, unit tests and the browser checks one last time on the exact commit.
3. Merge to `main` and push: `git push origin main`.
4. Wait about a minute, then verify the live site (below).
5. Tell the owner what went out, with the commit hash.

Verify the live site (PowerShell; `curl` may be blocked by a proxy on some machines):

```powershell
$base = 'https://vrpatel01.github.io'
foreach ($p in '/', '/editorial/', '/bento/', '/swiss/', '/dashboard/', '/repo/', '/evidence-wall/',
               '/inbox-tracker/', '/inbox-tracker/privacy.html', '/inbox-tracker/terms.html') {
  try { $c = (Invoke-WebRequest -UseBasicParsing "${base}${p}?nocache=$(Get-Random)" -TimeoutSec 20).StatusCode }
  catch { $c = $_.Exception.Response.StatusCode.value__ }
  "{0,-30} {1}" -f $p, $c
}
```

Expect 200 for all. Also open the homepage and one theme in a browser, and check that the thing you changed is visible. Pages sometimes lag a minute behind the push; add a `?nocache=` query to avoid a cached copy.

## 7. Roll back

If a published change is wrong:

1. Find the commit: `git log --oneline -10`.
2. Undo it with a new commit: `git revert <commit>` (use `git revert -m 1 <merge-commit>` for a merge).
3. Rebuild if the revert touched `site-src/` only (it normally restores the pages as well), run the tests, push `main`.
4. Verify with flow 6.

Never force-push and never rewrite history; a revert is safe and keeps the record. If the site is down or badly broken and the cause is unclear, revert the latest commit first and investigate afterwards.

## 8. Add images

The design and decisions are in [adr/ADR-002-images.md](adr/ADR-002-images.md). Steps:

1. Prepare the final file (web format, at most 1600 px wide and 200 KB, no EXIF data) from fictional or already-public material.
2. **Look at the image.** The build cannot detect a token, an email address, a phone number or a name in pixels. A person reviews it before it is committed.
3. Save it as `images/<project-id>/<name>.<ext>` and add it to the project's `images` list with `alt`, `width` and `height`; `caption` is optional ([DATA-REFERENCE.md](DATA-REFERENCE.md)).
4. Build and test. The build checks the file, size, dimensions, EXIF and alt text; the tests check that no image is unlisted and that every `<img>` on every page has alt text, a size and a local source.
5. Look at all six themes at 390 and 1440 px in both colour modes, then continue with flow 6.

## 9. When the build refuses

| Message (shortened) | Meaning | Fix |
|---|---|---|
| `project X: summary over 160 chars` | Summary too long for small tiles | Shorten it to one sentence |
| `project X: unknown status` | Status must be `active` or `in_progress` | Use one of the two |
| `exactly one project must be featured` | Zero or several `featured: true` | Leave exactly one |
| `fact X: as_of missing` / `source missing` | A number without a date or source | Add both, or remove the fact |
| `fact X: unknown project` | `project` is not a project id | Use an existing id |
| `note X: project ... is not a project id` | Decision note points nowhere | Use an existing project id |
| `related ... is not another project id` | `related` names a missing project or itself | Fix the id |
| `start/end must be YYYY-MM` | Wrong date format on a project, history entry or credential | Use `2022-06` style |
| `project X: image N: ... does not exist` / `src must look like images/X/...` | The file is missing, misspelt or in the wrong folder | Put it at `images/<project-id>/<file>` and fix `src` |
| `project X: image N: alt missing` | Alt text is required | Describe what the image shows |
| `... width says A but the file is B` | The size in the data differs from the file | Copy the real size |
| `... over the 200 KB budget` / `wider than 1600` / `carries an EXIF block` | The file breaks the image budget | Re-export it smaller, and strip metadata |
| `theme X: components.html is missing macro Y()` | A required macro was removed or renamed | Restore it |
| `theme id 'X' is reserved` | A theme named like a site folder | Choose another name |
| `fallback_theme ... must exist and be in rotation` | The fallback theme is missing or switched off | Fix `site.json` or the theme |
| `'x' is undefined` (Jinja error) | A theme reads a field that is missing from the data | Add the field to every entry, or fix the template |

See [OPERATIONS.md](OPERATIONS.md) for test and environment problems.
