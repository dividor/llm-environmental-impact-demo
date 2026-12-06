# Contributing

## Requirements for every change

1. **Pre-commit hooks pass** (`uv run pre-commit run --all-files`). Do not use `git commit --no-verify`.
2. **Tests pass** (`uv run pytest` and `npm test`). New functions come with unit tests, which exercise the real code
   on small inputs and need no network or credentials.
3. **No suppressions.** Do not add `# noqa`, `# type: ignore`, `# nosec` or exclusions to pass a check: fix the code.
4. **No silent fallbacks.** A missing input or a failed check raises; it never quietly substitutes a default.
5. **No secrets or credentials.** `detect-secrets` and `gitleaks` run on every commit. Never commit `.env`.
6. **Commit messages** follow [Conventional Commits](https://www.conventionalcommits.org/).
7. **Changes go on a feature branch** and reach `main` through a pull request.

## Set-up

```bash
uv sync --locked
uv run pre-commit install
uv run pytest
npm test
```

`npm test` uses Node.js 22 or newer and its built-in test runner. There are no npm dependencies and no install step.

## Rules for the page's figures

- **Every figure comes from EcoLogits or a linked source.** Nothing is typed in from memory. A count copied from a
  maker's page goes in `catalog.py` with the address of that page and the words on it that give the count, so
  `uv run check-links` can read the page again and stop when they have gone.
- **The page does only arithmetic.** The build asks EcoLogits for each figure and checks that the page's sums give
  the same answer. If you add a step to the page's arithmetic (`web/figures.js`), add the matching check to the
  build and a test.
- **A model EcoLogits doesn't list needs a stand-in and a reason.** Say in its `assumption` which models it is
  estimated from and why, and cite the source. Each stand-in is a claim that readers will take as fact.
- **Rebuild and commit the page.** Run `uv run build-demo` after any change to the data, the catalog or `web/`, and
  commit `outputs/demo/index.html` with it. CI rebuilds the page and fails if it differs.
- **Record the snapshot.** `data/ecologits_snapshot.json` records what the page was built from: EcoLogits' data
  and each row's figures. After a change to the catalog, the tasks or the EcoLogits version, read
  `uv run update-report`, then run `uv run update-report --write-snapshot` and commit the snapshot with the page.
  CI takes the snapshot again and fails if it differs.
- **Look at the page.** Check a change at a phone width (390 px) and a desktop width (1440 px). Controls stay at
  least 24 px square and visible text at least 12 px.

## What the hooks do

- **Formatting and linting:** `ruff format` and `ruff check` (line length 110)
- **Types:** `mypy` on `src/`
- **Security:** `bandit` on `src/` and `scripts/` (medium and high severity fail)
- **Secrets:** `detect-secrets` against `.secrets.baseline`, and `gitleaks`
- **File hygiene:** whitespace, line endings, YAML, JSON and TOML syntax, merge markers, files over 2 MB
- **Code metrics:** `scripts/quality/code_metrics.py` fails any file rated bad

| Metric | Good | Okay | Bad (fails) |
|---|---|---|---|
| Cyclomatic (per function, file maximum; Python and the page's scripts) | 1–10 | 11–20 | 21 and over |
| Cognitive (per function, file maximum; Python) | 0–10 | 11–20 | 21 and over |
| Maintainability index (per file; Python) | ≥ 20 | 10–19 | under 10 |

When a function is rated bad, split it into smaller named steps rather than adding an exclusion. If
`detect-secrets` flags a value that is not a secret, such as a pinned commit or a checksum, update the baseline with
`uv run detect-secrets scan --baseline .secrets.baseline` and check what it added.

## CI

`.github/workflows/ci.yml` runs on pull requests and pushes to `main`, and can be started by hand:

- **code-quality:** `uv sync --locked`, then all the pre-commit hooks on every file
- **tests:** `uv run pytest` and `npm test`, then a check that the page rebuilt from this repository is the
  committed one, byte for byte, and that the snapshot taken again is the committed one
- **security-scan:** `pip-audit` on the locked dependencies, `bandit`, and `gitleaks` over the history
- **sbom:** a CycloneDX bill of materials of the locked dependencies, kept with the run

Dependabot opens monthly update pull requests for Python dependencies and GitHub Actions. It leaves EcoLogits
alone, because a new EcoLogits changes the page's figures and needs the page rebuilt with it.

`.github/workflows/weekly-update.yml` takes care of EcoLogits. Every Monday, and when started by hand, it runs
`uv run update-report`:

- **A newer EcoLogits is out:** it installs the release, rebuilds the page, records the new snapshot and opens a
  pull request from `update/ecologits-X.Y.Z` with the report as its description, then starts CI on that branch.
  If the page cannot be built with the release, the pull request holds only the new version, and the report says
  what stops the build. While that branch exists, later runs do not open another.
- **Anything else needs a look**, such as a source that no longer says what the page says: the run fails, and the
  report is its summary.
- **Nothing changed:** the run passes.

The pull request needs the repository setting "Allow GitHub Actions to create and approve pull requests".

## What stays out of Git

Article drafts live in `blog/`, which is ignored. So are `.env` files, virtual environments and caches.
