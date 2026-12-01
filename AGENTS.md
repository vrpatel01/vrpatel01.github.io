# vrpatel01.github.io (public portfolio)

This repository is served by GitHub Pages. **Pushing `main` publishes the site.** The pages at the repo root are generated from `site-src/`.

Before changing anything, read in this order:

1. [site-src/docs/UPDATING.md](site-src/docs/UPDATING.md) (the runbook: recipes, rules, checks, report format)
2. [site-src/AGENTS.md](site-src/AGENTS.md) (the short rules list)
3. Deeper reference when needed: [site-src/docs/README.md](site-src/docs/README.md) (architecture, data fields, themes, flows, operations)

Five rules that matter most:

- Edit `site-src/data` and `site-src/themes` only. Never hand-edit `index.html` or the theme folders at the root; rebuild with `python site-src/build.py build`.
- Every number needs a date and a source. Do not invent facts. No phone number, address or employer name anywhere.
- Run the tests and commit source and rebuilt pages together.
- Use a branch. Do not push to `main` unless the owner says "publish".
- `inbox-tracker/` and `pdf/` are off limits unless the task is about them.
