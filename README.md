# What is the environmental impact of your LLM?

[![The page in use. With Comedy units picked, it moves from energy to greenhouse gas to water, then picks the video task, and the bar for each model is drawn again.](assets/page-in-use.gif)](https://www.astrobagel.com/apps/llm-environmental-impact/)

**[Try the live page](https://www.astrobagel.com/apps/llm-environmental-impact/)**

This is just a fun little project: an interactive tour of [EcoLogits](https://ecologits.ai), the open-source Python library that estimates the energy, greenhouse gas emissions and water behind a call to a large language model. Every figure is a rough estimate under the assumptions the page states, not a measurement.

Pick a task (an average answer, an email, a chatbot conversation, a five-page report, an image, a video), how many times it is done and the electricity grid to assume. The page then shows EcoLogits' estimate for each model as a range, from its lowest result to its highest, with every step of the sum and a link to where each figure can be checked. Read the results in scientific units, in everyday ones (a light bulb's time, a car's distance) or in silly ones (brain power, cow gas, thirsty golden retrievers).

The page also shows two things EcoLogits doesn't do on its own: estimating models it has no figures for, and open models you run yourself.

## Run it yourself

Requires Git and [uv](https://docs.astral.sh/uv/). The repository selects Python 3.12.

```bash
git clone https://github.com/dividor/llm-environmental-impact-demo.git
cd llm-environmental-impact-demo
uv sync --locked
uv run build-demo
```

This writes `outputs/demo/index.html`, a single file with its figures, fonts, styles and script inside it. Open it in a browser. It loads nothing from anywhere else. The built page is also committed, so a fresh clone already holds it.

## How the figures are worked out

Every figure comes from EcoLogits 0.12.0 when the page is built. The page itself does only arithmetic.

- **Text.** EcoLogits' estimate grows in a straight line with the number of output tokens. The build runs EcoLogits at 0 and 1,000 tokens for each model and checks the line at three more counts. The page reads the figures for any count off that line.
- **Conversations.** A conversation is several requests, so the page reads the line once for each answer and adds the results.
- **Countries.** Greenhouse gas and water also depend on the country. The build checks the page's sum against EcoLogits for every model in every country it offers, and stops if any differs.
- **Models EcoLogits doesn't list.** Each is estimated from models EcoLogits does list. The page marks it with ≈ and gives the reason and its sources.
- **Images.** EcoLogits has no method for images, so these figures are this page's own workaround. An image is run through the text estimate, at the number of output tokens its maker publishes for one image.
- **Video.** EcoLogits estimates a video from its resolution and length. The page asks about an 8-second video.

The link in the page's first line, "caveats and assumptions", lists what these figures can and cannot tell you.

## How it stays up to date

EcoLogits adds models, drops models and revises its figures with each release, and the pages this one links to change without notice. Three things on GitHub look after that without anyone starting them.

| What runs | When | What it does |
|---|---|---|
| The weekly update check, `.github/workflows/weekly-update.yml` | Every Monday at 06:17 UTC, or when started by hand from the Actions tab | Looks for a newer EcoLogits, and reads every source of the page again |
| Dependabot, `.github/dependabot.yml` | Once a month | Opens pull requests for newer versions of the other Python packages and of the GitHub Actions |
| CI, `.github/workflows/ci.yml` | On every pull request and every push to `main` | Runs the tests and scans, rebuilds the page and the snapshot, and fails if either differs from the committed one |

### What the weekly check does

It writes a report, in plain English, of what changed since the page was last built. Then one of four things happens.

- **A newer EcoLogits is out.** The check installs it, rebuilds the page, records the new snapshot and opens a pull request from a branch named `update/ecologits-X.Y.Z`. The report is the pull request's description, and CI runs on the branch. While that branch exists, later runs do not open a second pull request.
- **A newer EcoLogits is out, and the page cannot be built with it.** This happens when EcoLogits renames or removes a model the page shows, or adds an image or video model the page has no name for yet. The pull request is still opened. It holds only the new version, and the report says what stops the build.
- **Something else needs a person**, such as a source that has gone or no longer says what the page says. The run fails, and the report is the run's summary.
- **Nothing changed.** The run passes.

The report is also kept with each run, as a download named `update-report`.

### What still needs a person

- **Merging.** Nothing is merged automatically. Someone reads the report and merges the pull request.
- **New text models.** A text model that is new to EcoLogits is named in the report, but it is not added to the page. Adding it is an edit to `src/llm_impact_demo/catalog.py`.
- **EcoLogits itself.** Dependabot leaves EcoLogits alone, because a new EcoLogits changes the page's figures and needs the page rebuilt with it. The weekly check brings it in instead. Dependabot also leaves out major version updates.
- **The live page.** The copy on astrobagel.com is published separately, so it can be behind this repository.

### Setting it up in a copy of this repository

- The weekly check can only open its pull request when the repository setting "Allow GitHub Actions to create and approve pull requests" is on. It is under Settings, Actions, General, Workflow permissions.
- GitHub switches scheduled workflows off in a public repository that has had no activity for 60 days. The weekly check can be switched back on from the Actions tab.

### Doing the same by hand

```bash
uv run update-report
```

This says what changed since the page was last built: models that EcoLogits added, removed or changed, data-center and electricity figures that moved, the rows of the page whose figures moved (before and now), whether the page still builds, whether a newer EcoLogits is out, and which sources failed their check. It names what the page uses and only counts the rest. It exits with 0 when there is nothing to do and with 3 when something needs a look. Add `--skip-source-check` or `--skip-release-check` to leave out the parts that need the network.

It compares against `data/ecologits_snapshot.json`, which records every model, setting and country in EcoLogits' data, and the figures of each row of the page, one entry to a line. To take a new EcoLogits:

```bash
uv add "ecologits==X.Y.Z"
uv run build-demo
uv run update-report
uv run update-report --write-snapshot
```

The last command records the present state as the new starting point, once the changes have been read. Commit the page and the snapshot together.

## Check the sources

```bash
uv run check-links
```

This fetches every page the demo links to and stops with an error when one has gone or no longer says what the demo says it does. It covers EcoLogits' documentation and files, the source of each task's token count, each image model's token count on its maker's page, the everyday comparisons (a car's distance, a light bulb's time) and each cloud's list of regions. It needs the network and takes a minute or two.

## Change the page

To add a task, a model or a country, edit the file named below. Then run `uv run build-demo` and `uv run update-report --write-snapshot`, and commit the page and the snapshot with the change. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules for the page's figures.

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

The Python tests run offline. They include the page's own script, run in Node on the built figures and compared with EcoLogits asked directly. `npm test` checks the page's arithmetic on made-up figures small enough to check by hand; it needs Node.js 22 or newer and installs nothing. CI runs all of these, rebuilds the page and requires it to match the committed one byte for byte, does the same for the snapshot, scans the dependencies for known vulnerabilities, and scans the code and history for secrets.

## Questions and corrections

If a figure looks wrong or a source has moved, please [open an issue](https://github.com/dividor/llm-environmental-impact-demo/issues/new/choose). There is a form for a figure, one for a bug and one for a question. To propose a change, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licenses

The code is MIT licensed. EcoLogits is MPL-2.0. Open Sans and Poppins are embedded under the SIL Open Font License; the license texts are in `assets/fonts/`. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
