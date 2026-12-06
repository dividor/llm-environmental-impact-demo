"""Fetching a public web page, for the source checker and the update report."""

from __future__ import annotations

from functools import cache

import requests

# How long to wait to reach a site, and then for it to start answering. A source can be slow without
# being gone: Europe PMC took 10 to 26 seconds to start an answer on 6 December 2026, and over 30 once.
CONNECT_SECONDS = 30
ANSWER_SECONDS = 90


@cache
def fetch(url: str) -> bytes:
    """The page at an https address. Each address is fetched once in a run."""
    if not url.startswith("https://"):
        raise ValueError(f"Only https links are fetched, and this is not one: {url}")
    response = requests.get(
        url, headers={"User-Agent": "link-check"}, timeout=(CONNECT_SECONDS, ANSWER_SECONDS)
    )
    response.raise_for_status()
    return response.content
