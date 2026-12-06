"""Each link to EcoLogits' files points at the lines that really hold the figure."""

from __future__ import annotations

import re
from importlib.metadata import version

from llm_impact_demo.sources import (
    DOCS,
    ELECTRICITY,
    MODEL_LIST,
    PACKAGE,
    REPOSITORY,
    SETTINGS,
    VIDEO_MODELS,
    code_url,
    docs_url,
    model_url,
    page_links,
    settings_url,
    video_model_url,
    video_settings_url,
    zone_url,
)

_LINES = re.compile(r"#L(\d+)-L(\d+)$")


def _named_lines(url: str, path: str) -> str:
    """The lines of the installed file that a link names."""
    found = _LINES.search(url)
    assert found, url
    first, last = int(found.group(1)), int(found.group(2))
    return "\n".join((PACKAGE / path).read_text(encoding="utf-8").splitlines()[first - 1 : last])


def test_a_documentation_link_names_the_version_the_page_is_built_with():
    major, minor = version("ecologits").split(".")[:2]
    assert docs_url() == f"{DOCS}/{major}.{minor}/"
    assert docs_url("tutorial/", "a-section") == f"{DOCS}/{major}.{minor}/tutorial/#a-section"


def test_a_code_link_points_at_that_versions_tag_and_lines():
    url = code_url("impacts/llm.py", (3, 9))
    assert url == f"{REPOSITORY}/blob/{version('ecologits')}/ecologits/impacts/llm.py#L3-L9"
    assert code_url("impacts/llm.py") == f"{REPOSITORY}/blob/{version('ecologits')}/ecologits/impacts/llm.py"


def test_a_models_link_names_the_lines_of_that_model():
    lines = _named_lines(model_url("openai", "gpt-4o"), MODEL_LIST)
    assert '"name": "gpt-4o"' in lines
    assert '"provider": "openai"' in lines
    assert lines.count('"type": "model"') == 1


def test_a_countrys_link_names_the_lines_of_its_electricity():
    lines = _named_lines(zone_url("FRA"), ELECTRICITY)
    assert '"name": "FRA"' in lines
    assert lines.count('"name"') == 1


def test_a_providers_link_names_the_lines_of_its_data_center_settings():
    lines = _named_lines(settings_url("openai"), SETTINGS)
    assert lines.startswith('    "openai": _ProviderConfig(')
    assert "datacenter_pue" in lines


def test_a_video_models_links_name_its_entry_and_its_makers_settings():
    assert '"model_name": "google/veo-3.1"' in _named_lines(video_model_url("google/veo-3.1"), VIDEO_MODELS)
    assert "datacenter_pue" in _named_lines(video_settings_url("google"), VIDEO_MODELS)


def test_the_links_shared_by_every_model_point_at_ecologits():
    links = page_links()
    assert links["docs"].startswith(DOCS)
    assert links["calculation"].startswith(REPOSITORY)
    assert set(links["parts"]) >= {"gpus", "electricity"}
    for link in (value for value in links.values() if isinstance(value, str)):
        assert link.startswith((DOCS, REPOSITORY))
