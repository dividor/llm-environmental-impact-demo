"""Say what changed since the page was last built: ``uv run update-report``.

Every figure on the page comes from EcoLogits, which adds models, drops
models and revises its data with each release. The page also rests on other
people's web pages, which change without notice.

``data/ecologits_snapshot.json`` records what the page was last built from:
every model, data-center setting and country in EcoLogits' data, and the
figures each row of the page shows for one request. This command takes the
same record from the EcoLogits that is installed now, compares the two, asks
PyPI whether a newer EcoLogits is out, checks the page's sources, and writes
what it found in plain English.

It exits with 0 when there is nothing to do and with 3 when something needs
a person to look. ``--write-snapshot`` records the present state as the new
starting point, once the changes have been read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Any

from ecologits.tracers.utils import PROVIDER_CONFIG_MAP

from llm_impact_demo.catalog import (
    IMAGE_MODELS,
    MODELS,
    VIDEO_REQUEST,
    DemoModel,
    internal_provider,
)
from llm_impact_demo.catalog import VIDEO_MODELS as VIDEO_NAMES
from llm_impact_demo.fetching import fetch
from llm_impact_demo.places import places
from llm_impact_demo.ranges import Range, as_range
from llm_impact_demo.sources import ELECTRICITY, MODEL_LIST, PACKAGE
from llm_impact_demo.sources import VIDEO_MODELS as VIDEO_FILE

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "data" / "ecologits_snapshot.json"
PYPI = "https://pypi.org/pypi/ecologits/json"
# The exit status when the report holds something for a person to look at.
CHANGES_FOUND = 3
# The parts of a snapshot that are compared. Each maps a name to that entry's fields.
SECTIONS = (
    "models",
    "other_names",
    "providers",
    "countries",
    "video_models",
    "video_providers",
    "video_hardware",
    "page",
)
# The snapshot's place as a reader of the report types it.
_SNAPSHOT = "data/ecologits_snapshot.json"
# The three figures of a row of the page.
_FIGURES = ("energy_wh", "greenhouse_gas_g", "water_ml")
_KEY_JOIN = ": "
_RELEASE = re.compile(r"\d+(\.\d+)+")
# What goes wrong when the page's code meets an EcoLogits it was not written for: a model or a
# module it names has gone, or one of the build's own checks against EcoLogits no longer holds.
_PAGE_ERRORS = (ImportError, AttributeError, LookupError, TypeError, ValueError)

Entries = dict[str, dict[str, Any]]


# ---- What EcoLogits holds


def _low_high(value: Any) -> list[float]:
    """A figure in EcoLogits' data files: one number, or a range with a ``min`` and a ``max``."""
    if isinstance(value, dict):
        return [float(value["min"]), float(value["max"])]
    return [float(value), float(value)]


def _model_key(provider: str, name: str) -> str:
    """How a snapshot names one of EcoLogits' models, as in ``openai: gpt-4o``.

    The colon and space keep a long name from looking like a secret key to the secret scanners,
    which would otherwise stop the weekly pull request whenever EcoLogits adds such a name.
    """
    return f"{provider}{_KEY_JOIN}{name}"


def _model_fields(model: dict[str, Any]) -> dict[str, Any]:
    size = model["architecture"]["parameters"]
    # A model that uses only part of itself for each token has two sizes: all of it, and the part in use.
    in_parts = isinstance(size, dict) and "total" in size
    deployment = model["deployment"] or {}
    return {
        "design": model["architecture"]["type"],
        "parameters_billions": _low_high(size["total"] if in_parts else size),
        "parameters_in_use_billions": _low_high(size["active"] if in_parts else size),
        "tokens_per_second": deployment.get("tps"),
        "seconds_to_first_token": deployment.get("ttft"),
        "notes": sorted(model["warnings"] or []),
    }


def _settings_fields(location: str, pue: Any, water: Any) -> dict[str, Any]:
    return {
        "location": location,
        "energy_overhead_pue": list(pue),
        "cooling_water_l_per_kwh": list(water),
    }


