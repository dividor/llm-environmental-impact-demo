# What is the environmental impact of your LLM?

An interactive tour of [EcoLogits](https://ecologits.ai), the open-source Python library that estimates the energy, greenhouse gas emissions and water behind a call to a large language model.

Pick a task (an average answer, an email, a five-page report, an image, a video), how many times it is done and the country where the model runs. The page then shows EcoLogits' estimate for each model as a range, from its lowest result to its highest, with every step of the sum and a link to where each figure can be checked. It also shows two things EcoLogits doesn't do on its own: estimating models it has no figures for, and open models you run yourself.

> The article this page goes with is not published yet. The page is independent: it is not affiliated with EcoLogits or endorsed by it.

## Build the page

Requires Git and [uv](https://docs.astral.sh/uv/). The repository selects Python 3.12.

```bash
uv sync --locked
uv run build-demo
```

This writes `outputs/demo/index.html`, a single file with its figures, fonts, styles and script inside it. Open it in a browser. It loads nothing from anywhere else.

Every figure comes from EcoLogits 0.12.0 when the page is built. The page itself does only arithmetic. EcoLogits' estimate grows in a straight line with the number of output tokens, so the build runs EcoLogits at 0 and 1,000 tokens for each model, checks the line at three more counts, and the page reads the figures for any count off that line. Greenhouse gas and water also depend on the country, so the build checks the page's sum against EcoLogits for every model in every country it offers, and stops if any differs.

## Check the sources

```bash
uv run check-links
```

This fetches every page the demo links to and stops with an error when one has gone or no longer says what the demo says it does. It covers EcoLogits' documentation and files, the source of each task's token count, each image model's token count on its maker's page, the everyday comparisons (a car's distance, a light bulb's time) and each cloud's list of regions. It needs the network and takes a minute or two.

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
| The built page | `outputs/demo/index.html` |

## Tests and checks

```bash
uv run pre-commit install
uv run pre-commit run --all-files
uv run pytest
npm test
```

The Python tests run offline. They include the page's own script, run in Node on the built figures and compared with EcoLogits asked directly. `npm test` checks the page's arithmetic on made-up figures small enough to check by hand; it needs Node.js 22 or newer and installs nothing. CI runs all of these, rebuilds the page and requires it to match the committed one byte for byte, scans the dependencies for known vulnerabilities, and scans the code and history for secrets. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licenses

The code is MIT licensed. EcoLogits is MPL-2.0. Open Sans and Poppins are embedded under the SIL Open Font License; the license texts are in `assets/fonts/`. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
