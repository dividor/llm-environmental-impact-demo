"""The estimates the page shows are EcoLogits' own, and each one is a straight line in output tokens."""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest

from llm_impact_demo import estimates
from llm_impact_demo.catalog import StandIn, internal_provider
from llm_impact_demo.estimates import (
    STEP_NAMES,
    Estimate,
    check_place,
    describe_stand_in,
    describe_zone,
    estimate,
    find_model,
    image_model_names,
    parameters,
    reported,
    step_lines,
    steps,
)
from llm_impact_demo.ranges import as_range

GPT_4O = StandIn("GPT-4o", "openai", "gpt-4o")
LLAMA_8B = StandIn("Llama 3.1 8B Instruct", "huggingface_hub", "meta-llama/Meta-Llama-3.1-8B-Instruct")


def test_a_single_figure_becomes_a_range_with_two_equal_ends():
    assert as_range(3) == (3.0, 3.0)


def test_a_range_keeps_its_two_ends():
    assert as_range(SimpleNamespace(min=1, max=2.5)) == (1.0, 2.5)


def test_the_hosting_service_is_mapped_to_the_name_ecologits_uses_inside():
    assert internal_provider(StandIn("Gemini", "google", "gemini-2.5-flash")) == "google_genai"
    assert internal_provider(LLAMA_8B) == "huggingface_hub"


def test_a_model_ecologits_does_not_list_is_refused():
    with pytest.raises(ValueError, match="EcoLogits has no model"):
        find_model(StandIn("Nothing", "openai", "no-such-model"))


def test_a_dense_model_has_the_same_active_and_total_parameters():
    active, total = parameters(SimpleNamespace(architecture=SimpleNamespace(parameters=8)))
    assert (active, total) == (8, 8)


def test_a_mixture_of_experts_model_keeps_active_and_total_apart():
    found = SimpleNamespace(architecture=SimpleNamespace(parameters=SimpleNamespace(active=5, total=20)))
    assert parameters(found) == (5, 20)


def test_an_answer_with_errors_is_refused():
    with pytest.raises(ValueError, match="gave no estimate for a-model"):
        reported(SimpleNamespace(errors=["no such model"]), "a-model")


def test_an_answer_with_a_figure_missing_is_refused():
    figure = SimpleNamespace(value=1.0)
    impacts = SimpleNamespace(errors=None, energy=figure, gwp=None, wcf=figure)
    with pytest.raises(ValueError, match="left out a figure for a-model"):
        reported(impacts, "a-model")


def test_a_complete_answer_gives_the_three_figures_as_ranges():
    impacts = SimpleNamespace(
        errors=None,
        energy=SimpleNamespace(value=SimpleNamespace(min=1, max=2)),
        gwp=SimpleNamespace(value=0.5),
        wcf=SimpleNamespace(value=3),
    )
    assert reported(impacts, "a-model") == Estimate((1.0, 2.0), (0.5, 0.5), (3.0, 3.0))


def test_a_range_from_the_calculation_is_refused_where_one_figure_is_expected():
    with pytest.raises(TypeError, match="expects a single figure"):
        estimates._single(SimpleNamespace(min=1, max=2))


@pytest.mark.parametrize("stand_in", [GPT_4O, LLAMA_8B], ids=["hosted", "open"])
def test_a_longer_answer_uses_more_energy(stand_in):
    short = estimate(stand_in, 100, None)
    long = estimate(stand_in, 1000, None)
    assert 0 < short.energy_kwh[0] <= short.energy_kwh[1]
    assert long.energy_kwh[0] > short.energy_kwh[0]
    assert long.energy_kwh[1] > short.energy_kwh[1]


def test_the_country_changes_greenhouse_gas_and_water_but_not_energy():
    france = estimate(GPT_4O, 500, "FRA")
    india = estimate(GPT_4O, 500, "IND")
    assert france.energy_kwh == india.energy_kwh
    assert france.gwp_kgco2eq != india.gwp_kgco2eq
    assert france.water_l != india.water_l


@pytest.mark.parametrize("stand_in", [GPT_4O, LLAMA_8B], ids=["hosted", "open"])
def test_the_line_read_at_another_token_count_is_ecologits_own_estimate(stand_in):
    """The page stores two points of each line. Read at 800 tokens, the line must give EcoLogits' figure."""
    lines = step_lines(stand_in)
    theirs = estimate(stand_in, 800, None)
    for at, end in enumerate(("low", "high")):
        base, per_token = lines[end]["energy_kwh"]
        assert math.isclose(base + per_token * 800, theirs.energy_kwh[at], rel_tol=1e-9)
        base, per_token = lines[end]["gwp_kg"]
        assert math.isclose(base + per_token * 800, theirs.gwp_kgco2eq[at], rel_tol=1e-9)
        base, per_token = lines[end]["water_l"]
        assert math.isclose(base + per_token * 800, theirs.water_l[at], rel_tol=1e-9)


def test_every_step_the_page_itemizes_has_a_line_at_both_ends():
    lines = step_lines(GPT_4O)
    assert set(lines["low"]) == set(STEP_NAMES) == set(lines["high"])
    assert len(lines["gpu_count"]) == 2


def test_the_energy_of_the_chips_and_servers_is_less_than_the_total_with_cooling():
    itemized = steps(GPT_4O, 500, 0)
    assert 0 < itemized["gpus_kwh"] + itemized["server_kwh"] < itemized["energy_kwh"]


def test_the_pages_sum_for_a_country_is_checked_against_ecologits():
    check_place(GPT_4O, "FRA")


def test_a_country_whose_sum_differs_from_ecologits_stops_the_build(monkeypatch):
    wrong = Estimate((1.0, 1.0), (1.0, 1.0), (1.0, 1.0))
    monkeypatch.setattr(estimates, "estimate", lambda stand_in, tokens, zone: wrong)
    with pytest.raises(ValueError, match="is not EcoLogits' figure"):
        check_place(GPT_4O, "FRA")


def test_a_country_is_described_by_its_electricity_and_where_to_check_it():
    france = describe_zone("FRA")
    assert france["gwp_kg_per_kwh"] > 0
    assert france["water_l_per_kwh"] > 0
    assert isinstance(france["world_water"], bool)
    assert "electricity_mixes.json#L" in france["source_url"]


def test_a_country_ecologits_has_no_electricity_for_is_refused():
    with pytest.raises(ValueError, match="no electricity mix"):
        describe_zone("XXX")


def test_a_model_is_described_by_the_figures_ecologits_uses_for_it():
    described = describe_stand_in(GPT_4O)
    assert described["ecologits_id"] == "openai/gpt-4o"
    assert described["active_b"][0] <= described["active_b"][1]
    assert described["pue"][0] >= 1
    assert "models.json#L" in described["model_url"]
    assert "tracers/utils.py#L" in described["settings_url"]


def test_ecologits_image_models_are_found_by_name():
    names = image_model_names()
    assert names
    assert all("image" in name for name in names)
