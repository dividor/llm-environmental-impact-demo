"""Fetching a page: once in a run, with longer for a slow site to answer than to be reached."""

from __future__ import annotations

import pytest
import requests

from llm_impact_demo import check_links, fetching
from llm_impact_demo.catalog import CheckedSource
from llm_impact_demo.check_links import source_problem
from llm_impact_demo.fetching import ANSWER_SECONDS, CONNECT_SECONDS, fetch


class _Answer:
    content = b"words"

    def raise_for_status(self) -> None:
        """This answer is a good one."""


@pytest.fixture
def asked(monkeypatch):
    """Answer every request with the same words, and keep what each request was."""
    made = []

    def get(url: str, **settings):
        made.append((url, settings))
        return _Answer()

    monkeypatch.setattr(fetching.requests, "get", get)
    fetch.cache_clear()
    yield made
    fetch.cache_clear()


def test_a_site_gets_longer_to_answer_than_to_be_reached(asked):
    assert fetch("https://example.org/slow") == b"words"
    [(url, settings)] = asked
    assert url == "https://example.org/slow"
    assert settings["timeout"] == (CONNECT_SECONDS, ANSWER_SECONDS)
    assert CONNECT_SECONDS < ANSWER_SECONDS


def test_an_address_is_fetched_once_in_a_run(asked):
    fetch("https://example.org/once")
    fetch("https://example.org/once")
    fetch("https://example.org/twice")
    assert [url for url, _ in asked] == ["https://example.org/once", "https://example.org/twice"]


def test_a_site_that_takes_too_long_to_answer_is_a_problem(monkeypatch):
    def too_slow(url: str) -> bytes:
        raise requests.ReadTimeout(f"Read timed out. (read timeout={ANSWER_SECONDS})")

    monkeypatch.setattr(check_links, "fetch", too_slow)
    found = source_problem(CheckedSource("A study", "https://example.org/study", (r"400 grams",)))
    assert found == f"could not be fetched: Read timed out. (read timeout={ANSWER_SECONDS})"
