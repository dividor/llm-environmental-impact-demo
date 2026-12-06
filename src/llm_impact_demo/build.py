"""Build the self-contained demo page: ``uv run build-demo``.

Reads each task's published token count, runs EcoLogits for every model and country,
and writes ``outputs/demo/index.html`` with the figures, fonts, styles and
script inside it, so the page loads nothing from anywhere else.
"""

from __future__ import annotations

import base64
import html
import json
import re
import tomllib
from importlib.metadata import version
from pathlib import Path
from typing import Any

import tiktoken

from llm_impact_demo.catalog import (
    CLAIM_SOURCES,
    COMPARISON_SOURCES,
    HUGGING_FACE,
    IMAGE_MODELS,
    IMAGE_PRICING,
    IMAGE_REQUEST,
    MODELS,
    OPENAI_IMAGE_CALCULATOR,
    UNESTIMATED_IMAGES,
    VIDEO_MODELS,
    VIDEO_REQUEST,
    CheckedSource,
    DemoModel,
    ImageModel,
    UnestimatedImage,
    internal_provider,
)
from llm_impact_demo.estimates import (
    check_place,
    describe_stand_in,
    describe_zone,
    image_model_names,
    step_lines,
)
from llm_impact_demo.places import CLOUD_LISTS, places
from llm_impact_demo.sources import page_links
from llm_impact_demo.video import (
    check_video_place,
    describe_video_model,
    frames,
    makes,
    video_names,
    video_steps,
)

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
FONTS = ROOT / "assets" / "fonts"
OUTPUT = ROOT / "outputs" / "demo" / "index.html"
# OpenAI's tokenizer stands in for every model's: each counts a little differently.
TOKENIZER = "o200k_base"
_FONT_FACES = (
    ("Open Sans", 400, "open-sans-latin-400-normal.woff2"),
    ("Open Sans", 600, "open-sans-latin-600-normal.woff2"),
    ("Open Sans", 700, "open-sans-latin-700-normal.woff2"),
    ("Poppins", 600, "poppins-latin-600-normal.woff2"),
)
_PROVIDER_NAMES = {
    "anthropic": "Anthropic",
    "openai": "OpenAI",
    "google_genai": "Google",
    "mistralai": "Mistral AI",
    HUGGING_FACE: "Hugging Face (open models)",
}
# A link in the template: {{LINK:method}} is the page_links entry named method.
_LINK = re.compile(r"\{\{LINK:(\w+)\}\}")


def _round(value: float) -> float:
    return float(f"{value:.7g}")


def token_pieces(encoding: tiktoken.Encoding, text: str) -> list[str]:
    """The text split where the tokenizer splits it, so the page can show tokens.

    A character of several bytes can be split between tokens; those tokens
    are kept together as one piece.
    """
    pieces: list[str] = []
    pending = b""
    for token in encoding.encode(text):
        pending += encoding.decode_single_token_bytes(token)
        try:
            piece = pending.decode("utf-8")
        except UnicodeDecodeError:
            continue
        pieces.append(piece)
        pending = b""
    if pending or "".join(pieces) != text:
        raise ValueError("The token pieces don't rebuild the text")
    return pieces


def _tasks() -> list[dict[str, Any]]:
    data = tomllib.loads((ROOT / "data" / "sample_requests.toml").read_text(encoding="utf-8"))
    return data["request"]


def task_sources() -> list[tuple[int, str]]:
    """Each link to the source of a task's token count, with the count it should give."""
    return [
        (item["tokens"], part["url"]) for item in _tasks() for part in item["basis"] if isinstance(part, dict)
    ]


def image_sources() -> tuple[ImageModel, ...]:
    """The image models, each with the page that gives its token count and the words that give it."""
    return IMAGE_MODELS


def comparison_sources() -> list[CheckedSource]:
    """The source of each everyday comparison the page offers in place of Wh, grams and mL."""
    return list(COMPARISON_SOURCES.values())


def claim_sources() -> list[CheckedSource]:
    """The source of each thing the page states as fact beyond its figures."""
    return list(CLAIM_SOURCES.values())


def unestimated_sources() -> list[CheckedSource]:
    """Each image model the page lists with no estimate, with its maker's page of prices."""
    return [image.source for image in UNESTIMATED_IMAGES]


def _unestimated_entry(image: UnestimatedImage) -> dict[str, str]:
    """A row with no bar: the model, who makes it, how it is priced and where its maker says so."""
    return {
        "label": image.label,
        "maker": image.maker,
        "priced": image.priced,
        "source": image.source.url,
        "source_label": image.source.label,
    }


