"""The source checker says what is wrong with a link. These tests fetch nothing: each page is made up."""

from __future__ import annotations

import zlib
from importlib.metadata import version

import pytest
import requests

from llm_impact_demo import check_links
from llm_impact_demo.catalog import IMAGE_MODELS, CheckedSource, CountRule
from llm_impact_demo.check_links import (
    cloud_problems,
    image_problem,
    page_links,
    pdf_words,
    problem,
    source_problem,
    task_problem,
)
from llm_impact_demo.fetching import fetch
from llm_impact_demo.places import CLOUD_LISTS, DATA_CENTERS
from llm_impact_demo.sources import DOCS, MODEL_LIST, PACKAGE, REPOSITORY

PRESET = "https://github.com/mlco2/ecologits-calculator/blob/" + "a" * 40 + "/src/constants.py"


def _pages(monkeypatch, pages: dict[str, bytes]) -> None:
    """Serve these pages in place of the web. Any other address fails as a dead link does."""

    def fake(url: str) -> bytes:
        if url not in pages:
            raise requests.ConnectionError(f"nothing at {url}")
        return pages[url]

    monkeypatch.setattr(check_links, "fetch", fake)


def test_only_https_links_are_fetched():
    with pytest.raises(ValueError, match="Only https links are fetched"):
        fetch("file:///etc/hosts")
    with pytest.raises(ValueError, match="Only https links are fetched"):
        fetch("http://example.com/")


def test_the_built_pages_links_all_point_at_ecologits():
    links = page_links()
    assert links == sorted(set(links))
    assert all(link == DOCS or link.startswith((f"{DOCS}/", f"{REPOSITORY}/")) for link in links)


def test_a_link_to_a_section_that_is_on_its_page_is_fine(monkeypatch):
    _pages(monkeypatch, {f"{DOCS}/method/": b'<h2 id="energy">Energy</h2>'})
    assert problem(f"{DOCS}/method/#energy") is None


def test_a_link_to_a_section_that_has_gone_is_a_problem(monkeypatch):
    _pages(monkeypatch, {f"{DOCS}/method/": b'<h2 id="water">Water</h2>'})
    assert problem(f"{DOCS}/method/#energy") == "the page has no section #energy"


def test_a_dead_link_is_a_problem(monkeypatch):
    _pages(monkeypatch, {})
    assert problem(f"{DOCS}/gone/").startswith("could not be fetched")


def _file_pages(monkeypatch, body: bytes) -> str:
    """A link to EcoLogits' model list on GitHub, and that file on GitHub with the given text."""
    tag = version("ecologits")
    blob = f"{REPOSITORY}/blob/{tag}/ecologits/{MODEL_LIST}"
    raw = f"https://raw.githubusercontent.com/mlco2/ecologits/{tag}/ecologits/{MODEL_LIST}"
    _pages(monkeypatch, {blob: b"<html></html>", raw: body})
    return blob


def test_a_link_to_lines_of_a_file_that_matches_the_installed_one_is_fine(monkeypatch):
    blob = _file_pages(monkeypatch, (PACKAGE / MODEL_LIST).read_bytes())
    assert problem(f"{blob}#L3-L9") is None
    assert problem(blob) is None


def test_a_file_that_differs_on_github_is_a_problem(monkeypatch):
    blob = _file_pages(monkeypatch, b"{}")
    assert "differs from the installed one" in problem(f"{blob}#L3-L9")


def test_a_link_to_a_line_past_the_end_of_the_file_is_a_problem(monkeypatch):
    installed = (PACKAGE / MODEL_LIST).read_bytes()
    blob = _file_pages(monkeypatch, installed)
    last = len(installed.splitlines()) + 5
    assert problem(f"{blob}#L1-L{last}") == f"the file has no line {last}"
    assert problem(f"{blob}#nonsense") == "can't read the lines in #nonsense"


def test_a_preset_that_sets_the_tasks_token_count_is_fine(monkeypatch):
    raw = "https://raw.githubusercontent.com/mlco2/ecologits-calculator/" + "a" * 40 + "/src/constants.py"
    _pages(monkeypatch, {raw: b"PRESETS = [\n    Preset(\n        output_token_count=215,\n    ),\n]\n"})
    assert task_problem(215, f"{PRESET}#L2-L4") is None
    assert task_problem(400, f"{PRESET}#L2-L4") == "lines 2 to 4 don't set a count of 400 tokens"


def test_a_task_source_that_is_not_a_preset_only_has_to_be_there(monkeypatch):
    _pages(monkeypatch, {"https://arxiv.org/abs/2309.11998": b"<html></html>"})
    assert task_problem(215, "https://arxiv.org/abs/2309.11998") is None
    assert task_problem(215, "https://arxiv.org/abs/0000.00000").startswith("could not be fetched")


def test_a_source_that_still_says_its_words_is_fine(monkeypatch):
    source = CheckedSource("A study", "https://example.org/study", (r"about 400 grams of CO ?2 per mile",))
    _pages(monkeypatch, {source.url: b"<p>A car emits about 400 grams of CO<sub>2</sub> per mile.</p>"})
    assert source_problem(source) is None


