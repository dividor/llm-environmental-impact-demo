"""The lists of models the page offers hold together, and every model they rest on is in EcoLogits."""

from __future__ import annotations

import pytest

from llm_impact_demo.catalog import (
    IMAGE_MODELS,
    MODELS,
    UNESTIMATED_IMAGES,
    VIDEO_MODELS,
    openai_image_tokens,
)
from llm_impact_demo.estimates import find_model
from llm_impact_demo.video import video_names


def test_every_model_has_an_id_of_its_own():
    ids = [model.id for model in MODELS]
    assert len(ids) == len(set(ids))


def test_a_model_ecologits_knows_is_estimated_as_itself():
    for model in MODELS:
        if model.kind in ("known", "open"):
            assert len(model.stand_ins) == 1
            assert model.assumption is None
            assert model.id == f"{model.stand_ins[0].provider}/{model.stand_ins[0].name}"


def test_an_estimated_model_says_what_it_rests_on_and_cites_it():
    estimated = [model for model in MODELS if model.kind == "estimated"]
    assert estimated
    for model in estimated:
        assert model.stand_ins
        assert model.assumption
        assert model.citations
        assert all(citation.url.startswith("https://") for citation in model.citations)


def test_every_model_the_page_rests_on_is_in_ecologits():
    for model in (*MODELS, *(image.model for image in IMAGE_MODELS)):
        for stand_in in model.stand_ins:
            assert find_model(stand_in) is not None


def test_every_video_model_in_ecologits_has_a_name_on_the_page():
    assert set(video_names()) == set(VIDEO_MODELS)


def test_every_image_model_has_a_token_count_and_a_source():
    for image in IMAGE_MODELS:
        assert image.tokens > 0
        assert image.source.startswith("https://")
        assert image.says


def test_an_image_model_with_no_estimate_names_where_its_price_is():
    assert UNESTIMATED_IMAGES
    for image in UNESTIMATED_IMAGES:
        assert image.source.url.startswith("https://")
        assert image.source.says


@pytest.mark.parametrize(
    ("version", "quality", "tokens"),
    [
        # 16 by 16 patches: 256 * (2,000,000 + 1024 * 1024) / 4,000,000 = 195.1, rounded up.
        ("2.5", "low", 196),
        ("2.5", "medium", 439),
        ("2.5", "high", 1756),
        # GPT-Image-2.6 counts 4.2 times as many at low: 196 * 4.2 = 823.2, rounded up.
        ("2.6", "low", 824),
        ("2.6", "medium", 1449),
        ("2.6", "high", 1756),
    ],
)
def test_the_rule_copied_from_openais_calculator_gives_its_counts(version, quality, tokens):
    assert openai_image_tokens(version, quality) == tokens


def test_an_openai_image_model_with_no_rule_is_refused():
    with pytest.raises(ValueError, match="no rule for GPT-Image-3"):
        openai_image_tokens("3", "low")
