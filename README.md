# vrpatel01.github.io

Personal portfolio of Vipul Patel, served by GitHub Pages: https://vrpatel01.github.io/

One set of content, six looks. Opening the site lands you on one of six themes at random (Editorial, Bento, Swiss, Dashboard, Repo, Evidence wall); the **Theme** menu in the corner switches or shuffles, and `/?theme=repo` picks one directly.

| Path | What it is |
|---|---|
| `index.html`, `<theme>/` | Built pages (generated, do not edit by hand) |
| `site-src/` | The source: `data/` (content), `themes/` (looks), `build.py`, tests. See [site-src/README.md](site-src/README.md) |
| `inbox-tracker/` | Home, privacy and terms pages for a personal Gmail tool (kept as is) |
| `pdf/` | Papers and certificates linked from the site |

Documentation: [site-src/docs/README.md](site-src/docs/README.md) (architecture, data reference, themes, flows, operations, how to update safely).

Rebuild after changing anything in `site-src/`:

```bash
python site-src/build.py build
python -m unittest discover -s site-src/tests -t site-src
```
