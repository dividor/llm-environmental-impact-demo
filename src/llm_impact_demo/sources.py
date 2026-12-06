"""Links to EcoLogits' documentation and source, so a reader can check each figure.

Every figure on the page comes from EcoLogits. The page links each one to
where it can be read: the section of EcoLogits' method page for that step,
and the lines of EcoLogits' own files that hold the model, the data-center
settings and the country's electricity figures.

All links point at the EcoLogits version the page is built with. Line numbers
are read from the installed package; ``check-links`` confirms that the files
on GitHub at that version's tag are the same text, and that every page and
section exists.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from functools import cache
from importlib.metadata import version
from pathlib import Path
from typing import Any

import ecologits
from ecologits.tracers.utils import PROVIDER_CONFIG_MAP

DOCS = "https://ecologits.ai"
REPOSITORY = "https://github.com/mlco2/ecologits"
PACKAGE = Path(ecologits.__file__).resolve().parent
MODEL_LIST = "data/models.json"
ELECTRICITY = "data/electricity_mixes.json"
SETTINGS = "tracers/utils.py"
CALCULATION = "impacts/llm.py"
VIDEO_MODELS = "data/video_models.json"
VIDEO_CALCULATION = "impacts/video.py"
_METHOD = "methodology/llm_inference/"
_VIDEO_METHOD = "methodology/video_generation/"
# The section of EcoLogits' video method page behind each part the page itemizes for a video.
_VIDEO_PART_SECTIONS = {
    "servers": "modeling-server-and-accelerator-energy-consumption",
    "overhead": "modeling-request-energy-consumption",
    "electricity": "modeling-request-usage-environmental-impacts",
    "hardware": "embodied-impacts",
    "cooling": "modeling-request-water-consumption-footprint-for-usage-phase",
    "power_stations": "modeling-request-water-consumption-footprint-for-usage-phase",
}
# The section of EcoLogits' method page behind each part the page itemizes.
_PART_SECTIONS = {
    "gpus": "modeling-gpu-energy-consumption",
    "servers": "modeling-server-energy-consumption",
    "overhead": "modeling-request-energy-consumption",
    "electricity": "modeling-request-usage-environmental-impacts",
    "hardware": "embodied-impacts",
    "cooling": "modeling-request-water-consumption-footprint-for-usage-phase",
    "power_stations": "modeling-request-water-consumption-footprint-for-usage-phase",
}
# EcoLogits writes each entry of its data files as an object indented by eight spaces.
_ENTRY_START = " " * 8 + "{"
_ENTRY_END = " " * 8 + "}"
_SETTINGS_START = re.compile(r'^    "(\w+)": _ProviderConfig\($')
_SETTINGS_END = re.compile(r"^    \),?$")
_VIDEO_SETTINGS_START = re.compile(r'^        "(\w+)": \{$')

Lines = tuple[int, int]


def docs_url(path: str = "", section: str = "") -> str:
    """A page of EcoLogits' documentation for this version, such as 0.12."""
    major, minor = version("ecologits").split(".")[:2]
    url = f"{DOCS}/{major}.{minor}/{path}"
    return f"{url}#{section}" if section else url


def code_url(path: str, lines: Lines | None = None) -> str:
    """A file of EcoLogits' package on GitHub at this version's tag, at the given lines."""
    url = f"{REPOSITORY}/blob/{version('ecologits')}/ecologits/{path}"
    return f"{url}#L{lines[0]}-L{lines[1]}" if lines else url


def _entries(path: str) -> Iterator[tuple[dict[str, Any], Lines]]:
    """Each entry of one of EcoLogits' data files, with its first and last line."""
    start = 0
    block: list[str] = []
    for number, text in enumerate((PACKAGE / path).read_text(encoding="utf-8").splitlines(), start=1):
        if text == _ENTRY_START:
            start, block = number, []
        block.append(text)
        if start and text.rstrip(",") == _ENTRY_END:
            yield json.loads("\n".join(block).rstrip(",")), (start, number)
            start = 0


def _checked(found: dict[Any, Lines], path: str, expected: int) -> dict[Any, Lines]:
    if len(found) != expected:
        raise ValueError(f"Found the lines of {len(found)} of the {expected} entries in EcoLogits' {path}")
    return found


@cache
def _model_lines() -> dict[tuple[str, str], Lines]:
    """The lines of every model in EcoLogits' model list, by (provider, name)."""
    data = json.loads((PACKAGE / MODEL_LIST).read_text(encoding="utf-8"))
    entries = list(_entries(MODEL_LIST))
    found = {(e["provider"], e["name"]): lines for e, lines in entries if e["type"] == "model"}
    _checked(found, MODEL_LIST, len(data["models"]))
    # An alias is a second name for a model, so it has that model's lines.
    for entry, _ in entries:
        if entry["type"] == "alias":
            found[(entry["provider"], entry["name"])] = found[(entry["provider"], entry["alias"])]
    return found


