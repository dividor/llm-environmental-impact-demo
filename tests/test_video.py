"""A video's estimate is EcoLogits' own, itemized the way the page shows it."""

from __future__ import annotations

import math

import pytest

from llm_impact_demo import video
from llm_impact_demo.catalog import VIDEO_REQUEST, VideoRequest
from llm_impact_demo.estimates import Estimate
from llm_impact_demo.video import (
    check_video_place,
    describe_video_model,
    frames,
    makes,
    video_estimate,
    video_names,
    video_steps,
)

# A model that EcoLogits lists as able to make the page's video: 8 seconds at 1280 by 720.
KLING = "klingai/kling-v3"
# A model that EcoLogits lists at 5 and 10 seconds only.
KLING_BEFORE = "klingai/kling-v2.6"


def _request(resolution: str, seconds: int) -> VideoRequest:
    return VideoRequest("video", "A video", "videos", "Waves on a beach.", resolution, seconds)


def test_a_longer_video_has_more_frames():
    assert 0 < frames(_request("1280x720", 5)) < frames(_request("1280x720", 10))


def test_a_model_makes_the_pages_video():
    assert KLING in video_names()
    assert makes(KLING, VIDEO_REQUEST)


def test_a_size_the_model_does_not_list_is_not_made():
    assert not makes(KLING, _request("123x77", 8))


def test_a_length_the_model_does_not_list_is_not_made():
    assert makes(KLING_BEFORE, _request("1280x720", 10))
    assert not makes(KLING_BEFORE, VIDEO_REQUEST)
    assert not makes(KLING, _request("1280x720", 10))


def test_the_itemized_energy_is_the_energy_ecologits_reports():
    theirs = video_estimate(KLING, VIDEO_REQUEST, None)
    assert 0 < theirs.energy_kwh[0] <= theirs.energy_kwh[1]
    for end in (0, 1):
        itemized = video_steps(KLING, VIDEO_REQUEST, end)
        assert math.isclose(itemized["energy_kwh"], theirs.energy_kwh[end], rel_tol=1e-9)
        assert 0 < itemized["server_kwh"] < itemized["energy_kwh"]


def test_the_country_changes_a_videos_greenhouse_gas_but_not_its_energy():
    france = video_estimate(KLING, VIDEO_REQUEST, "FRA")
    india = video_estimate(KLING, VIDEO_REQUEST, "IND")
    assert france.energy_kwh == india.energy_kwh
    assert france.gwp_kgco2eq != india.gwp_kgco2eq


def test_the_pages_sum_for_a_country_is_checked_against_ecologits():
    check_video_place(KLING, VIDEO_REQUEST, "FRA")


def test_a_country_whose_sum_differs_from_ecologits_stops_the_build(monkeypatch):
    wrong = Estimate((1.0, 1.0), (1.0, 1.0), (1.0, 1.0))
    monkeypatch.setattr(video, "video_estimate", lambda name, request, zone: wrong)
    with pytest.raises(ValueError, match="is not EcoLogits' figure"):
        check_video_place(KLING, VIDEO_REQUEST, "FRA")


def test_a_video_model_is_described_by_the_figures_ecologits_uses_for_it():
    described = describe_video_model(KLING, VIDEO_REQUEST)
    assert described["ecologits_id"] == KLING
    assert described["server_kw"][0] <= described["server_kw"][1]
    assert described["chips"] > 0
    assert "video_models.json#L" in described["model_url"]