def _video_data() -> dict[str, Entries]:
    data = json.loads((PACKAGE / VIDEO_FILE).read_text(encoding="utf-8"))
    return {
        "video_models": {
            model["model_name"]: {
                "provider": model["provider"],
                "hardware": model["hardware"],
                "sizes": model["capabilities"]["resolutions"],
                "frame_counts": model["capabilities"]["frames_count"],
                "makes_sound": model["capabilities"]["audio_generation"],
                "time_formula": model["regression_parameters"],
            }
            for model in data["models"]
        },
        "video_providers": {
            name: _settings_fields(
                settings["datacenter_location"],
                _low_high(settings["datacenter_pue"]),
                _low_high(settings["datacenter_wue"]),
            )
            for name, settings in data["provider_configurations"].items()
        },
        "video_hardware": {
            name: {
                "chips": hardware["number_of_accelerators"],
                "server_watts": [hardware["server_power"]["p2_5"], hardware["server_power"]["p97_5"]],
                "server_made_kg_co2e": hardware["server_embodied"]["gwp"],
                "chip_made_kg_co2e": hardware["accelerator_embodied"]["gwp"],
            }
            for name, hardware in data["hardware_configurations"].items()
        },
    }


def ecologits_data() -> dict[str, Entries]:
    """What the installed EcoLogits holds that the page's figures depend on."""
    listed = json.loads((PACKAGE / MODEL_LIST).read_text(encoding="utf-8"))
    mixes = json.loads((PACKAGE / ELECTRICITY).read_text(encoding="utf-8"))["electricity_mixes"]
    return {
        "models": {
            _model_key(model["provider"], model["name"]): _model_fields(model) for model in listed["models"]
        },
        "other_names": {
            _model_key(alias["provider"], alias["name"]): {"is_another_name_for": alias["alias"]}
            for alias in listed["aliases"]
        },
        "providers": {
            name: _settings_fields(
                config.datacenter_location, as_range(config.datacenter_pue), as_range(config.datacenter_wue)
            )
            for name, config in PROVIDER_CONFIG_MAP.items()
        },
        "countries": {
            mix["name"]: {
                "greenhouse_gas_kg_per_kwh": mix["gwp"],
                "water_l_per_kwh": mix["wue"],
                "notes": sorted(mix["warnings"] or []),
            }
            for mix in mixes
        },
        **_video_data(),
    }


# ---- What the page shows


def _round(value: float) -> float:
    return float(f"{value:.6g}")


def _spread(ranges: Iterable[Range]) -> list[float]:
    """The lowest and the highest of several ranges, in thousandths: Wh from kWh, g from kg, mL from L."""
    found = list(ranges)
    return [_round(min(low for low, _ in found) * 1000), _round(max(high for _, high in found) * 1000)]


def _row(label: str, asked: str, estimates: list[Any]) -> dict[str, Any]:
    return {
        "label": label,
        "request": asked,
        "energy_wh": _spread(found.energy_kwh for found in estimates),
        "greenhouse_gas_g": _spread(found.gwp_kgco2eq for found in estimates),
        "water_ml": _spread(found.water_l for found in estimates),
    }


def page_figures() -> Entries:
    """Each row of the page, with EcoLogits' figures for one request where it assumes the model runs.

    A text model answers the page's first task, an image model makes the page's
    image and a video model makes the page's video. A row that is estimated as
    several models spans all of them, as it does on the page. Building the
    page's data first runs every check the build makes against EcoLogits.
    """
    # The page's code is loaded here, not at the top: on a new EcoLogits it may not load at all.
    from llm_impact_demo.build import build_data
    from llm_impact_demo.estimates import estimate
    from llm_impact_demo.video import video_estimate

    data = build_data()
    task = data["requests"][0]
    asked = f"{task['label']} ({task['output_tokens']} tokens)"
    rows: Entries = {}
    for model in MODELS:
        found = [estimate(stand_in, task["output_tokens"], None) for stand_in in model.stand_ins]
        rows[f"text/{model.id}"] = _row(model.label, asked, found)
    for image in IMAGE_MODELS:
        label = f"{image.model.label} ({image.quality} quality)" if image.quality else image.model.label
        found = [estimate(stand_in, image.tokens, None) for stand_in in image.model.stand_ins]
        rows[f"image/{image.model.id}"] = _row(label, f"One image ({image.tokens} tokens)", found)
    for video in data["video_models"]:
        found = [video_estimate(video["id"], VIDEO_REQUEST, None)]
        rows[f"video/{video['id']}"] = _row(video["label"], VIDEO_REQUEST.label, found)
    if len(rows) != len(MODELS) + len(IMAGE_MODELS) + len(data["video_models"]):
        raise ValueError("Two rows of the page have the same id")
    return rows