def test_a_source_that_no_longer_says_its_words_is_a_problem(monkeypatch):
    source = CheckedSource("A study", "https://example.org/study", (r"about 400 grams", r"per mile"))
    _pages(monkeypatch, {source.url: b"<p>A car emits about 350 grams a mile.</p>"})
    assert source_problem(source) == "the page no longer says: about 400 grams; per mile"


def test_a_source_is_read_from_its_other_address_when_it_has_one(monkeypatch):
    source = CheckedSource("A study", "https://example.org/study", (r"400 grams",), "https://example.org/raw")
    _pages(monkeypatch, {"https://example.org/raw": b"400 grams"})
    assert source_problem(source) is None


def _pdf(*streams: tuple[bytes, bytes]) -> bytes:
    """A made-up PDF. Each stream is (its settings, what it holds), compressed when its settings say so."""
    parts = [b"%PDF-1.7\n"]
    for number, (settings, content) in enumerate(streams, start=1):
        held = zlib.compress(content) if b"/FlateDecode" in settings else content
        parts.append(b"%d 0 obj\n<< %s /Length %d >>\nstream\n" % (number, settings, len(held)))
        parts.append(held + b"\nendstream\nendobj\n")
    return b"".join(parts) + b"%%EOF\n"


_TABLE = b"BT (CH4-non fossil) Tj (25.3 \\261 10.4) Tj ET"


def test_a_pdfs_words_are_the_strings_its_pages_draw():
    words = pdf_words(_pdf((b"/Filter /FlateDecode", _TABLE)))
    assert words == "CH4-non fossil25.3 ± 10.4"


def test_a_pdfs_escapes_are_read_as_the_characters_they_stand_for():
    drawn = b"(a \\(b\\) c\\\\d) Tj (e\\nf \\327 2) Tj"
    assert pdf_words(_pdf((b"/Filter /FlateDecode", drawn))) == "a (b) c\\de\nf \u00d7 2"


def test_each_stream_of_a_pdf_is_read_apart_from_its_pictures_and_what_is_not_compressed():
    body = _pdf(
        (b"/Filter /FlateDecode", b"(Page one) Tj"),
        (b"/Subtype /Image /Filter /FlateDecode", b"(not words)"),
        (b"", b"(not compressed)"),
        (b"/Filter /FlateDecode", b"(Page two) Tj"),
    )
    assert pdf_words(body) == "Page one Page two"


def test_a_source_that_is_a_pdf_is_read_for_its_words(monkeypatch):
    source = CheckedSource(
        "A table",
        "https://example.org/errata/",
        (r"CH4-non fossil ?25\.3 ± 10\.4",),
        "https://example.org/errata.pdf",
    )
    _pages(monkeypatch, {source.read_from: _pdf((b"/Filter /FlateDecode", _TABLE))})
    assert source_problem(source) is None
    _pages(monkeypatch, {source.read_from: _pdf((b"/Filter /FlateDecode", b"(CH4-non fossil) Tj (27.0) Tj"))})
    assert source_problem(source).startswith("the page no longer says")


def test_an_image_models_count_must_be_in_its_own_section_of_the_page(monkeypatch):
    image = IMAGE_MODELS[0]
    url, section = image.source.split("#")
    here = f'<h2 id="{section}">A model</h2><p>1024x1024px images consume {image.tokens} tokens.</p>'
    there = '{% id="another-model" %}<p>1024x1024px images consume 7 tokens.</p>'
    _pages(monkeypatch, {url: (here + there).encode()})
    assert image_problem(image) is None
    _pages(monkeypatch, {url: (here.replace(str(image.tokens), "7") + there).encode()})
    assert image_problem(image) == f"the page no longer says what the count of {image.tokens} tokens rests on"
    _pages(monkeypatch, {url: there.encode()})
    assert image_problem(image) == f"the page has no section #{section}"


def test_a_calculators_rule_must_still_be_in_its_script(monkeypatch):
    rule = CountRule(r"Output tokens 824 ", r'component-url="(/calc[^"]+)"', (r"low:16", r"Math\.ceil"))
    page = '<div component-url="/calc.js"></div> Output tokens 824 '
    words = "Output tokens 824 "
    _pages(monkeypatch, {"https://example.org/calc.js": b"const grid={low:16};Math.ceil(x)"})
    assert check_links._rule_problem(rule, "https://example.org/guide", page, words) is None
    _pages(monkeypatch, {"https://example.org/calc.js": b"const grid={low:20};Math.ceil(x)"})
    found = check_links._rule_problem(rule, "https://example.org/guide", page, words)
    assert found == "the calculator's script no longer holds: low:16"
    opened = check_links._rule_problem(rule, "https://example.org/guide", page, "Output tokens 900 ")
    assert opened == "the calculator no longer opens on the count this page expects"


def test_a_clouds_list_must_still_name_every_region_the_page_counts_on(monkeypatch):
    regions = {
        key: sorted(region for cloud, region in DATA_CENTERS.values() if cloud == key) for key in CLOUD_LISTS
    }
    complete = {url: " ".join(regions[key]).encode() for key, (_, url) in CLOUD_LISTS.items()}
    _pages(monkeypatch, complete)
    assert cloud_problems() == []
    key, (keeper, url) = next(iter(CLOUD_LISTS.items()))
    _pages(monkeypatch, {**complete, url: b"No regions here."})
    assert cloud_problems() == [(url, f"{keeper}'s list no longer names: {'; '.join(regions[key])}")]
