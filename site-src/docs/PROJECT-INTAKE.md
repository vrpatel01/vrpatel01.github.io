# Add this project to my portfolio

Start in the **project you want to feature**, not in the portfolio. Paste this into its coding session:

```text
Add or update this project's entry in my portfolio. Follow the workflow in
the sibling vrpatel01.github.io checkout at site-src/docs/PROJECT-INTAKE.md.
Prepare a local commit for review; do not publish.
```

## Workflow for the project session

1. **Identify the two repositories.** Use the current project's Git root as the source. Look for `vrpatel01.github.io` beside that root and verify its `origin` is `vrpatel01/vrpatel01.github.io` on GitHub (SSH or HTTPS). If the target is missing, inaccessible or ambiguous, do not edit another checkout: return the handoff below instead. Read the source project's instructions and the portfolio's `AGENTS.md`, [updating runbook](UPDATING.md), `site-src/AGENTS.md` and [data reference](DATA-REFERENCE.md).
2. **Read the source; write only in the portfolio.** Use the README to identify the problem and intended audience, then verify the implementation, tests, release status and one meaningful engineering decision. Distinguish built features from the roadmap. Check what the public-facing project name may reveal. Do not copy code, screenshots, logs, contact details, employer/client names, credentials or private URLs. Do not send private repository details to external services for verification.
3. **Prepare the entry.** Write a one-sentence summary (maximum 160 characters), a short body explaining what it does and how it works, and tags for tools actually used. Use `active` or `in_progress` and an evidenced year. Omit optional dates or metrics rather than guessing. For each numerical claim, remeasure it and supply a date and a public-safe, reproducible source description in `facts.json`. Link only owner-approved URLs confirmed accessible without signing in; otherwise use `links: []`. If a required fact or permission is missing, return a draft and identify what is needed.
4. **Apply only this project's changes.** Start a `content/<project-id>` branch from current portfolio `main`. Preserve ongoing work; use a separate worktree if needed rather than switching someone else's branch. Match an existing entry by stable ID, checking title or approved links for renames. Update it in place; do not duplicate it, delete other entries or change the featured project. For a new entry use `featured: false`, `related: []` unless a relationship is evidenced, and the ordering and project-count limit in the runbook. Do not change themes, deployment settings, `pdf/` or `inbox-tracker/`.
5. **Verify and stop locally.** Follow the runbook's build, unit and browser checks from the portfolio root. Inspect the built summary at phone and desktop widths; the current six themes do not display the longer `body`, so the summary must stand on its own. A skipped privacy check is not a pass. Review the diff, commit the data and matching generated pages together, and report branch, commit, evidence for each claim, omitted links and checks run or skipped. If the entry already matches, report no change. Do not push either repository or publish without a new, explicit instruction for this update.

## Handoff if the portfolio is unavailable

Return the proposed `projects.json` object and optional `facts.json` entries in the shapes in the [data reference](DATA-REFERENCE.md). Underneath, list the evidence for each claim, the checks actually run, and anything awaiting approval. Keep the whole handoff safe to share publicly. The owner can paste it into a portfolio session with: **“Apply this project handoff using the updating runbook. Prepare a local review commit; do not publish.”**