def take_snapshot() -> dict[str, Any]:
    """The installed EcoLogits' data and the page's figures, or why the page cannot be built."""
    snapshot: dict[str, Any] = {"ecologits_version": version("ecologits"), **ecologits_data()}
    try:
        snapshot["page"] = page_figures()
    except _PAGE_ERRORS as error:
        snapshot["page_error"] = f"{type(error).__name__}: {error}"
    return snapshot


def snapshot_text(snapshot: dict[str, Any]) -> str:
    """The snapshot as JSON with one entry to a line, so a change to one model changes one line."""
    parts = []
    for name, value in sorted(snapshot.items()):
        if not isinstance(value, dict):
            parts.append(f" {json.dumps(name)}: {json.dumps(value)}")
            continue
        entries = ",\n".join(
            f"  {json.dumps(key)}: {json.dumps(entry, sort_keys=True)}"
            for key, entry in sorted(value.items())
        )
        parts.append(f" {json.dumps(name)}: {{\n{entries}\n }}")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def read_snapshot(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ---- Comparing two snapshots


@dataclass(frozen=True)
class Difference:
    """How one part of a snapshot differs from the same part of an earlier one."""

    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    # For each entry in both that is not the same: (the field, what it was, what it is now).
    changed: dict[str, list[tuple[str, Any, Any]]] = field(default_factory=dict)

    def __bool__(self) -> bool:
        return bool(self.added or self.removed or self.changed)


def difference(old: Entries, new: Entries) -> Difference:
    changed = {}
    for key in sorted(old.keys() & new.keys()):
        names = sorted(old[key].keys() | new[key].keys())
        fields = [
            (name, old[key].get(name), new[key].get(name))
            for name in names
            if old[key].get(name) != new[key].get(name)
        ]
        if fields:
            changed[key] = fields
    return Difference(sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys()), changed)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _page_models() -> tuple[DemoModel, ...]:
    return (*MODELS, *(image.model for image in IMAGE_MODELS))


def now_listed(added: list[str]) -> list[tuple[str, str]]:
    """Rows the page estimates as other models that a model new to EcoLogits may be.

    Each is (the row's name, the new model). The match is on names alone, so it is a hint to check.
    """
    found = []
    for model in _page_models():
        if model.kind != "estimated":
            continue
        wanted = {_slug(model.id.split("/", 1)[1]), _slug(model.label)}
        found += [(model.label, key) for key in added if any(name in _slug(key) for name in wanted)]
    return sorted(set(found))


@dataclass(frozen=True)
class Report:
    """Everything the report says, before it is put into words."""

    built_with: str
    installed: str
    # EcoLogits' newest release, or None when PyPI was not asked.
    newest: str | None
    differences: dict[str, Difference]
    # Why the page cannot be built with the installed EcoLogits, or None when it can.
    page_error: str | None
    # Each source that failed its check with what is wrong, or None when the sources were not checked.
    source_problems: list[tuple[str, str]] | None
    now_listed: list[tuple[str, str]]

    @property
    def newer_release(self) -> bool:
        return self.newest is not None and is_newer(self.newest, self.installed)

    @property
    def needs_attention(self) -> bool:
        return bool(
            self.newer_release
            or self.installed != self.built_with
            or any(self.differences.values())
            or self.page_error
            or self.source_problems
        )


def _release_numbers(release: str) -> tuple[int, ...]:
    if not _RELEASE.fullmatch(release):
        raise ValueError(f"{release!r} is not a release number such as 0.12.0")
    return tuple(int(part) for part in release.split("."))


def is_newer(release: str, than: str) -> bool:
    return _release_numbers(release) > _release_numbers(than)


def newest_release() -> str:
    """EcoLogits' newest release, as PyPI gives it."""
    found = json.loads(fetch(PYPI))["info"]["version"]
    if not isinstance(found, str) or not _RELEASE.fullmatch(found):
        raise ValueError(f"PyPI gave {found!r} as EcoLogits' newest release, which is not a release number")
    return found


def source_problems() -> list[tuple[str, str]]:
    """Each of the page's sources that fails its check, as (the source, what is wrong)."""
    # Loaded here because it loads the page's code, which may not load on a new EcoLogits.
    from llm_impact_demo.check_links import find_problems

    return find_problems()[0]


