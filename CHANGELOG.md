# Changelog

## Unreleased

- Count water in golden retrievers when Comedy units are picked: how many would drink that much in a day,
  at 1.92 liters each, instead of how long one dog takes to drink it.
- Move the everyday units (light-bulb time, car distance, drops to buckets, brain power, cow gas and golden
  retrievers) from the page's script into `web/figures.js`, and test each of them in Node.
- Add `uv run update-report`, which says what changed since the page was last built: models EcoLogits added,
  removed or changed, figures that moved, whether a newer EcoLogits is out and which sources failed their check.
- Record what the page was built from in `data/ecologits_snapshot.json`, which CI checks.
- Add a weekly workflow that opens a pull request with the rebuilt page and the report when a newer EcoLogits
  is out, and fails when a source of the page no longer says what the page says.

## 0.1.0

- Build a single-file interactive page of EcoLogits 0.12.0 estimates for text, image and video models, by task,
  number of times and country, with every step of each sum and a link to where each figure can be checked.
- Estimate models EcoLogits has no figures for from models it does have, with the reason and its sources.
- Check the page's arithmetic against EcoLogits for every model in every country when the page is built.
- Add a source checker that reads every linked page again and stops when one no longer says what the page says.
- Add pre-commit hooks, CI, unit tests in Python and Node, security scans, dependency auditing, an SBOM and
  complexity checks.