def load_requests(encoding: tiktoken.Encoding) -> list[dict[str, Any]]:
    """The text tasks: a published count of answer tokens, and an example answer of that length."""
    requests = []
    for item in _tasks():
        turns = [(turn["prompt"].strip(), turn["answer"].strip()) for turn in item["turn"]]
        shown = sum(len(encoding.encode(answer)) for _, answer in turns)
        expected = item.get("shown_tokens", item["tokens"])
        if shown != expected:
            raise ValueError(f"The example for the task {item['id']} is {shown} tokens long, not {expected}")
        requests.append(
            {
                "id": item["id"],
                "label": item["label"],
                "plural": item["plural"],
                "basis": item["basis"],
                "example": item["example"],
                "turns": [
                    {"prompt": prompt, "pieces": token_pieces(encoding, answer)} for prompt, answer in turns
                ],
                "input_tokens": sum(len(encoding.encode(prompt)) for prompt, _ in turns),
                "output_tokens": item["tokens"],
                # Each answer of the example is a request of its own, so a conversation is several.
                "calls": len(turns),
            }
        )
    return requests


def _rounded_steps(stand_in: Any) -> dict[str, Any]:
    found = step_lines(stand_in)
    return {
        "gpu_count": found["gpu_count"],
        **{
            end: {name: [_round(base), _round(per_token)] for name, (base, per_token) in found[end].items()}
            for end in ("low", "high")
        },
    }


def _model_entry(model: DemoModel) -> dict[str, Any]:
    return {
        "id": model.id,
        "label": model.label,
        "maker": model.maker,
        "kind": model.kind,
        "assumption": model.assumption,
        "citations": [{"label": c.label, "url": c.url} for c in model.citations],
        "stand_ins": [
            {
                **describe_stand_in(s),
                # Who runs the model, as EcoLogits pictures it.
                "host": _PROVIDER_NAMES[internal_provider(s)],
                "steps": _rounded_steps(s),
            }
            for s in model.stand_ins
        ],
    }


def _image_request() -> dict[str, Any]:
    """The image tile. Its tokens differ by model, so each image model carries its own count."""
    return {
        "id": IMAGE_REQUEST.id,
        "label": IMAGE_REQUEST.label,
        "plural": IMAGE_REQUEST.plural,
        "kind": "image",
        "prompt": IMAGE_REQUEST.prompt,
        "input_tokens": 0,
        "output_tokens": 0,
        "width": IMAGE_REQUEST.width,
        "height": IMAGE_REQUEST.height,
    }


def _image_entry(image: ImageModel) -> dict[str, Any]:
    """A text model's entry, with the output tokens of one image and where that count comes from."""
    return {
        **_model_entry(image.model),
        "image_tokens": image.tokens,
        "image_source": image.source,
        "image_counted_by": image.counted_by,
        "image_basis": image.basis,
        "image_quality": image.quality,
    }


def _images() -> tuple[ImageModel, ...]:
    """The image models, which must include every image model EcoLogits lists."""
    named = {image.model.stand_ins[0].name for image in IMAGE_MODELS if image.model.kind == "known"}
    if named != image_model_names():
        raise ValueError(f"EcoLogits lists image models {sorted(image_model_names())}, not {sorted(named)}")
    return IMAGE_MODELS


def _video_request() -> dict[str, Any]:
    """The video tile. It has no tokens: EcoLogits estimates a video from its size and length."""
    width, height = (int(side) for side in VIDEO_REQUEST.resolution.split("x"))
    return {
        "id": VIDEO_REQUEST.id,
        "label": VIDEO_REQUEST.label,
        "plural": VIDEO_REQUEST.plural,
        "kind": "video",
        "prompt": VIDEO_REQUEST.prompt,
        "pieces": [],
        "input_tokens": 0,
        "output_tokens": 0,
        "width": width,
        "height": height,
        "seconds": VIDEO_REQUEST.seconds,
        "frames": frames(VIDEO_REQUEST),
    }


def _video_entry(name: str) -> dict[str, Any]:
    """A video model, shaped like a text model so the page reads both the same way.

    One video has one figure for each step, so each step is a line that doesn't
    rise with tokens.
    """
    label, maker = VIDEO_MODELS[name]
    described = describe_video_model(name, VIDEO_REQUEST)
    steps = {
        end: {step: [_round(value), 0.0] for step, value in video_steps(name, VIDEO_REQUEST, at).items()}
        for at, end in enumerate(("low", "high"))
    }
    return {
        "id": name,
        "label": label,
        "maker": maker,
        "kind": "known",
        "video": True,
        "stand_ins": [{**described, "label": label, "host": maker, "steps": steps}],
    }


