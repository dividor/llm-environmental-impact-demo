# What is the environmental impact of your LLM?

An interactive tour of [EcoLogits](https://ecologits.ai), the open-source Python library that estimates the energy, greenhouse gas emissions and water behind a call to a large language model.

Pick a task (an average answer, an email, a chatbot conversation, a five-page report, an image, a video), how many times it is done and the electricity grid to assume. The page then shows a rough estimate from EcoLogits for each model as a range, from its lowest result to its highest, with every step of the sum and a link to where each figure can be checked. It also shows two things EcoLogits doesn't do on its own: estimating models it has no figures for, and open models you run yourself.

> The article this page goes with is not published yet. The page is independent: it is not affiliated with EcoLogits or endorsed by it.

## Build the page

Requires Git and [uv](https://docs.astral.sh/uv/). The repository selects Python 3.12.

```bash
uv sync --locked
uv run build-demo
```

This writes `outputs/demo/index.html`, a single file with its figures, fonts, styles and script inside it. Open it in a browser. It loads nothing from anywhere else.

Every figure comes from EcoLogits 0.12.0 when the page is built. The page itself does only arithmetic. EcoLogits' estimate grows in a straight line with the number of output tokens, so the build runs EcoLogits at 0 and 1,000 tokens for each model, checks the line at three more counts, and the page reads the figures for any count off that line. A conversation is several requests, so the page reads the line once for each answer and adds the results. Greenhouse gas and water also depend on the country, so the build checks the page's sum against EcoLogits for every model in every country it offers, and stops if any differs.

## Check the sources

```bash
uv run check-links
```

This fetches every page the demo links to and stops with an error when one has gone or no longer says what the demo says it does. It covers EcoLogits' documentation and files, the source of each task's token count, each image model's token count on its maker's page, the everyday comparisons (a car's distance, a light bulb's time) and each cloud's list of regions. It needs the network and takes a minute or two.

## Keep it up to date

EcoLogits adds models, drops models and revises its figures with each release, and the pages this one links to change without notice.

```bash
uv run update-report
```

This says, in plain English, what changed since the page was last built: models that EcoLogits added, removed or changed, data-center and electricity figures that moved, the rows of the page whose figures moved (before and now), whether the page still builds, whether a newer EcoLogits is out, and which sources failed their check. It names what the page uses and only counts the rest. It exits with 0 when there is nothing to do and with 3 when something needs a look. Add `--skip-source-check` or `--skip-release-check` to leave out the parts that need the network.

It compares against `data/ecologits_snapshot.json`, which records every model, setting and country in EcoLogits' data, and the figures of each row of the page, one entry to a line. To take a new EcoLogits:

```bash
uv add "ecologits==X.Y.Z"
uv run build-demo
uv run update-report
uv run update-report --write-snapshot
```

The last command records the present state as the new starting point, once the changes have been read. Commit the page and the snapshot together.

On GitHub, `.github/workflows/weekly-update.yml` does this every Monday. A newer EcoLogits becomes a pull request that holds the rebuilt page and the new snapshot, with the report as its description. A source that fails its check fails the run, and the report is the run's summary.

## Where things are

| What | Where |
|---|---|
| The models the page shows, and the stand-ins for models EcoLogits lacks | `src/llm_impact_demo/catalog.py` |
| The tasks and their token counts | `data/sample_requests.toml` |
| The countries and the cloud-region lists | `src/llm_impact_demo/places.py` |
| EcoLogits' estimates as straight lines, and the checks on them | `src/llm_impact_demo/estimates.py`, `video.py` |
| Links into EcoLogits' documentation and files | `src/llm_impact_demo/sources.py` |
| The page: template, styles, script and its arithmetic | `web/demo.html`, `demo.css`, `demo.js`, `figures.js` |
| The build and the source checker | `src/llm_impact_demo/build.py`, `check_links.py` |
| The update report, and the snapshot it compares against | `src/llm_impact_demo/updates.py`, `data/ecologits_snapshot.json` |
| The built page | `outputs/demo/index.html` |

## Tests and checks

```bash
uv run pre-commit install
uv run pre-commit run --all-files
uv run pytest
npm test
```

The Python tests run offline. They include the page's own script, run in Node on the built figures and compared with EcoLogits asked directly. `npm test` checks the page's arithmetic on made-up figures small enough to check by hand; it needs Node.js 22 or newer and installs nothing. CI runs all of these, rebuilds the page and requires it to match the committed one byte for byte, does the same for the snapshot, scans the dependencies for known vulnerabilities, and scans the code and history for secrets. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licenses

The code is MIT licensed. EcoLogits is MPL-2.0. Open Sans and Poppins are embedded under the SIL Open Font License; the license texts are in `assets/fonts/`. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
