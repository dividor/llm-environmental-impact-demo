"""The countries the page offers for its electricity grid."""

from __future__ import annotations

from llm_impact_demo.places import (
    CLOUD_LISTS,
    DATA_CENTERS,
    WORLD,
    WORLD_LABEL,
    _sort_key,
    places,
)


def test_the_world_average_comes_first():
    assert places()[0] == (WORLD, WORLD_LABEL)


def test_the_countries_are_in_a_to_z_order_whatever_their_accents():
    names = [name for _, name in places()[1:]]
    assert names == sorted(names, key=_sort_key)
    assert _sort_key("Réunion") == "reunion"


def test_every_country_with_a_cloud_region_is_offered_once():
    codes = [code for code, _ in places()]
    assert len(codes) == len(set(codes))
    assert set(codes) == {WORLD, *DATA_CENTERS}
    assert ("FRA", "France") in places()


def test_every_country_names_a_cloud_whose_list_the_page_checks():
    assert {cloud for cloud, _ in DATA_CENTERS.values()} <= set(CLOUD_LISTS)
