# ADR-004: The site scales to many projects

- **Status:** Accepted and implemented, 2026-12-03.
- **Context:** The owner said many more projects will be shown. Until then the runbook said to ask before going past six, Bento gave each project id its own fixed grid area (a new id fell onto a row of its own and left a gap), and the Dashboard timeline stopped at 2026 with every project drawn on one row.
- **Decision:**
  1. **There is no project limit.** The "ask first beyond six" rule is removed. Every project is shown in every theme, newest first, as the data file orders them.
  2. **Bento flows.** Projects sit in their own grid (`.plist`, four columns, two on tablet, one on a phone) and fill it in order, with `grid-auto-flow: dense` closing gaps. The big number tile is the first cell. A tile that has an image spans two columns and two rows (a full row on a tablet). There is no per-project CSS any more.
  3. **Dashboard timeline grows.** The scale starts in 2020 and ends in the year of the latest date in the data, and every project with dates gets its own row, so later years and many projects stay on the chart.
  4. **Larger project titles** in every theme, and in the details card, so a name reads first.
  5. **A stress check.** `python site-src/scripts/check_browser.py --stress N` builds N projects in memory (copies of the real ones, with images, long titles and dates into 2027 and 2028) and runs the whole browser check on them. A unit test (`tests/test_many_projects.py`) renders 16 projects in every theme and checks that Bento has no per-project area and that the timeline reaches 2028.
- **Consequences:** a long list means a long page; the other themes were already lists or boards that grow with their content. A project row in the Dashboard timeline adds 22 px. If the list ever outgrows one page, grouping or filtering is the next step (write a new ADR).
- **Checked:** 14 projects in every theme at 390 and 1440 px with no sideways scrolling (browser check with `--stress 14`).