def _videos(codes: list[str]) -> list[str]:
    """The video models that can make the page's video, each checked in every country."""
    unnamed = set(video_names()) - set(VIDEO_MODELS)
    if unnamed:
        raise ValueError(f"EcoLogits has video models the page has no name for: {sorted(unnamed)}")
    names = [name for name in video_names() if makes(name, VIDEO_REQUEST)]
    for name in names:
        home = describe_video_model(name, VIDEO_REQUEST)["default_zone"]
        if home not in codes:
            raise ValueError(f"EcoLogits assumes {name} runs in {home}, which the page doesn't list")
        for code in codes:
            check_video_place(name, VIDEO_REQUEST, code)
    return names


def build_data() -> dict[str, Any]:
    encoding = tiktoken.get_encoding(TOKENIZER)
    regions = places()
    codes = [code for code, _ in regions]
    images = _images()
    stand_ins = [s for m in (*MODELS, *(image.model for image in images)) for s in m.stand_ins]
    unlisted = {describe_stand_in(s)["default_zone"] for s in stand_ins} - set(codes)
    if unlisted:
        raise ValueError(f"EcoLogits assumes a model runs in {sorted(unlisted)}, which the page doesn't list")
    # The page works out each country's figures from its electricity, so every model is checked in every one.
    for stand_in in stand_ins:
        for code in codes:
            check_place(stand_in, code)
    requests = load_requests(encoding)
    videos = _videos(codes)
    return {
        "ecologits_version": version("ecologits"),
        "links": {
            **page_links(),
            "image_pricing": IMAGE_PRICING,
            "openai_image_calculator": OPENAI_IMAGE_CALCULATOR,
            **{f"claim_{key}": source.url for key, source in CLAIM_SOURCES.items()},
            **{f"cloud_{key}": url for key, (_, url) in CLOUD_LISTS.items()},
            "comparisons": {
                key: {"label": source.label, "url": source.url} for key, source in COMPARISON_SOURCES.items()
            },
        },
        "tokenizer": TOKENIZER,
        "regions": [{"code": code, "label": label} for code, label in regions],
        "zones": {code: describe_zone(code) for code in codes},
        "requests": [*requests, _image_request(), _video_request()],
        "models": [_model_entry(m) for m in MODELS],
        "image_models": [_image_entry(image) for image in images],
        "unestimated_images": [_unestimated_entry(image) for image in UNESTIMATED_IMAGES],
        "video_models": [_video_entry(name) for name in videos],
    }


def _font_css() -> str:
    faces = []
    for family, weight, filename in _FONT_FACES:
        encoded = base64.b64encode((FONTS / filename).read_bytes()).decode("ascii")
        faces.append(
            f"@font-face {{ font-family: '{family}'; font-style: normal; font-weight: {weight}; "
            f"font-display: swap; src: url('data:font/woff2;base64,{encoded}') format('woff2'); }}"
        )
    return "\n".join(faces)


def _range_text(low: float, high: float) -> str:
    """A setting as EcoLogits' code gives it, or its range, so a reader can match the two."""
    if low == high:
        return f"{low:g}"
    return f"{low:g} to {high:g}"


