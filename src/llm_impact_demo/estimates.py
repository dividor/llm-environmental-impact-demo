"""EcoLogits estimates for the demo's models, as straight lines in output tokens.

EcoLogits' estimate for one request grows in a straight line with the number
of output tokens: a fixed part (the wait for the first token) plus the same
amount for every token after it. So two EcoLogits runs, at 0 and 1,000 tokens,
give the page every count in between and beyond. ``step_lines`` checks that at
three more token counts and stops the build if EcoLogits ever disagrees.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cache
from typing import Any

from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.estimations import text_impacts
from ecologits.impacts.llm import compute_llm_impacts, compute_llm_impacts_dag
from ecologits.model_repository import models
from ecologits.tracers.utils import PROVIDER_CONFIG_MAP

from llm_impact_demo.catalog import StandIn
from llm_impact_demo.sources import model_url, settings_url, zone_url

Range = tuple[float, float]

HUGGING_FACE = "huggingface_hub"
# text_impacts' hosting-service names, mapped to EcoLogits' internal provider names.
_INTERNAL_PROVIDER = {
    "anthropic": "anthropic",
    "openai": "openai",
    "google": "google_genai",
    "mistralai": "mistralai",
    HUGGING_FACE: HUGGING_FACE,
}
FIT_TOKENS = 1000
CHECK_TOKENS = (37, 537, 4321)
# The steps of EcoLogits' calculation the page itemizes, each for one request.
STEP_NAMES = (
    "gpus_kwh",
    "server_kwh",
    "energy_kwh",
    "embodied_kg",
    "gwp_kg",
    "cooling_l",
    "water_l",
    "seconds",
)


# The results of EcoLogits' calculation that the page's steps are built from.
_DAG_STEPS = (
    "gpu_required_count",
    "gpu_energy",
    "server_energy",
    "request_energy",
    "request_it_energy",
    "request_usage_gwp",
    "request_embodied_gwp",
    "request_usage_wcf",
    "generation_latency",
)


@dataclass(frozen=True)
class Estimate:
    """One request's estimate, each figure as (low, high)."""

    energy_kwh: Range
    gwp_kgco2eq: Range
    water_l: Range


def as_range(value: Any) -> Range:
    """EcoLogits gives a float, or a range with ``min`` and ``max``."""
    if hasattr(value, "min") and hasattr(value, "max"):
        return (float(value.min), float(value.max))
    return (float(value), float(value))


def reported(impacts: Any, name: str) -> Estimate:
    """The three figures the page shows, from EcoLogits' answer for one request."""
    if impacts.errors:
        raise ValueError(f"EcoLogits gave no estimate for {name}: {impacts.errors}")
    if impacts.energy is None or impacts.gwp is None or impacts.wcf is None:
        raise ValueError(f"EcoLogits left out a figure for {name}")
    return Estimate(as_range(impacts.energy.value), as_range(impacts.gwp.value), as_range(impacts.wcf.value))


def _single(value: object) -> float:
    """One figure of EcoLogits' calculation, which is a range only when it was given a range."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"EcoLogits gave {value!r} where the page expects a single figure")
    return value


def internal_provider(stand_in: StandIn) -> str:
    return _INTERNAL_PROVIDER[stand_in.provider]


def find_model(stand_in: StandIn) -> Any:
    found = models.find_model(provider=internal_provider(stand_in), model_name=stand_in.name)
    if found is None:
        raise ValueError(f"EcoLogits has no model {stand_in.name!r} for {stand_in.provider!r}")
    return found


def image_model_names() -> set[str]:
    """The name of every image model in EcoLogits' list."""
    return {model.name for model in models.list_models() if "image" in model.name}


def parameters(found: Any) -> tuple[Any, Any]:
    """(active, total) parameters in billions; the same for a dense model."""
    params = found.architecture.parameters
    if hasattr(params, "active"):
        return params.active, params.total
    return params, params


def _hosted_estimate(stand_in: StandIn, tokens: int, zone: str | None) -> Estimate:
    impacts = text_impacts(
        f"{stand_in.provider}/{stand_in.name}",
        input_tokens=0,
        output_tokens=tokens,
        datacenter_location=zone,
    )
    return reported(impacts, stand_in.name)


