# Data reference

Every content file in `site-src/data/`, every field, what the build checks, and where it shows up. Which theme reads which field is generated in [FIELD-USAGE.md](FIELD-USAGE.md); this document explains the meaning and the rules.

Two kinds of rule exist:

- **Validated by the build** (`validate_data` in `build.py`): a violation stops the build with a clear message.
- **Needed by a theme:** the template engine runs in strict mode, so if a theme reads a field that is missing, the build fails with the field name. Treat any field that a theme reads as required.

## Conventions

| Thing | Format | Example |
|---|---|---|
| Month | `YYYY-MM` (validated) | `2022-06` |
| Date a fact was checked | ISO date `YYYY-MM-DD` (validated) | `2026-12-02` |
| Display year | text | `"2026"` |
| Display period | free text | `"Jun - Jul 2022"` |
| ids | lowercase letters, digits, hyphens; unique | `inbox-tracker` |
| Link | `{"label": "Repository", "url": "https://..."}`; `url` may be `null` | |
| Site-relative link | no leading slash | `inbox-tracker/privacy.html` |
| Writing | plain, specific, one sentence per summary, ends with a full stop; British spelling as used ("practise", "organise") | |

A link whose `url` is `null` is removed before any theme sees it, so nothing renders a dead link. Add the URL when the target becomes public.

## `profile.json`

One object: who the site is about and the wording the themes share.

| Field | Type | Validated | Meaning |
|---|---|---|---|
| `name` | text | required | Full name; page titles and headings |
| `first_name`, `last_name` | text | no | Swiss shows them as two big words |
| `handle` | text | no | Username shown in the Bento header and Repo path |
| `role` | text | required | Job title line, e.g. "Software engineer" |
| `focus` | list of text | required | Short focus areas, e.g. Backend, Platform, AI tooling |
| `focus_phrase` | text | no | The same as a sentence fragment: "backend, platform and AI tooling" |
| `location` | text | no | City and country only. Never a street address |
| `headline_lead`, `headline_em` | text | required | Editorial headline: the first part, then the emphasised part |
| `tagline` | text | no | Bento: split into two highlighted words and the rest |
| `pitch` | text | no | One-line description (Repo README) |
| `lead` | text | required | The intro paragraph (Editorial) |
| `about` | list of text | required | Longer paragraphs for themes that need them (kept for future themes) |
| `currently`, `currently_line` | list / text | no | What is being built now, as items and as one line |
| `stack` | list of text | no | Technology tags |
| `links.email`, `links.linkedin`, `links.github` | text | required (`links`) | Contact targets |
| `now.title`, `now.text` | text | no | Bento "Now" tile |
| `principle.title`, `principle.text` | text | no | Bento "How I work" tile |

Never add a phone number, street address or employer name here or anywhere in `data/`.

## `projects.json`

A list. **Order is display order, newest first.** Exactly one project has `featured: true`.

| Field | Type | Validated | Meaning |
|---|---|---|---|
| `id` | text | required, unique | Machine name; used by facts, notes, `related` and the card's `pd-<id>` |
| `title` | text | required | Display name |
| `full_title` | text | no | Long title (Bento featured tile); only the featured project needs it |
| `featured` | true/false | required; exactly one `true` | The case-study project |
| `status` | `active` or `in_progress` | required, only these two | Themes turn it into a label and colour |
| `kind` | text | required | One or two words: "Tool", "Platform", "Infrastructure", "Case study" |
| `year` | text | required | Display year |
| `summary` | text | required, at most 160 characters | One line for small tiles and tables |
| `body` | list of text | required | Paragraphs, shown in the project's details card (opened from the project in every theme). Public copy: write it as you would for a page |
| `tags` | list of text | required | Technology tags |
| `links` | list of link objects | required (may be empty) | Where the project can be seen. Null URLs are dropped |
| `case_study` | object | needed by Editorial (featured only) | `problem`, `built`, `principle`, `pride_title`, `pride`, `stack_title`, `stack` |
| `guardrails` | list | needed by Dashboard (featured only) | `{id, title, text}` entries such as `G-01` |
| `features` | list of text | no | Short feature lines (no theme reads it today) |
| `start`, `end` | `YYYY-MM` | validated if present | Dashboard timeline bar |
| `related` | list of project ids | validated: must be other projects | Evidence wall draws a string between related projects |
| `images` | list of image objects | validated (see below) | Screenshots or diagrams. Optional; a project without images looks the same as before |

### Images

Each entry of `images` is `{src, alt, caption, still, width, height}`. The files live in `images/<project-id>/` at the repository root. The build checks every rule below and stops with a message when one fails.

| Field | Rule |
|---|---|
| `src` | `images/<project-id>/<file>`, the project's own folder; `webp`, `jpg`, `png` or `svg`; the file must exist and nothing else may be in `images/` |
| `alt` | required, describes what the image shows |
| `caption` | optional one line |
| `still` | optional path of a still image of the same size, shown instead of `src` to visitors who ask their system to reduce motion. Use it whenever `src` is animated. It follows the same rules as `src` |
| `width`, `height` | required whole numbers; must equal the real size of the file (not checked for an SVG) |
| file | at most 200 KB and 1600 px wide; no EXIF block; an SVG may contain no script and load nothing from another site. An animated WebP is allowed within the same budget |

