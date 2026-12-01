# ADR-001: Separate data from themes, build statically, land on a random theme

- **Status:** Accepted for the prototype (2026-11-17), owner approved "go"
- **Context:** The portfolio was a single HTML5 UP template page last edited in 2023. The owner picked six design directions (Editorial, Bento, Swiss, Dashboard, Repo, Evidence wall) and wants to keep all of them, land visitors on a random one, and add or adapt themes later. Hosting is GitHub Pages, which serves static files only.

## Decision

1. **Content in `data/*.json`, presentation in `themes/<name>/`.** A theme is `theme.json`, `theme.css`, `components.html` (Jinja macros with a required set) and `layout.html`. The same data renders in every theme.
2. **Static build at author time** (`python build.py`, Python + Jinja2, `StrictUndefined`). Each theme gets its own URL; `/` is a complete page in a fallback theme.
3. **Random landing in the browser:** an inline script at `/` picks a weighted random theme from those with `in_rotation: true`, stores it in `sessionStorage`, and redirects. `?theme=` overrides it. The fallback page and the plain-link theme menu keep the site usable without JavaScript.
4. **Facts are first-class data** (`facts.json`): each number carries `as_of` and `source`, and goes stale after 120 days in tests.
5. **A banned-strings test** keeps phone, address and employer name out of every output page.
6. **New themes are scaffolded out of rotation** and must pass the same contract and browser checks before they are switched on.

## Alternatives considered

- *Client-side rendering from JSON:* crawlers, link previews and no-JS visitors would see an empty page.
- *Random at build time:* only changes per deploy, not per visitor.
- *Random on every page view:* a recruiter returning to the page would see a different site; per-session is steadier.
- *A static site framework (Eleventy, Astro):* more power than six themes need, and a Node toolchain this owner does not otherwise use. Python + Jinja2 matches the other projects.
- *Redirect in place with fetch:* the URL would not identify the theme, so nothing could link to one.

## Consequences

- Editing content means rebuilding and pushing; no editing on github.com alone.
- Every theme is live to some visitors, so each must be complete and tested. Bugs are never "just in one theme".
- Different visitors see different sites; screenshots will not match. There is no analytics, so nothing here claims any theme performs better (consistent with the owner's ADR-008 stance in DAKA: say "not enough yet" until it is true).
- A theme can only use fields in the data; adding a field is a deliberate, data-wide change.
- Shared macro names can shadow context data; themes pass data as macro arguments.

## Open

Deploy method (commit `dist/` vs GitHub Actions), the fallback theme (Editorial for now), placeholder links, and whether `vrpatel01/daka` can be linked.