def _open_estimate(stand_in: StandIn, tokens: int, zone: str | None) -> Estimate:
    """EcoLogits' own calculation, with its Hugging Face data-center settings.

    text_impacts doesn't serve Hugging Face models yet, so this calls the
    calculation underneath it with the same inputs text_impacts would use.
    """
    found = find_model(stand_in)
    active, total = parameters(found)
    config = PROVIDER_CONFIG_MAP[HUGGING_FACE]
    used_zone = zone or config.datacenter_location
    mix = electricity_mixes.find_electricity_mix(zone=used_zone)
    if mix is None:
        raise ValueError(f"EcoLogits has no electricity mix for zone {used_zone!r}")
    impacts = compute_llm_impacts(
        model_active_parameter_count=active,
        model_total_parameter_count=total,
        output_token_count=tokens,
        if_electricity_mix_adpe=mix.adpe,
        if_electricity_mix_pe=mix.pe,
        if_electricity_mix_gwp=mix.gwp,
        if_electricity_mix_wue=mix.wue,
        datacenter_pue=config.datacenter_pue,
        datacenter_wue=config.datacenter_wue,
        tps=found.deployment.tps if found.deployment else None,
        ttft=found.deployment.ttft if found.deployment else None,
    )
    return Estimate(as_range(impacts.energy.value), as_range(impacts.gwp.value), as_range(impacts.wcf.value))


def estimate(stand_in: StandIn, tokens: int, zone: str | None) -> Estimate:
    """EcoLogits' estimate for one request; ``zone`` None is the provider's default."""
    if stand_in.provider == HUGGING_FACE:
        return _open_estimate(stand_in, tokens, zone)
    return _hosted_estimate(stand_in, tokens, zone)


def _zone_mix(stand_in: StandIn, zone: str | None) -> Any:
    used_zone = zone or PROVIDER_CONFIG_MAP[internal_provider(stand_in)].datacenter_location
    mix = electricity_mixes.find_electricity_mix(zone=used_zone)
    if mix is None:
        raise ValueError(f"EcoLogits has no electricity mix for zone {used_zone!r}")
    return mix


@cache
def steps(stand_in: StandIn, tokens: int, end: int) -> dict[str, float]:
    """EcoLogits' intermediate results at the low (0) or high (1) end of its ranges.

    EcoLogits gives a range when a model's size or a data-center figure is a
    range. Its lowest result takes the low end of each, and its highest the
    high end, so one run of its calculation at each end gives every step
    behind the two figures. ``step_lines`` checks the totals against
    ``estimate``.
    """
    found = find_model(stand_in)
    active, total = (as_range(value)[end] for value in parameters(found))
    config = PROVIDER_CONFIG_MAP[internal_provider(stand_in)]
    pue = as_range(config.datacenter_pue)[end]
    wue = as_range(config.datacenter_wue)[end]
    mix = _zone_mix(stand_in, None)
    dag = compute_llm_impacts_dag(
        model_active_parameter_count=active,
        model_total_parameter_count=total,
        output_token_count=tokens,
        request_latency=math.inf,
        if_electricity_mix_adpe=mix.adpe,
        if_electricity_mix_pe=mix.pe,
        if_electricity_mix_gwp=mix.gwp,
        if_electricity_mix_wue=mix.wue,
        datacenter_pue=pue,
        datacenter_wue=wue,
        tps=found.deployment.tps if found.deployment else None,
        ttft=found.deployment.ttft if found.deployment else None,
    )
    result = {name: _single(dag[name]) for name in _DAG_STEPS}
    gpus_kwh = result["gpu_required_count"] * result["gpu_energy"]
    it_kwh = gpus_kwh + result["server_energy"]
    # The page splits each total into these parts, so the parts must rebuild EcoLogits' totals.
    rebuilt = (
        ("energy", pue * it_kwh, result["request_energy"]),
        ("electricity emissions", result["request_energy"] * mix.gwp, result["request_usage_gwp"]),
        ("water", it_kwh * wue + result["request_energy"] * mix.wue, result["request_usage_wcf"]),
    )
    for name, mine, theirs in rebuilt:
        if not math.isclose(mine, theirs, rel_tol=1e-9, abs_tol=1e-18):
            raise ValueError(f"{stand_in.name}: the parts of {name} don't add up to EcoLogits' figure")
    return {
        "gpus_kwh": gpus_kwh,
        "server_kwh": result["server_energy"],
        "energy_kwh": result["request_energy"],
        "embodied_kg": result["request_embodied_gwp"],
        "gwp_kg": result["request_usage_gwp"] + result["request_embodied_gwp"],
        # The data center's own share of EcoLogits' water figure; power stations use the rest.
        "cooling_l": result["request_it_energy"] * wue,
        "water_l": result["request_usage_wcf"],
        "seconds": result["generation_latency"],
        "gpu_count": result["gpu_required_count"],
    }


def _check_steps_match_estimate(stand_in: StandIn, tokens: int) -> None:
    """The itemized steps must add up to the figures EcoLogits reports."""
    reported = estimate(stand_in, tokens, None)
    for end in (0, 1):
        itemized = steps(stand_in, tokens, end)
        pairs = (
            (itemized["energy_kwh"], reported.energy_kwh[end]),
            (itemized["gwp_kg"], reported.gwp_kgco2eq[end]),
            (itemized["water_l"], reported.water_l[end]),
        )
        for mine, theirs in pairs:
            if not math.isclose(mine, theirs, rel_tol=1e-9, abs_tol=1e-18):
                raise ValueError(f"{stand_in.name}: itemized steps don't match EcoLogits' estimate")