@cache
def _zone_lines() -> dict[str, Lines]:
    data = json.loads((PACKAGE / ELECTRICITY).read_text(encoding="utf-8"))
    found = {entry["name"]: lines for entry, lines in _entries(ELECTRICITY)}
    return _checked(found, ELECTRICITY, len(data["electricity_mixes"]))


@cache
def _settings_lines() -> dict[str, Lines]:
    """The lines of each provider's data-center settings in EcoLogits' code."""
    found: dict[str, Lines] = {}
    provider, start = "", 0
    for number, text in enumerate((PACKAGE / SETTINGS).read_text(encoding="utf-8").splitlines(), start=1):
        opened = _SETTINGS_START.match(text)
        if opened:
            provider, start = opened.group(1), number
        elif provider and _SETTINGS_END.match(text):
            found[provider] = (start, number)
            provider = ""
    if set(found) != set(PROVIDER_CONFIG_MAP):
        raise ValueError(f"Found the settings of {sorted(found)} in EcoLogits' {SETTINGS}")
    return found


@cache
def _video_model_lines() -> dict[str, Lines]:
    data = json.loads((PACKAGE / VIDEO_MODELS).read_text(encoding="utf-8"))
    found = {entry["model_name"]: lines for entry, lines in _entries(VIDEO_MODELS)}
    return _checked(found, VIDEO_MODELS, len(data["models"]))


@cache
def _video_settings_lines() -> dict[str, Lines]:
    """The lines of each video provider's data-center settings, which come first in the file."""
    data = json.loads((PACKAGE / VIDEO_MODELS).read_text(encoding="utf-8"))
    found: dict[str, Lines] = {}
    provider, start = "", 0
    for number, text in enumerate((PACKAGE / VIDEO_MODELS).read_text(encoding="utf-8").splitlines(), start=1):
        if '"hardware_configurations"' in text:
            break
        opened = _VIDEO_SETTINGS_START.match(text)
        if opened:
            provider, start = opened.group(1), number
        elif provider and text.rstrip(",") == _ENTRY_END:
            found[provider] = (start, number)
            provider = ""
    return _checked(found, VIDEO_MODELS, len(data["provider_configurations"]))


def video_model_url(name: str) -> str:
    """This video model's entry in EcoLogits' video model list."""
    return code_url(VIDEO_MODELS, _video_model_lines()[name])


def video_settings_url(provider: str) -> str:
    """The data-center settings EcoLogits uses for this video provider."""
    return code_url(VIDEO_MODELS, _video_settings_lines()[provider])


def model_url(provider: str, name: str) -> str:
    """This model's entry in EcoLogits' model list; ``provider`` is EcoLogits' internal name."""
    return code_url(MODEL_LIST, _model_lines()[(provider, name)])


def settings_url(provider: str) -> str:
    """The data-center settings EcoLogits uses for this provider."""
    return code_url(SETTINGS, _settings_lines()[provider])


def zone_url(zone: str) -> str:
    """This country's electricity figures in EcoLogits' data."""
    return code_url(ELECTRICITY, _zone_lines()[zone])


def page_links() -> dict[str, Any]:
    """The links that are the same for every model."""
    all_settings = _settings_lines().values()
    return {
        "docs": docs_url(),
        "repository": f"{REPOSITORY}/tree/{version('ecologits')}",
        "method": docs_url(_METHOD),
        "parts": {part: docs_url(_METHOD, section) for part, section in _PART_SECTIONS.items()},
        "sizes": docs_url("methodology/proprietary_models/"),
        "limits": docs_url(_METHOD, "assumptions-and-limitations"),
        # EcoLogits' own account of each assumption the caveats pop-up names.
        "caveat_benchmarks": docs_url(_METHOD, _PART_SECTIONS["gpus"]),
        "caveat_hardware": docs_url(_METHOD, "on-hardware"),
        "caveat_data_centers": docs_url(_METHOD, "on-data-centers"),
        "caveat_factors": docs_url(_METHOD, "on-impact-factors"),
        "caveat_embodied": docs_url(_METHOD, "on-embodied-impacts"),
        "settings_method": docs_url(_METHOD, "data-center-configuration"),
        "electricity_method": docs_url(_METHOD, _PART_SECTIONS["electricity"]),
        "guide": docs_url("tutorial/text_generation/"),
        "calculation": code_url(CALCULATION),
        "video_method": docs_url(_VIDEO_METHOD),
        "video_parts": {
            part: docs_url(_VIDEO_METHOD, section) for part, section in _VIDEO_PART_SECTIONS.items()
        },
        "video_calculation": code_url(VIDEO_CALCULATION),
        "model_list": code_url(MODEL_LIST),
        "electricity": code_url(ELECTRICITY),
        "settings": code_url(SETTINGS, (min(a for a, _ in all_settings), max(b for _, b in all_settings))),
    }