def build_report(
    old: dict[str, Any], new: dict[str, Any], newest: str | None, problems: list[tuple[str, str]] | None
) -> Report:
    differences = {name: difference(old.get(name, {}), new.get(name, {})) for name in SECTIONS}
    if "page" not in old or "page" not in new:
        # The page could not be built on one side, so there are no rows to set against each other.
        differences["page"] = Difference()
    return Report(
        built_with=old["ecologits_version"],
        installed=new["ecologits_version"],
        newest=newest,
        differences=differences,
        page_error=new.get("page_error"),
        source_problems=problems,
        now_listed=now_listed(differences["models"].added),
    )


# ---- The report in words


def _count(number: int, one: str, many: str | None = None) -> str:
    return f"{number:,} {one if number == 1 else many or one + 's'}"


def _number(value: float) -> str:
    return f"{value:.4g}"


def _words(value: Any) -> str:
    """A field's value as a reader would say it."""
    if value is None or value == []:
        return "nothing"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, float)):
        return _number(value)
    if isinstance(value, list) and len(value) == 2 and all(isinstance(end, (int, float)) for end in value):
        low, high = (_number(end) for end in value)
        return low if low == high else f"{low} to {high}"
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return ", ".join(value)
    return str(value) if isinstance(value, str) else json.dumps(value, sort_keys=True)


def _field_name(name: str) -> str:
    return name.replace("_", " ")


def _changes(fields: list[tuple[str, Any, Any]]) -> str:
    return "; ".join(f"{_field_name(name)} was {_words(old)}, now {_words(new)}" for name, old, new in fields)