def step_lines(stand_in: StandIn) -> dict[str, Any]:
    """Each step as a straight line in output tokens, for the low and high ends."""
    ends = []
    for end in (0, 1):
        start = steps(stand_in, 0, end)
        finish = steps(stand_in, FIT_TOKENS, end)
        lines = {name: (start[name], (finish[name] - start[name]) / FIT_TOKENS) for name in STEP_NAMES}
        for tokens in CHECK_TOKENS:
            actual = steps(stand_in, tokens, end)
            for name, (base, per_token) in lines.items():
                if not math.isclose(base + per_token * tokens, actual[name], rel_tol=1e-9, abs_tol=1e-18):
                    raise ValueError(f"{stand_in.name}: step {name} is not a straight line")
        ends.append(lines)
    for tokens in (0, *CHECK_TOKENS):
        _check_steps_match_estimate(stand_in, tokens)
    return {
        "low": ends[0],
        "high": ends[1],
        "gpu_count": [steps(stand_in, FIT_TOKENS, end)["gpu_count"] for end in (0, 1)],
    }


def describe_stand_in(stand_in: StandIn) -> dict[str, Any]:
    """The figures EcoLogits uses for this model, for the page's explanation."""
    found = find_model(stand_in)
    active, total = parameters(found)
    config = PROVIDER_CONFIG_MAP[internal_provider(stand_in)]
    return {
        "label": stand_in.label,
        "ecologits_id": f"{stand_in.provider}/{stand_in.name}",
        "architecture": found.architecture.type.value,
        "active_b": as_range(active),
        "total_b": as_range(total),
        "size_published": not any(w.code == "model-arch-not-released" for w in found.warnings),
        "tokens_per_second": found.deployment.tps if found.deployment else None,
        "first_token_s": found.deployment.ttft if found.deployment else None,
        "pue": as_range(config.datacenter_pue),
        "onsite_water_l_per_kwh": as_range(config.datacenter_wue),
        "default_zone": config.datacenter_location,
        # Where a reader can check these figures in EcoLogits' own files.
        "model_url": model_url(internal_provider(stand_in), stand_in.name),
        "settings_url": settings_url(internal_provider(stand_in)),
    }


def check_place(stand_in: StandIn, zone: str) -> None:
    """EcoLogits' estimate for a country must be the page's arithmetic on that country's electricity.

    The page keeps, for each model, the energy of an answer and the two parts
    that are the same in every country: making the hardware, and cooling the
    data center. For a country it adds the energy times that country's
    greenhouse gas, or water, for each kWh of electricity. This checks that
    sum against EcoLogits' own estimate for the country.
    """
    mix = _zone_mix(stand_in, zone)
    for tokens in (0, *CHECK_TOKENS):
        reported = estimate(stand_in, tokens, zone)
        for end in (0, 1):
            itemized = steps(stand_in, tokens, end)
            energy = itemized["energy_kwh"]
            pairs = (
                ("energy", energy, reported.energy_kwh[end]),
                ("greenhouse gas", itemized["embodied_kg"] + energy * mix.gwp, reported.gwp_kgco2eq[end]),
                ("water", itemized["cooling_l"] + energy * mix.wue, reported.water_l[end]),
            )
            for name, mine, theirs in pairs:
                if not math.isclose(mine, theirs, rel_tol=1e-9, abs_tol=1e-18):
                    raise ValueError(f"{stand_in.name} in {zone}: the page's {name} is not EcoLogits' figure")


# EcoLogits' notes on a country's electricity. The first is about water, which the page shows.
# The other two are about measures the page doesn't show.
_WORLD_WATER = "electricity-mix-wue-world"
_OTHER_NOTES = frozenset({"electricity-mix-adpe-world", "electricity-mix-pe-world"})


def describe_zone(zone: str) -> dict[str, Any]:
    mix = electricity_mixes.find_electricity_mix(zone=zone)
    if mix is None:
        raise ValueError(f"EcoLogits has no electricity mix for zone {zone!r}")
    notes = {w.code for w in mix.warnings}
    if notes - _OTHER_NOTES - {_WORLD_WATER}:
        raise ValueError(f"EcoLogits has a note on {zone} the page doesn't know: {sorted(notes)}")
    return {
        "gwp_kg_per_kwh": mix.gwp,
        "water_l_per_kwh": mix.wue,
        # EcoLogits has no water figure for this country's power stations, so it uses the world's.
        "world_water": _WORLD_WATER in notes,
        "source_url": zone_url(zone),
    }
