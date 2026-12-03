# Documentation index

Everything about how the portfolio site works. Start with the document that matches what you are about to do.

| I want to... | Read |
|---|---|
| Add or refresh an entry from that project's own session | [PROJECT-INTAKE.md](PROJECT-INTAKE.md) (copy the prompt) |
| Change or add content (a project, a number, a history entry) | [UPDATING.md](UPDATING.md), then [DATA-REFERENCE.md](DATA-REFERENCE.md) |
| Understand how the whole thing fits together | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Follow a process step by step (edit, publish, roll back, refresh numbers) | [FLOWS.md](FLOWS.md) |
| Set up a machine, run commands, fix an error | [OPERATIONS.md](OPERATIONS.md) |
| See the starting defects and first local revamp checkpoint | [2026-12-02 audit](audit/2026-12-02.md) |
| Add, change or adapt a theme | [THEMES.md](THEMES.md) |
| Know which theme reads which field | [FIELD-USAGE.md](FIELD-USAGE.md) (generated) |
| Add images | [UPDATING.md](UPDATING.md), [adr/ADR-002-images.md](adr/ADR-002-images.md) |
| Understand the project details card | [adr/ADR-003-project-details-card.md](adr/ADR-003-project-details-card.md) |
| Know how the site copes with many projects | [adr/ADR-004-many-projects.md](adr/ADR-004-many-projects.md) |
| Know why it is built this way | [adr/ADR-001-data-theme-separation.md](adr/ADR-001-data-theme-separation.md) |

## For AI sessions

Open [UPDATING.md](UPDATING.md) first. It contains a paste-ready prompt, the rules, the recipes and the report format. The repo-root [AGENTS.md](../../AGENTS.md) points to it.

## Keeping these documents true

- Code wins over documents. If they disagree, fix the document in the same commit as the code.
- `FIELD-USAGE.md` is generated: `python site-src/scripts/field_usage.py --write`. A test fails if it is out of date.
- A test fails if a relative link in a document points nowhere.
- A structural change needs a new ADR in `adr/` and a line in this index.

## Documents at a glance

| File | One-line purpose |
|---|---|
| `UPDATING.md` | Runbook and paste-ready prompt for editors |
| `ARCHITECTURE.md` | Layout, build pipeline, page anatomy, random landing, quality gates, security, limits, glossary |
| `DATA-REFERENCE.md` | Every data file and field with rules and where it appears |
| `THEMES.md` | Theme contract, the six themes, adding and adapting themes |
| `FLOWS.md` | Visitor, edit, add project, refresh numbers, theme, publish, rollback, build errors |
| `OPERATIONS.md` | Requirements, set-up, commands, preview, troubleshooting |
| `FIELD-USAGE.md` | Generated field-by-theme table |
| `adr/` | Decision records |
