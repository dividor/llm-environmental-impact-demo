"""The page is built from EcoLogits' figures, and the committed page is the one this code builds."""

from __future__ import annotations

import re
import shutil
from importlib.metadata import version

import pytest
import tiktoken

from llm_impact_demo import build
from llm_impact_demo.build import (
    OUTPUT,
    TOKENIZER,
    WEB,
    _page_link,
    _range_text,
    _round,
    load_requests,
    render,
    stand_in_seconds,
    task_sources,
    token_pieces,
)
from llm_impact_demo.catalog import IMAGE_MODELS, MODELS
from llm_impact_demo.estimates import STEP_NAMES


@pytest.fixture(scope="module")
def encoding() -> tiktoken.Encoding:
    return tiktoken.get_encoding(TOKENIZER)


def test_the_token_pieces_rebuild_the_text(encoding):
    text = "Blot, don't rub. Press a clean white cloth onto the stain."
    pieces = token_pieces(encoding, text)
    assert "".join(pieces) == text
    assert len(pieces) == len(encoding.encode(text))


def test_a_character_split_between_tokens_stays_in_one_piece(encoding):
    text = "A thumbs-up 👍🏽 and a café."
    pieces = token_pieces(encoding, text)
    assert "".join(pieces) == text
    assert len(pieces) <= len(encoding.encode(text))


def test_a_figure_is_kept_to_seven_digits():
    assert _round(1.23456789e-5) == 1.234568e-05
    assert _round(0.5) == 0.5


def test_a_setting_is_written_as_one_figure_or_as_its_range():
    assert _range_text(1.2, 1.2) == "1.2"
    assert _range_text(1.1, 1.3) == "1.1 to 1.3"


def test_each_task_asks_about_the_number_of_tokens_its_source_gives(encoding):
    requests = load_requests(encoding)
    assert requests[0]["id"] == "average"
    assert all(request["output_tokens"] > 0 for request in requests)
    assert all(request["turns"] for request in requests)


def test_each_answer_of_a_task_is_a_request_of_its_own(encoding):
    requests = {request["id"]: request for request in load_requests(encoding)}
    assert all(request["calls"] == len(request["turns"]) for request in requests.values())
    assert requests["average"]["calls"] == 1
    assert requests["chat"]["calls"] == 3


def test_an_example_of_the_wrong_length_stops_the_build(encoding, monkeypatch):
    task = {
        "id": "short",
        "label": "Short",
        "plural": "shorts",
        "tokens": 500,
        "basis": [],
        "example": "",
        "turn": [{"prompt": "Hello?", "answer": "Hello."}],
    }
    monkeypatch.setattr(build, "_tasks", lambda: [task])
    with pytest.raises(ValueError, match="The example for the task short is 2 tokens long, not 500"):
        load_requests(encoding)


def test_every_task_source_is_a_link_with_a_count():
    sources = task_sources()
    assert sources
    assert all(tokens > 0 and link.startswith("https://") for tokens, link in sources)


def test_the_page_data_names_the_ecologits_version_it_was_built_with(page_data):
    assert page_data["ecologits_version"] == version("ecologits")


def test_every_model_on_the_page_carries_a_line_for_every_step(page_data):
    assert len(page_data["models"]) == len(MODELS)
    assert len(page_data["image_models"]) == len(IMAGE_MODELS)
    for model in (*page_data["models"], *page_data["image_models"]):
        for stand_in in model["stand_ins"]:
            assert set(stand_in["steps"]["low"]) == set(STEP_NAMES) == set(stand_in["steps"]["high"])


def test_every_model_runs_in_a_country_the_page_lists(page_data):
    codes = {region["code"] for region in page_data["regions"]}
    assert set(page_data["zones"]) == codes
    models = (*page_data["models"], *page_data["image_models"], *page_data["video_models"])
    assert {stand_in["default_zone"] for model in models for stand_in in model["stand_ins"]} <= codes


def test_a_video_has_one_figure_for_each_step(page_data):
    assert page_data["video_models"]
    for model in page_data["video_models"]:
        for end in ("low", "high"):
            assert all(per_token == 0 for _, per_token in model["stand_ins"][0]["steps"][end].values())


def test_the_page_starts_on_the_world_average_and_reads_no_time_zone(page_data):
    assert "time_zones" not in page_data
    page = render(page_data)
    assert "zone: WORLD," in page
    assert "timeZone" not in page


def test_the_video_is_a_length_veo_is_sold_in(page_data):
    video = page_data["requests"][-1]
    assert (video["kind"], video["seconds"]) == ("video", 8)
    assert "google/veo-3.1" in {model["id"] for model in page_data["video_models"]}
    # The page's example code asks EcoLogits for the same video.
    assert f"duration={video['seconds']}," in render(page_data)


def test_the_time_a_stand_in_takes_is_worked_out_from_its_own_figures(page_data):
    lite = next(model for model in page_data["image_models"] if model["label"] == build.SPEED_EXAMPLE)
    [stand_in] = lite["stand_ins"]
    base, per_token = stand_in["steps"]["low"]["seconds"]
    seconds = round(base + per_token * lite["image_tokens"])
    assert stand_in_seconds(page_data, build.SPEED_EXAMPLE) == f"about {seconds} seconds"
    assert f"taking about {seconds} seconds to write" in render(page_data)


def test_a_stand_in_that_can_be_slower_or_faster_gives_a_range_of_seconds():
    steps = {"low": {"seconds": [1.0, 0.004]}, "high": {"seconds": [2.0, 0.007]}}
    data = {"image_models": [{"label": "A model", "image_tokens": 1000, "stand_ins": [{"steps": steps}]}]}
    assert stand_in_seconds(data, "A model") == "5 to 9 seconds"


def test_a_stand_in_the_page_does_not_have_stops_the_build(page_data):
    with pytest.raises(ValueError, match="0 image models called 'No such model'"):
        stand_in_seconds(page_data, "No such model")


def test_every_link_the_template_asks_for_is_one_the_page_has(page_data):
    template = (WEB / "demo.html").read_text(encoding="utf-8")
    names = set(re.findall(r"\{\{LINK:(\w+)\}\}", template))
    assert names
    for name in names:
        assert _page_link(page_data, name).startswith("https://")


def test_a_link_the_page_does_not_have_is_refused(page_data):
    with pytest.raises(ValueError, match="asks for a link named 'nowhere'"):
        _page_link(page_data, "nowhere")


def test_the_rendered_page_has_no_placeholder_left(page_data):
    page = render(page_data)
    assert "{{" not in page
    assert "__DEMO_DATA__" not in page
    assert page.count("<script") == 1


def test_the_committed_page_is_the_one_this_code_builds(page_data):
    assert render(page_data) == OUTPUT.read_text(encoding="utf-8")


def test_a_template_without_a_placeholder_stops_the_build(page_data, monkeypatch, tmp_path):
    web = tmp_path / "web"
    shutil.copytree(WEB, web)
    template = web / "demo.html"
    template.write_text(template.read_text(encoding="utf-8").replace("{{STYLE}}", ""), encoding="utf-8")
    monkeypatch.setattr(build, "WEB", web)
    with pytest.raises(ValueError, match=re.escape("The template has no {{STYLE}}")):
        render(page_data)