Which images a theme shows: Editorial, Repo and Swiss show all of them; Bento, Dashboard and Evidence wall show the first only. The order in the list matters. A person must look at each image for private details first: the build cannot read pixels. See [UPDATING.md](UPDATING.md) for the steps.

### Minimal new project

```json
{
  "id": "my-project",
  "title": "My project",
  "featured": false,
  "status": "in_progress",
  "kind": "Tool",
  "year": "2026",
  "summary": "One plain sentence of at most 160 characters about what it does.",
  "body": ["One paragraph that expands the summary."],
  "tags": ["Python"],
  "links": [],
  "related": []
}
```

Copy an existing non-featured project instead of typing from scratch.

## `facts.json`

Every number the site shows. A list of `{id, project, value, label, detail, as_of, source}`.

| Field | Validated | Meaning |
|---|---|---|
| `id` | required | Short name, e.g. `tests` |
| `project` | required, must be a project id | Which project the number belongs to |
| `value` | required | Display text: `"2,600+"`, `"~20"`, `"3"`. Round conservatively and never upwards |
| `label` | required | What it counts, e.g. "automated tests" |
| `detail` | no | Short caption (Dashboard) |
| `as_of` | required, ISO date | The day you re-checked it |
| `source` | required | How anyone can re-check it, e.g. "repo: 2,690 test functions in 134 files" |

A fact older than **120 days** fails `test_facts_are_not_stale`. Re-measure it, then update `value`, `as_of` and `source`; do not change only the date.

Where facts appear: Editorial, Swiss, Repo and Evidence wall show all facts of the featured project; Bento shows the first fact of the featured project as a big tile; Dashboard shows the facts whose ids are `tests`, `adrs`, `readers` and `nodes` (chosen in its `layout.html`). A new fact will not appear in the Dashboard unless its layout is changed.

## `history.json`

Earlier work: internships, early projects, research. A list; order is display order.

| Field | Validated | Meaning |
|---|---|---|
| `id` | no | Machine name |
| `kind` | no | `project` or `internship` (Dashboard timeline row; labels) |
| `title`, `summary` | needed by themes | Name and one sentence |
| `year`, `period` | needed by themes | Display year and display period |
| `start`, `end` | required, `YYYY-MM` | Timeline bar |
| `approx` | no | `true` if the dates are uncertain. No theme reads it today (the Dashboard dashes every `project` entry) |
| `link` | no | `{label, url}` or `null` |
| `research_note` | no | Bento research tile; only entries that have it make a tile |
| `incident`, `incident_detail`, `resolved` | no | Wording for a status-page style theme (the spare "Status page" design). No finalist theme reads them |

## `notes.json`

Short decision write-ups (ADRs) shown as "How I decide" notes.

| Field | Validated | Meaning |
|---|---|---|
| `id` | needed by themes | e.g. `ADR-007` |
| `title`, `summary` | needed by themes | One-line title and one sentence |
| `detail` | no | Longer text (no theme reads it today) |
| `link` | no | URL or `null`; Swiss shows "Read" only if present |
| `project` | required, must be a project id | The project the decision belongs to; the Evidence wall draws a string to it |

Only describe decisions that exist in a real project's records, and keep the id in sync with that record.

## `credentials.json`

A list of `{title, short, issuer, date, date_label, note}`.

| Field | Validated | Meaning |
|---|---|---|
| `title` | needed | Full name of the course or certificate |
| `short` | needed by some themes | Compact name |
| `issuer` | needed by Swiss | Who issued it |
| `date` | required, `YYYY-MM` | Used for the Dashboard timeline and Bento year |
| `date_label` | needed | Display date, e.g. "Nov 2022" |
| `note` | needed (use `null` if none) | e.g. "85%" |

## `site.json`

Settings that rarely change. **Do not edit without the owner's agreement.**

| Field | Meaning |
|---|---|
| `title_suffix`, `description` | `<title>` suffix and meta description |
| `base_url` | Public address; used in the canonical link |
| `fallback_theme` | Theme rendered at `/`; must exist and be in rotation |
| `session_key` | Browser storage key for the chosen theme (`vp-theme`) |
| `output_dir` | Where pages are written, relative to `site-src/`. `..` means the repo root; `dist` means a local preview folder |
| `passthrough`, `passthrough_from` | Folders the build keeps or copies unchanged (`inbox-tracker`, `pdf`) |
| `banned_file` | Name of the local private-strings file (`.banned.json`) |

## `.banned.json` (local only)

A JSON list of strings that must never appear in any built page (a phone number, an address, an employer name). It is gitignored on purpose. If it is missing the privacy test is skipped; ask the owner for it rather than reconstructing it.

## Adding a field

1. Add it to the data, then read it in a theme (`{{ project.new_field }}`).
2. Every project (or every entry) that a theme reads must have it, because strict mode fails on a missing field.
3. If it must always be present, add it to `validate_data` and add a test.
4. Rerun `python site-src/scripts/field_usage.py --write` so [FIELD-USAGE.md](FIELD-USAGE.md) stays true, and update this document.