def _provider_table(data: dict[str, Any]) -> str:
    """Each company's data-center settings, as EcoLogits assumes them for text and for video."""
    seen: dict[str, tuple[Any, ...]] = {}
    for model in [*data["models"], *data["image_models"], *data["video_models"]]:
        for stand_in in model["stand_ins"]:
            settings = (stand_in["default_zone"], *stand_in["pue"], *stand_in["onsite_water_l_per_kwh"])
            if seen.setdefault(stand_in["host"], settings) != settings:
                raise ValueError(f"EcoLogits has two sets of data-center settings for {stand_in['host']}")
    names = {region["code"]: region["label"] for region in data["regions"]}
    rows = []
    for host, (zone, pue_low, pue_high, water_low, water_high) in seen.items():
        rows.append(
            "<tr>"
            f"<td>{html.escape(host)}</td>"
            f"<td>{html.escape(names[zone])}</td>"
            f"<td>{_range_text(pue_low, pue_high)}</td>"
            f"<td>{_range_text(water_low, water_high)}</td>"
            "</tr>"
        )
    return (
        '<div class="table-scroll" role="region" aria-label="Data-center settings by provider" tabindex="0">'
        '<table><thead><tr><th scope="col">Who runs the model</th>'
        '<th scope="col">Where EcoLogits assumes it runs</th>'
        '<th scope="col">Energy overhead of the building (PUE)</th>'
        '<th scope="col">Cooling water on site (liters per kWh)</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def _region_table(data: dict[str, Any]) -> str:
    rows = []
    for region in data["regions"]:
        info = data["zones"][region["code"]]
        note = " *" if info["world_water"] else ""
        rows.append(
            "<tr>"
            f"<td>{html.escape(region['label'])}</td>"
            f"<td>{info['gwp_kg_per_kwh'] * 1000:,.0f}</td>"
            f"<td>{info['water_l_per_kwh']:.1f}{note}</td>"
            "</tr>"
        )
    return (
        '<div class="table-scroll tall" role="region" aria-label="Electricity by country" tabindex="0">'
        '<table><thead><tr><th scope="col">Country</th>'
        '<th scope="col">Greenhouse gas per kWh (g CO₂e)</th>'
        '<th scope="col">Water per kWh (liters)</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        '<p class="note">* EcoLogits has no water figure for this country\'s power stations, '
        "so it uses the world average.</p>"
    )


def _page_link(data: dict[str, Any], name: str) -> str:
    link = data["links"].get(name)
    if not isinstance(link, str):
        raise ValueError(f"The template asks for a link named {name!r}, which the page doesn't have")
    return link


# Shown at the top of the caveats pop-up and at the foot of the page.
DISCLAIMER = (
    '<div class="unit-banner notice"><span class="unit-emoji" aria-hidden="true">🔍</span>'
    '<strong class="unit-title">This page is independent.</strong>'
    '<p class="unit-text">It is not affiliated with EcoLogits or endorsed by it. '
    "It was made with care, but it can still be wrong. Please check any figure that matters to you against "
    '<a href="https://ecologits.ai">EcoLogits itself</a> and the sources linked on this page '
    "before you rely on it.</p></div>"
)


# The image model whose stand-in's speed the caveats set beside what its maker says of it.
SPEED_EXAMPLE = "Nano Banana 2 Lite"


def stand_in_seconds(data: dict[str, Any], label: str) -> str:
    """How long EcoLogits pictures an image model's stand-in taking to write one image's tokens."""
    found = [model for model in data["image_models"] if model["label"] == label]
    if len(found) != 1:
        raise ValueError(f"The page has {len(found)} image models called {label!r}, and the caveats need one")
    tokens = found[0]["image_tokens"]
    seconds = [
        base + per_token * tokens
        for stand_in in found[0]["stand_ins"]
        for base, per_token in (stand_in["steps"][end]["seconds"] for end in ("low", "high"))
    ]
    low, high = round(min(seconds)), round(max(seconds))
    return f"about {low} seconds" if low == high else f"{low} to {high} seconds"


def render(data: dict[str, Any]) -> str:
    template = (WEB / "demo.html").read_text(encoding="utf-8")
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # The page's arithmetic is a file of its own, which the tests load without a browser.
    figures = (WEB / "figures.js").read_text(encoding="utf-8")
    script = figures + (WEB / "demo.js").read_text(encoding="utf-8").replace("__DEMO_DATA__", data_json)
    replacements = {
        "{{FONTS}}": _font_css(),
        "{{STYLE}}": (WEB / "demo.css").read_text(encoding="utf-8"),
        "{{SCRIPT}}": script,
        "{{SAMPLE_IMAGE}}": (WEB / "banana.svg").read_text(encoding="utf-8"),
        "{{DISCLAIMER}}": DISCLAIMER,
        "{{ECOLOGITS_VERSION}}": html.escape(data["ecologits_version"]),
        "{{PROVIDER_TABLE}}": _provider_table(data),
        "{{REGION_TABLE}}": _region_table(data),
        # The world average is on the list too, and is not a country.
        "{{COUNTRY_COUNT}}": str(len(data["regions"]) - 1),
        "{{UNESTIMATED_COUNT}}": str(len(data["unestimated_images"])),
        "{{NANO_LITE_SECONDS}}": stand_in_seconds(data, SPEED_EXAMPLE),
    }
    page = template
    for placeholder, value in replacements.items():
        if placeholder not in page:
            raise ValueError(f"The template has no {placeholder}")
        page = page.replace(placeholder, value)
    if not _LINK.search(page):
        raise ValueError("The template has no {{LINK:...}}")
    return _LINK.sub(lambda found: html.escape(_page_link(data, found.group(1))), page)


def main() -> None:
    data = build_data()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(data), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
