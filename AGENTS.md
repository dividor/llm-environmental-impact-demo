# Repository instructions

Work only in this repository for this project. Follow [CONTRIBUTING.md](CONTRIBUTING.md).

## What this is

A single-file interactive page that shows [EcoLogits](https://ecologits.ai)' estimates of the energy, greenhouse
gas and water behind one model answer. `uv run build-demo` writes `outputs/demo/index.html` from EcoLogits' installed
data, `src/llm_impact_demo/`, `data/` and `web/`.

## Rules

- **Never invent or adjust a figure.** Every number on the page comes from EcoLogits at build time or from a linked
  source that `uv run check-links` reads again. If EcoLogits and the page's arithmetic disagree, the build stops:
  find out why; do not loosen the check.
- **A stand-in is a claim.** Do not add or change which models an estimated model rests on without a cited reason
  in its `assumption`, and say so plainly to the owner before it is published.
- **Keep the page self-contained.** No script, font or style from another site, no module scripts, no inline
  `style=` attributes in the template, and no fixed timers (`setInterval`).
- **Write for a first-time reader.** Full sentences, everyday words, US spelling, and every sentence or line of
  visible text starts with a capital letter. Label a control by what it really does.
- **Rebuild and commit the page** with any change that affects it. CI requires the committed page to match.
- **Record the snapshot with it.** Read `uv run update-report`, then run `uv run update-report --write-snapshot`
  and commit `data/ecologits_snapshot.json` with the page. Never edit the snapshot by hand.
- **A new EcoLogits arrives by the weekly workflow's pull request**, with the report of what changed. Read the
  report, and tell the owner which rows moved, before merging it.
- **Verify before calling it done.** Run all pre-commit hooks, `uv run pytest` and `npm test`. For a change to the
  page, open it at 390 px and 1440 px wide and look. Controls stay at least 24 px square, text at least 12 px.
- **No suppression comments, exclusions or ignored checks** to get a change through. No fallbacks: fail loudly.
- **Article drafts stay in ignored `blog/`** and are never published without the owner's request.
- **Changes go on a feature branch** and reach `main` by pull request, with Conventional Commits.
