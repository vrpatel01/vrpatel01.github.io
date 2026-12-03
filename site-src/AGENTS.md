# Portfolio site (data + themes)

Framework: vrpatel01/project-framework @ 2026-11-17 (adopted lightly: README, ADR, tests; no Docker or CI yet).

Read `README.md` first. In the live repo this project sits in `site-src/` and builds into the repo root. This file is the short rules list for any AI tool or person changing this project.

## Rules

- **Content goes in `data/`, never in a theme.** Themes may hold design microcopy ("Let's talk about your systems") but never facts, numbers, dates or links.
- **Every number needs `as_of` and `source` in `data/facts.json`.** The tests fail on facts older than 120 days: re-check the number, then update the date.
- **Honesty:** only claim what is evidenced. SQL and JavaScript are not claimed skills. The homelab shows only what is built (no Argo CD, Uptime Kuma or own service as done). Mark unfinished work `in_progress`.
- **Keep out of the output:** phone number, street address and employer name. The list lives in `.banned.json`, which is gitignored on purpose (it must never be committed); a test checks every built page against it. Do not add personal details to commits either.
- **Only link repositories the owner has confirmed are public.** Check before adding a link.
- **`inbox-tracker/` is copied unchanged** (Google OAuth policy pages). A test checks it is byte-identical to the live repo.
- **Do not copy another site's code or assets.** Rebuild designs in our own markup; record the inspiration and licence in `theme.json`.
- Use pronouns they/them or none for the owner in site copy; do not guess.
- The site is live: pushing `main` publishes it. Build, run the tests and the browser checks first.

## Commands

See `README.md`. Before finishing any change: `python build.py build`, `python -m unittest discover -s tests -t .`, and `python scripts/check_browser.py` when markup or CSS changed.

## Documentation

`docs/README.md` is the index (architecture, data reference, themes, flows, operations, runbook). Decisions: `docs/adr/` (ADR-001 data/theme separation; ADR-002 project images, accepted; ADR-003 project details card; ADR-004 many projects).
Keep documents true: a change to code or data rules updates the matching document in the same commit.
