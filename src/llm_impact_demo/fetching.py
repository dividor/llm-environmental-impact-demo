"""Fetching a public web page, for the source checker and the update report."""

from __future__ import annotations

from functools import cache

import requests

_TIMEOUT_SECONDS = 30


@cache
def fetch(url: str) -> bytes:
    """The page at an https address. Each address is fetched once in a run."""
    if not url.startswith("https://"):
        raise ValueError(f"Only https links are fetched, and this is not one: {url}")
    response = requests.get(url, headers={"User-Agent": "link-check"}, timeout=_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.content