def _uses(*snapshots: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    """What the page uses of each part of EcoLogits' data, as the names of the rows that use it.

    The page names some models by another of their names. Each snapshot says which model such a
    name stands for, so that a change to the model is marked as a change the page uses.
    """
    named: dict[str, list[str]] = {}
    providers: dict[str, list[str]] = {}
    for model in _page_models():
        for stand_in in model.stand_ins:
            provider = internal_provider(stand_in)
            named.setdefault(_model_key(provider, stand_in.name), []).append(model.label)
            providers.setdefault(provider, []).append(model.label)
    models = {key: list(labels) for key, labels in named.items()}
    for snapshot in snapshots:
        for key, entry in snapshot.get("other_names", {}).items():
            if key in named:
                stands_for = _model_key(key.split(_KEY_JOIN, 1)[0], entry["is_another_name_for"])
                models.setdefault(stands_for, []).extend(named[key])
    return {
        "models": models,
        "other_names": named,
        "providers": providers,
        "countries": {code: [label] for code, label in places()},
        "video_models": {name: [label] for name, (label, _) in VIDEO_NAMES.items()},
    }


def _used_by(labels: list[str] | None) -> str:
    if not labels:
        return ""
    names = sorted(set(labels))
    shown = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
    return f" (**on the page**: {shown})"


def _unused(others: int, some_named: bool) -> str:
    """A sentence on the entries that are counted and not named, because the page does not use them."""
    shown = f"The diff of `{_SNAPSHOT}` shows {'it' if others == 1 else 'them'}."
    if some_named:
        return f"The page does not use the other {'one' if others == 1 else f'{others:,}'}. {shown}"
    return f"The page {'does not use it' if others == 1 else 'uses none of them'}. {shown}"


def _entries(
    title: str,
    keys: Iterable[str],
    used: dict[str, list[str]] | None,
    detail: Callable[[str], str],
    name_all: bool = False,
) -> list[str]:
    """A titled list of entries. Unless ``name_all``, only the entries the page uses are named.

    The rest are counted: the snapshot holds one entry to a line, so its diff shows each of them.
    """
    found = list(keys)
    if not found:
        return []
    named = [key for key in found if name_all or used is None or key in used]
    lines = [f"**{title} ({len(found):,})**", ""]
    lines += [f"- `{key}`{_used_by((used or {}).get(key))}{detail(key)}" for key in named]
    others = len(found) - len(named)
    if others:
        lines += [*([""] if named else []), _unused(others, bool(named))]
    return [*lines, ""]


def _section(title: str, found: Difference, used: dict[str, list[str]] | None = None) -> list[str]:
    """One part of EcoLogits' data: what is new, what has gone and what changed."""
    if not found:
        return []

    def nothing(key: str) -> str:
        return ""

    def changes(key: str) -> str:
        return f": {_changes(found.changed[key])}."

    return [
        f"## {title}",
        "",
        *_entries("New", found.added, used, nothing, name_all=True),
        *_entries("Gone", found.removed, used, nothing),
        *_entries("Changed", found.changed, used, changes),
    ]


def _cell(old: Any, new: Any) -> str:
    return _words(new) if old == new else f"{_words(old)} → **{_words(new)}**"


def _labels(title: str, labels: list[str]) -> list[str]:
    return [f"**{title} ({len(labels):,})**", "", *(f"- {label}" for label in labels), ""] if labels else []


def _page_section(found: Difference, old: Entries, new: Entries) -> list[str]:
    """The rows of the page whose figures moved, as a table of before and now."""
    if not found:
        return []
    lines = ["## Figures on the page", ""]
    if found.changed:
        lines += [
            "Each figure is for one request, where EcoLogits assumes the model runs. "
            "A figure that moved is written as before → **now**.",
            "",
            "| Row | For | Energy (Wh) | Greenhouse gas (g CO2e) | Water (mL) |",
            "|---|---|---|---|---|",
        ]
        for key in found.changed:
            before, now = old[key], new[key]
            cells = [_cell(before.get(name), now.get(name)) for name in _FIGURES]
            lines.append(f"| {now['label']} | {now['request']} | {' | '.join(cells)} |")
        lines.append("")
    lines += _labels("New rows", [new[key]["label"] for key in found.added])
    lines += _labels("Rows that have gone", [old[key]["label"] for key in found.removed])
    return lines


def _release_line(report: Report) -> str:
    newest = ""
    if report.newer_release:
        newest = f" **EcoLogits {report.newest} is out.**"
    elif report.newest is not None:
        newest = " No newer release is out."
    if report.installed != report.built_with:
        built = (
            f"EcoLogits {report.installed} is installed. The page was last built with {report.built_with}."
        )
        return built + newest
    return f"The page is built with EcoLogits {report.installed}.{newest}"


def _tally(name: str, found: Difference, used: dict[str, list[str]] | None) -> str | None:
    if not found:
        return None
    parts = [
        f"{len(found.added):,} new" if found.added else "",
        f"{len(found.removed):,} gone" if found.removed else "",
        f"{len(found.changed):,} changed" if found.changed else "",
    ]
    line = f"{name}: {', '.join(part for part in parts if part)}."
    touched = sum(key in (used or {}) for key in (*found.added, *found.removed, *found.changed))
    return f"{line} The page uses {touched:,} of them." if touched else line


# Each part of a snapshot, as the report names it.
_TITLES = {
    "models": "EcoLogits' models",
    "other_names": "Other names for EcoLogits' models",
    "providers": "Data-center settings by provider",
    "countries": "Electricity by country",
    "video_models": "Video models",
    "video_providers": "Video providers' data-center settings",
    "video_hardware": "Servers that make video",
    "page": "Rows of the page",
}


def _sources_line(report: Report) -> str:
    if report.source_problems:
        return f"**{_count(len(report.source_problems), 'source')} of the page failed the check.**"
    if report.source_problems is None:
        reason = "the page cannot be built" if report.page_error else "the check was skipped"
        return f"The page's sources were not checked, because {reason}."
    return "Every source of the page passed its check."


def _in_short(report: Report, uses: dict[str, dict[str, list[str]]]) -> list[str]:
    lines = [_release_line(report)]
    for key, title in _TITLES.items():
        line = _tally(title, report.differences[key], uses.get(key))
        if line:
            lines.append(line)
    if report.page_error:
        lines.append("**The page cannot be built with this EcoLogits.**")
    lines.append(_sources_line(report))
    if not report.needs_attention:
        lines.append("Nothing changed, so there is nothing to do.")
    return ["## In short", "", *(f"- {line}" for line in lines), ""]


def _to_do(report: Report) -> list[str]:
    steps = []
    if report.page_error:
        steps.append(
            "Make the page build again. `uv run build-demo` stops on the same error. The usual cause is "
            "a model that EcoLogits renamed or removed, or a video model the page has no name for yet: "
            "both are fixed in `src/llm_impact_demo/catalog.py`."
        )
    if report.newer_release and report.installed == report.built_with:
        steps.append(
            f'Install the new release and run this report again: `uv add "ecologits=={report.newest}"`, '
            "`uv run build-demo`, then `uv run update-report`."
        )
    if report.now_listed:
        steps.append(
            "Look at the models EcoLogits may now list itself. Where one is the same model as a row the page "
            "estimates, change that row in `src/llm_impact_demo/catalog.py` to use EcoLogits' own figures."
        )
    if any(report.differences.values()) and not report.page_error:
        steps.append(
            "Read the changes above. When they look right, rebuild the page and record this state as "
            "the new starting point: `uv run build-demo`, then `uv run update-report --write-snapshot`. "
            "Commit the page and the snapshot together. A pull request that the weekly check opened "
            "has done this already, so it only needs merging."
        )
    if report.source_problems:
        steps.append(
            "Open each source that failed and see what changed on it. Then correct what the page says, "
            "or its link, and run `uv run check-links` until it passes."
        )
    if not steps:
        return []
    return ["## What to do", "", *(f"{at}. {step}" for at, step in enumerate(steps, start=1)), ""]


def render(report: Report, old: dict[str, Any], new: dict[str, Any]) -> str:
    """The report as Markdown, for a terminal, a pull request or a workflow's summary."""
    found = report.differences
    uses = _uses(old, new)
    lines = ["# What changed for the page", "", *_in_short(report, uses)]
    if report.page_error:
        lines += ["## Why the page cannot be built", "", f"`{report.page_error}`", ""]
    lines += _section(_TITLES["models"], found["models"], uses["models"])
    if report.now_listed:
        lines += [
            "## Models EcoLogits may now list itself",
            "",
            "The page estimates each of these as other models. A model new to EcoLogits has a similar name:",
            "",
            *(f"- {label}: EcoLogits now lists `{key}`." for label, key in report.now_listed),
            "",
        ]
    for key in ("other_names", "providers", "countries", "video_models", "video_providers", "video_hardware"):
        lines += _section(_TITLES[key], found[key], uses.get(key))
    lines += _page_section(found["page"], old.get("page", {}), new.get("page", {}))
    if report.source_problems:
        lines += ["## Sources that failed the check", ""]
        lines += [f"- {source}: {wrong}." for source, wrong in report.source_problems]
        lines.append("")
    lines += _to_do(report)
    return "\n".join(lines).rstrip("\n") + "\n"


# ---- The command


def _options(arguments: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="update-report",
        description="Say what changed since the page was last built, in EcoLogits and in the page's sources.",
        epilog=f"Exits with 0 when there is nothing to do, and with {CHANGES_FOUND} when there is.",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=BASELINE,
        help="the snapshot to compare with, or to write (default: data/ecologits_snapshot.json)",
    )
    parser.add_argument("--output", type=Path, help="also write the report to this file")
    parser.add_argument(
        "--skip-release-check",
        action="store_true",
        help="do not ask PyPI whether a newer EcoLogits is out",
    )
    parser.add_argument(
        "--skip-source-check",
        action="store_true",
        help="do not fetch the page's sources to check them",
    )
    parser.add_argument(
        "--write-snapshot",
        action="store_true",
        help="record the installed EcoLogits and the page's figures as the new snapshot, and stop",
    )
    parser.add_argument(
        "--newer-release",
        action="store_true",
        help="print EcoLogits' newest release if it is newer than the installed one, and stop",
    )
    return parser.parse_args(arguments)


def _write_snapshot(path: Path) -> int:
    snapshot = take_snapshot()
    if "page_error" in snapshot:
        print(
            f"The snapshot was not written, because the page cannot be built: {snapshot['page_error']}",
            file=sys.stderr,
        )
        return 1
    path.write_text(snapshot_text(snapshot), encoding="utf-8")
    print(f"Wrote {path}")
    return 0


def main(arguments: list[str] | None = None) -> int:
    options = _options(arguments)
    if options.newer_release:
        release = newest_release()
        if is_newer(release, version("ecologits")):
            print(release)
        return 0
    if options.write_snapshot:
        return _write_snapshot(options.baseline)
    old = read_snapshot(options.baseline)
    new = take_snapshot()
    newest = None if options.skip_release_check else newest_release()
    # The source check reads the built page, so there is nothing to check when the page cannot be built.
    checked = not options.skip_source_check and "page_error" not in new
    report = build_report(old, new, newest, source_problems() if checked else None)
    text = render(report, old, new)
    if options.output:
        options.output.parent.mkdir(parents=True, exist_ok=True)
        options.output.write_text(text, encoding="utf-8")
    print(text, end="")
    return CHANGES_FOUND if report.needs_attention else 0


if __name__ == "__main__":
    sys.exit(main())
