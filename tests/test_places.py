"""The countries the page offers, and the time zones it reads the reader's country from."""

from __future__ import annotations

from llm_impact_demo.places import (
    CLOUD_LISTS,
    DATA_CENTERS,
    WORLD,
    WORLD_LABEL,
    _sort_key,
    places,
    time_zones,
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


def test_a_time_zone_gives_its_country():
    zones = time_zones()
    assert "Europe/Paris" in zones["FRA"]
    assert "America/New_York" in zones["USA"]


def test_a_zone_is_found_under_its_older_name_too():
    india = time_zones()["IND"]
    assert "Asia/Kolkata" in india
    assert "Asia/Calcutta" in india


def test_a_time_zone_belongs_to_one_country_only():
    seen: dict[str, str] = {}
    for code, zones in time_zones().items():
        for zone in zones:
            assert seen.setdefault(zone, code) == code
    assert set(time_zones()) <= set(DATA_CENTERS)
