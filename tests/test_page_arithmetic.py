"""The page's own script, run in Node, gives EcoLogits' figures.

The build stores each estimate as a straight line, and the page's script reads the lines. This runs
that script on the built data, for models, token counts and countries the build stored no figure
for, and compares what it gives with EcoLogits asked directly.
"""

from __future__ import annotations

import json
import math
import subprocess
from typing import Any

import pytest

from llm_impact_demo.build import WEB
from llm_impact_demo.catalog import MODELS, VIDEO_REQUEST
from llm_impact_demo.estimates import Estimate, estimate
from llm_impact_demo.video import video_estimate

# Asks the page's script for the lowest and highest estimate of each case, in Wh, grams and mL.
_ASK = """
const demoFigures = require(process.argv[1]);
const {zones, cases} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const figures = demoFigures(zones);
const answers = cases.map(({model, zone, tokens}) => ['energy', 'gwp', 'water'].map(measure => {
  const found = figures.estimate(model, zone, measure, tokens);
  return [found.low, found.high];
}));
console.log(JSON.stringify(answers));
"""
# The build keeps seven digits of each figure, so the page's sums agree with EcoLogits to about six.
_TOLERANCE = 1e-5


def _page_answers(page_data: dict[str, Any], cases: list[dict[str, Any]]) -> list[list[list[float]]]:
    payload = json.dumps({"zones": page_data["zones"], "cases": cases})
    result = subprocess.run(
        ["node", "-e", _ASK, str(WEB / "figures.js")],
        input=payload,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def _spanned(found: list[Estimate]) -> list[tuple[float, float]]:
    """The lowest and highest of several estimates, in Wh, grams and mL as the page shows them."""
    return [
        (min(e.energy_kwh[0] for e in found) * 1000, max(e.energy_kwh[1] for e in found) * 1000),
        (min(e.gwp_kgco2eq[0] for e in found) * 1000, max(e.gwp_kgco2eq[1] for e in found) * 1000),
        (min(e.water_l[0] for e in found) * 1000, max(e.water_l[1] for e in found) * 1000),
    ]


@pytest.mark.parametrize(("tokens", "zone"), [(215, "default"), (640, "FRA"), (12345, "IND"), (1, "WOR")])
def test_the_pages_script_gives_ecologits_figures_for_every_text_model(page_data, tokens, zone):
    cases = [{"model": model, "zone": zone, "tokens": tokens} for model in page_data["models"]]
    answers = _page_answers(page_data, cases)
    assert len(answers) == len(MODELS)
    for model, answer in zip(MODELS, answers, strict=True):
        place = None if zone == "default" else zone
        theirs = _spanned([estimate(stand_in, tokens, place) for stand_in in model.stand_ins])
        for (low, high), (their_low, their_high) in zip(answer, theirs, strict=True):
            assert math.isclose(low, their_low, rel_tol=_TOLERANCE), model.label
            assert math.isclose(high, their_high, rel_tol=_TOLERANCE), model.label


@pytest.mark.parametrize("zone", ["default", "DEU"])
def test_the_pages_script_gives_ecologits_figures_for_every_video_model(page_data, zone):
    cases = [{"model": model, "zone": zone, "tokens": 0} for model in page_data["video_models"]]
    answers = _page_answers(page_data, cases)
    assert answers
    for model, answer in zip(page_data["video_models"], answers, strict=True):
        place = None if zone == "default" else zone
        theirs = _spanned([video_estimate(model["id"], VIDEO_REQUEST, place)])
        for (low, high), (their_low, their_high) in zip(answer, theirs, strict=True):
            assert math.isclose(low, their_low, rel_tol=_TOLERANCE), model["label"]
            assert math.isclose(high, their_high, rel_tol=_TOLERANCE), model["label"]
