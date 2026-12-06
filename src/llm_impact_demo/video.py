"""EcoLogits' estimates for making a video, itemized the way the page shows them.

EcoLogits estimates a video from its resolution and length. It works out how
long the model takes to make the video, and multiplies that time by the power
of the server it pictures. The page shows one video, so each step is one
figure, checked here against EcoLogits' own estimate.
"""

from __future__ import annotations

import json
import math
from functools import cache
from typing import Any

from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.estimations.video import (
    duration_to_frames,
    parse_resolution,
    parse_value_or_range,
    video_impacts,
)
from ecologits.impacts.video import compute_video_impacts_dag

from llm_impact_demo.catalog import VideoRequest
from llm_impact_demo.estimates import Estimate, reported
from llm_impact_demo.ranges import as_range
from llm_impact_demo.sources import PACKAGE, VIDEO_MODELS, video_model_url, video_settings_url

_DATA = json.loads((PACKAGE / VIDEO_MODELS).read_text(encoding="utf-8"))
_MODELS: dict[str, dict[str, Any]] = {model["model_name"]: model for model in _DATA["models"]}


def video_names() -> list[str]:
    """Every video model in EcoLogits' data."""
    return list(_MODELS)


def makes(name: str, request: VideoRequest) -> bool:
    """Whether EcoLogits lists this resolution and length among the ones the model can make."""
    can = _MODELS[name]["capabilities"]
    size = list(parse_resolution(request.resolution))
    return size in can["resolutions"] and duration_to_frames(request.seconds) in can["frames_count"]


def frames(request: VideoRequest) -> int:
    """The number of frames EcoLogits counts in a video of this length."""
    return duration_to_frames(request.seconds)


def _settings(name: str) -> dict[str, Any]:
    return _DATA["provider_configurations"][_MODELS[name]["provider"]]


def _mix(zone: str) -> Any:
    mix = electricity_mixes.find_electricity_mix(zone=zone)
    if mix is None:
        raise ValueError(f"EcoLogits has no electricity mix for zone {zone!r}")
    return mix


def video_estimate(name: str, request: VideoRequest, zone: str | None) -> Estimate:
    """EcoLogits' estimate for the video, where it assumes the model runs or in the given country."""
    impacts = video_impacts(
        model_name=name, resolution=request.resolution, duration=request.seconds, datacenter_location=zone
    )
    return reported(impacts, name)


@cache
def video_steps(name: str, request: VideoRequest, end: int) -> dict[str, float]:
    """EcoLogits' intermediate results at the low (0) or high (1) end of its ranges.

    The range comes from the server's power, which EcoLogits gives as a low
    and a high measurement, and from any data-center setting that is a range.
    """
    model = _MODELS[name]
    settings = _settings(name)
    hardware = _DATA["hardware_configurations"][model["hardware"]]
    pue = as_range(parse_value_or_range(settings["datacenter_pue"]))[end]
    wue = as_range(parse_value_or_range(settings["datacenter_wue"]))[end]
    mix = _mix(settings["datacenter_location"])
    width, height = parse_resolution(request.resolution)
    result = compute_video_impacts_dag(
        video_width=width,
        video_height=height,
        video_frames_count=duration_to_frames(request.seconds),
        request_latency=math.inf,
        # EcoLogits' data gives the server's power in W. Its calculation takes kW.
        server_accelerator_power=_server_kw(name)[end],
        if_electricity_mix_adpe=mix.adpe,
        if_electricity_mix_pe=mix.pe,
        if_electricity_mix_gwp=mix.gwp,
        if_electricity_mix_wue=mix.wue,
        datacenter_pue=pue,
        datacenter_wue=wue,
        accelerator_embodied_gwp=hardware["accelerator_embodied"]["gwp"],
        accelerator_embodied_adpe=hardware["accelerator_embodied"]["adpe"],
        accelerator_embodied_pe=hardware["accelerator_embodied"]["pe"],
        server_embodied_gwp=hardware["server_embodied"]["gwp"],
        server_embodied_adpe=hardware["server_embodied"]["adpe"],
        server_embodied_pe=hardware["server_embodied"]["pe"],
        server_accelerator_count=hardware["number_of_accelerators"],
        # EcoLogits' own estimate is for a video with sound where the model makes sound.
        **{**model["regression_parameters"], "non_audio_weight": 1.0},
    )
    return {
        "server_kwh": result["server_accelerator_energy"],
        "energy_kwh": result["request_energy"],
        "embodied_kg": result["request_embodied_gwp"],
        # The data center's own share of EcoLogits' water figure; power stations use the rest.
        "cooling_l": result["server_accelerator_energy"] * wue,
        "seconds": result["generation_latency"],
    }


def _server_kw(name: str) -> tuple[float, float]:
    power = _DATA["hardware_configurations"][_MODELS[name]["hardware"]]["server_power"]
    return (power["p2_5"] / 1000, power["p97_5"] / 1000)


def check_video_place(name: str, request: VideoRequest, zone: str) -> None:
    """EcoLogits' estimate for a country must be the page's arithmetic on that country's electricity.

    The page adds the video's energy times the country's greenhouse gas, or
    water, for each kWh to the part that is the same everywhere, as it does
    for a text answer.
    """
    mix = _mix(zone)
    reported = video_estimate(name, request, zone)
    for end in (0, 1):
        itemized = video_steps(name, request, end)
        energy = itemized["energy_kwh"]
        pairs = (
            ("energy", energy, reported.energy_kwh[end]),
            ("greenhouse gas", itemized["embodied_kg"] + energy * mix.gwp, reported.gwp_kgco2eq[end]),
            ("water", itemized["cooling_l"] + energy * mix.wue, reported.water_l[end]),
        )
        for what, mine, theirs in pairs:
            if not math.isclose(mine, theirs, rel_tol=1e-9, abs_tol=1e-18):
                raise ValueError(f"{name} in {zone}: the page's {what} is not EcoLogits' figure")


def describe_video_model(name: str, request: VideoRequest) -> dict[str, Any]:
    """The figures EcoLogits uses for this video model, for the page's explanation."""
    model = _MODELS[name]
    settings = _settings(name)
    hardware = _DATA["hardware_configurations"][model["hardware"]]
    return {
        "ecologits_id": name,
        "pue": as_range(parse_value_or_range(settings["datacenter_pue"])),
        "onsite_water_l_per_kwh": as_range(parse_value_or_range(settings["datacenter_wue"])),
        "default_zone": settings["datacenter_location"],
        "server_kw": _server_kw(name),
        "chips": hardware["number_of_accelerators"],
        "makes_sound": model["capabilities"]["audio_generation"],
        # Where a reader can check these figures in EcoLogits' own files.
        "model_url": video_model_url(name),
        "settings_url": video_settings_url(model["provider"]),
    }
