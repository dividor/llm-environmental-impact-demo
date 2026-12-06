"""The models and places the demo offers, and how each model is estimated.

There are three kinds of text model:

- **known**: EcoLogits has the model, served by the company that made it.
  ``text_impacts`` estimates it directly.
- **open**: open-weight models you could run yourself. EcoLogits lists them
  under Hugging Face, which ``text_impacts`` doesn't serve yet, so the demo
  calls EcoLogits' own calculation with the model's parameter counts.
- **estimated**: EcoLogits has no figures for the model. Following Evidence
  Lab, the demo runs EcoLogits as if one or more similar models it does know
  had written the same tokens, and shows the range they span.

Video models and image models are listed separately, further down. EcoLogits
estimates a video from its size and length. It has no estimate for images: the
image models it lists are estimated like text models, from output tokens. Image
models whose makers publish no token count are listed too, with no estimate.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from llm_impact_demo.sources import docs_url

Kind = Literal["known", "open", "estimated"]


@dataclass(frozen=True)
class StandIn:
    """One EcoLogits model a demo model is estimated as.

    ``provider`` is an EcoLogits provider: a ``text_impacts`` hosting service
    (``anthropic``, ``openai``, ``google``, ``mistralai``) or ``huggingface_hub``.
    """

    label: str
    provider: str
    name: str


HUGGING_FACE = "huggingface_hub"
# text_impacts' hosting-service names, mapped to the provider names EcoLogits uses in its model list.
_INTERNAL_PROVIDER = {
    "anthropic": "anthropic",
    "openai": "openai",
    "google": "google_genai",
    "mistralai": "mistralai",
    HUGGING_FACE: HUGGING_FACE,
}


def internal_provider(stand_in: StandIn) -> str:
    """The provider EcoLogits' model list files this model under."""
    return _INTERNAL_PROVIDER[stand_in.provider]


@dataclass(frozen=True)
class Citation:
    label: str
    url: str


@dataclass(frozen=True)
class DemoModel:
    id: str
    label: str
    maker: str
    kind: Kind
    stand_ins: tuple[StandIn, ...]
    # Why the figures rest on other models, for the estimated kind.
    assumption: str | None = None
    citations: tuple[Citation, ...] = field(default=())


def _same(label: str, provider: str, name: str, maker: str, kind: Kind) -> DemoModel:
    """A model EcoLogits knows by itself."""
    return DemoModel(
        id=f"{provider}/{name}",
        label=label,
        maker=maker,
        kind=kind,
        stand_ins=(StandIn(label, provider, name),),
    )


_HAIKU_45 = StandIn("Claude Haiku 4.5", "anthropic", "claude-haiku-4-5")
_SONNET_46 = StandIn("Claude Sonnet 4.6", "anthropic", "claude-sonnet-4-6")
_GPT_41_MINI = StandIn("GPT-4.1 mini", "openai", "gpt-4.1-mini")
_GPT_4O = StandIn("GPT-4o", "openai", "gpt-4o")
_GEMINI_25_FLASH = StandIn("Gemini 2.5 Flash", "google", "gemini-2.5-flash")
_GEMINI_38_FLASH = StandIn("Gemini 3.8 Flash", "google", "gemini-3.8-flash")
_GEMINI_31_FLASH_IMAGE = StandIn("Gemini 3.1 Flash Image", "google", "gemini-3.1-flash-image-preview")
_GEMINI_31_FLASH_LITE = StandIn("Gemini 3.1 Flash-Lite", "google", "gemini-3.1-flash-lite")
_LLAMA_31_70B = StandIn("Llama 3.1 70B Instruct", "huggingface_hub", "meta-llama/Meta-Llama-3.1-70B-Instruct")

# The same sources Evidence Lab cites for its Nova estimates.
_SAEF = (
    Citation(
        "Llopis-Garcia, G. (2026). Accounting for purchased artificial intelligence inference in "
        "corporate greenhouse gas inventories: a token-based method. Sustainable Production and "
        "Consumption 70, 320-347",
        "https://doi.org/10.1016/j.spc.2026.11.003",
    ),
    Citation(
        "SAEF dataset: its table of models puts Nova Lite in the small class and Nova Pro in the "
        "mid-size class",
        "https://doi.org/10.5281/zenodo.20443585",
    ),
    Citation(
        "Amazon: What is Amazon Nova? (no model sizes given)",
        "https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html",
    ),
)

MODELS: tuple[DemoModel, ...] = (
    _same("Claude Haiku 4.5", "anthropic", "claude-haiku-4-5", "Anthropic", "known"),
    _same("Claude Haiku 5.5", "anthropic", "claude-haiku-5-5", "Anthropic", "known"),
    _same("Claude Sonnet 4.6", "anthropic", "claude-sonnet-4-6", "Anthropic", "known"),
    _same("Claude Sonnet 5.5", "anthropic", "claude-sonnet-5-5", "Anthropic", "known"),
    _same("Claude Opus 5.5", "anthropic", "claude-opus-5-5", "Anthropic", "known"),
    _same("Claude Fable 5.2", "anthropic", "claude-fable-5-2", "Anthropic", "known"),
    _same("GPT-4.1 mini", "openai", "gpt-4.1-mini", "OpenAI", "known"),
    _same("GPT-5 mini", "openai", "gpt-5-mini", "OpenAI", "known"),
    _same("GPT-5.5", "openai", "gpt-5.5", "OpenAI", "known"),
    _same("GPT-6.2 Sol", "openai", "gpt-6.2-sol", "OpenAI", "known"),
    _same("GPT-6.2 Astra", "openai", "gpt-6.2-astra", "OpenAI", "known"),
    _same("Gemini 2.5 Flash", "google", "gemini-2.5-flash", "Google", "known"),
    _same("Gemini 3.8 Flash", "google", "gemini-3.8-flash", "Google", "known"),
    _same("Gemini 2.5 Pro", "google", "gemini-2.5-pro", "Google", "known"),
    _same("Gemini 4 Hydrogen", "google", "gemini-4-hydrogen", "Google", "known"),
    _same("Gemini 4 Neon", "google", "gemini-4-neon", "Google", "known"),
    _same("Gemini 4 Carbon", "google", "gemini-4-carbon", "Google", "known"),
    _same("Mistral Small", "mistralai", "mistral-small-2603", "Mistral AI", "known"),
    _same("Mistral Large 4", "mistralai", "mistral-large-4", "Mistral AI", "known"),
    _same(
        "Llama 3.1 8B Instruct", "huggingface_hub", "meta-llama/Meta-Llama-3.1-8B-Instruct", "Meta", "open"
    ),
    _same(
        "Llama 3.1 70B Instruct", "huggingface_hub", "meta-llama/Meta-Llama-3.1-70B-Instruct", "Meta", "open"
    ),
    _same("gpt-oss-20b", "huggingface_hub", "openai/gpt-oss-20b", "OpenAI", "open"),
    _same("gpt-oss-120b", "huggingface_hub", "openai/gpt-oss-120b", "OpenAI", "open"),
    DemoModel(
        id="estimated/llama-3.3-70b",
        label="Llama 3.3 70B Instruct",
        maker="Meta",
        kind="estimated",
        stand_ins=(_LLAMA_31_70B,),
        assumption=(
            "EcoLogits has no figures for Llama 3.3 70B. This page runs EcoLogits as if Llama 3.1 70B had "
            "written the same tokens. The two models have the same design and exactly the same number "
            "of parameters (70,553,706,496), which is mainly what EcoLogits' estimate depends on."
        ),
        citations=(
            Citation(
                "Hugging Face: Llama 3.3 70B Instruct",
                "https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct",
            ),
            Citation(
                "Hugging Face: Llama 3.1 70B Instruct",
                "https://huggingface.co/meta-llama/Llama-3.1-70B-Instruct",
            ),
        ),
    ),
    DemoModel(
        id="estimated/nova-2-lite",
        label="Amazon Nova 2 Lite",
        maker="Amazon",
        kind="estimated",
        stand_ins=(_HAIKU_45, _GPT_41_MINI, _GEMINI_25_FLASH, _GEMINI_38_FLASH),
        assumption=(
            "Amazon doesn't publish how big Nova 2 Lite is, and EcoLogits has no figures for it. SAEF, "
            "a published dataset of AI emission factors, puts Nova Lite in its small-model class. This "
            "page runs EcoLogits four times, as if each of four small models it covers had written the "
            "same tokens, and shows the range from the lowest result to the highest."
        ),
        citations=_SAEF,
    ),
    DemoModel(
        id="estimated/nova-pro",
        label="Amazon Nova Pro",
        maker="Amazon",
        kind="estimated",
        stand_ins=(_LLAMA_31_70B, _SONNET_46),
        assumption=(
            "Amazon doesn't publish how big Nova Pro is, and EcoLogits has no figures for it. SAEF puts "
            "Nova Pro in its mid-size class. This page runs EcoLogits twice, as if Llama 3.1 70B and Claude "
            "Sonnet 4.6 had each written the same tokens, and shows the range from the lower result to "
            "the higher."
        ),
        citations=_SAEF,
    ),
)


@dataclass(frozen=True)
class VideoRequest:
    """A video the page asks for. EcoLogits estimates it from its resolution and length."""

    id: str
    label: str
    # The name when it is done more than once, as in "10 1024x1024 images".
    plural: str
    prompt: str
    resolution: str
    seconds: int


# Eight seconds at 1280 by 720 pixels is the video that the study behind EcoLogits' method compares
# the models on (CLAIM_SOURCES["video_study"]). EcoLogits' data lists a set of lengths for each model,
# and the page shows the models whose set holds this one. A maker may sell other lengths than
# EcoLogits lists: it lists 10 seconds for Veo 3, which Google sold in clips of 4, 6 or 8 seconds.
VIDEO_REQUEST = VideoRequest(
    id="video",
    label="8-second video",
    plural="8-second videos",
    prompt="An eight-second video of waves rolling onto a beach at sunset.",
    resolution="1280x720",
    seconds=8,
)

# Every video model in EcoLogits' data, as (the name readers know it by, who makes it).
VIDEO_MODELS: dict[str, tuple[str, str]] = {
    "klingai/kling-v1.6": ("Kling 1.6", "Kling AI"),
    "klingai/kling-v2.6": ("Kling 2.6", "Kling AI"),
    "klingai/kling-v3": ("Kling 3", "Kling AI"),
    "bytedance/seedance-1.0": ("Seedance 1.0", "ByteDance"),
    "bytedance/seedance-1.5-pro": ("Seedance 1.5 Pro", "ByteDance"),
    "runway/gen-4.5": ("Runway Gen-4.5", "Runway"),
    "lightricks/ltx-2-t2va": ("LTX-2 with sound", "Lightricks"),
    "lightricks/ltx-2-t2v": ("LTX-2", "Lightricks"),
    "tencent/hunyuanvideo": ("HunyuanVideo", "Tencent"),
    "tencent/hunyuanvideo-1.5": ("HunyuanVideo 1.5", "Tencent"),
    "alibaba/wan2.1": ("Wan 2.1", "Alibaba"),
    "alibaba/wan2.2": ("Wan 2.2", "Alibaba"),
    "openai/sora-2-pro": ("Sora 2 Pro", "OpenAI"),
    "google/veo-3.0": ("Veo 3", "Google"),
    "google/veo-3.0-fast": ("Veo 3 Fast", "Google"),
    "google/veo-3.1": ("Veo 3.1", "Google"),
    "google/veo-3.1-fast": ("Veo 3.1 Fast", "Google"),
}


@dataclass(frozen=True)
class ImageRequest:
    """An image the page asks for. EcoLogits has no estimate for images, so it is counted in output tokens."""

    id: str
    label: str
    # The name when it is done more than once, as in "10 1024x1024 images".
    plural: str
    prompt: str
    width: int
    height: int


IMAGE_REQUEST = ImageRequest(
    id="image",
    label="1024x1024 image",
    plural="1024x1024 images",
    prompt="A picture of a banana on a table.",
    width=1024,
    height=1024,
)

# Google's page of prices, which gives the output tokens each of its image models counts for one image.
IMAGE_PRICING = "https://aistudio.google.com/docs/pricing"


# OpenAI's guide to making images. Its section on costs holds a calculator that gives the output
# tokens of one image for a model, a quality setting and a size.
OPENAI_IMAGE_GUIDE = "https://developers.openai.com/api/docs/guides/image-generation"
OPENAI_IMAGE_CALCULATOR = f"{OPENAI_IMAGE_GUIDE}#calculating-costs"
_OPENAI_MODEL_PAGES = "https://developers.openai.com/api/docs/models"

# The side of the grid of patches that calculator gives a square image at each quality setting.
_OPENAI_GRID = {"low": 16, "medium": 24, "high": 48}
# GPT-Image-2.6 counts more tokens for the same grid at its two lowest settings: this many tenths.
_OPENAI_26_TENTHS = {"low": 42, "medium": 33, "high": 10}


def openai_image_tokens(version: str, quality: str) -> int:
    """The output tokens OpenAI's calculator gives one image of the page's size.

    OpenAI's page doesn't write these counts down: its calculator works them out. This is the rule
    in the calculator's script for a square image, read on 5 December 2026. ``check-links`` reads
    the script again and stops if the rule has changed.
    """
    if version not in ("2.5", "2.6"):
        raise ValueError(f"This page has no rule for GPT-Image-{version}")
    if IMAGE_REQUEST.width != IMAGE_REQUEST.height:
        raise ValueError("The rule copied from OpenAI's calculator is for a square image")
    side = _OPENAI_GRID[quality]
    pixels = IMAGE_REQUEST.width * IMAGE_REQUEST.height
    # Whole-number arithmetic that rounds up, as the calculator does.
    tokens = -(-(side * side * (2_000_000 + pixels)) // 4_000_000)
    if version == "2.6":
        tokens = -(-(tokens * _OPENAI_26_TENTHS[quality]) // 10)
    return tokens


@dataclass(frozen=True)
class CountRule:
    """A count that a maker's page works out in a calculator instead of writing down.

    ``opens_on`` is what the calculator shows before anyone touches it, which is on the page itself.
    ``script`` finds the address of the calculator's script on the page. ``holds`` are the pieces of
    the rule in that script. ``check-links`` stops if any of them has gone.
    """

    opens_on: str
    script: str
    holds: tuple[str, ...]


_OPENAI_RULE = CountRule(
    opens_on=(
        r"GPT-Image-2\.6 \(Sunburst and Flare\) Quality low medium high xhigh max Width Height "
        rf"Output tokens {openai_image_tokens('2.6', 'low')} "
    ),
    script=r'component-url="(/_astro/GptImageTokenCalculator[^"]+)"',
    holds=(
        r"\{low:16,medium:24,high:48,",
        r"\{low:4\.2,medium:3\.3,high:1,",
        r'"gpt-image-2\.5":(\w+),"gpt-image-2\.6":\1\}',
        r"Math\.ceil\(\w+\*\(2e6\+\w+\*\w+\)/4e6\)",
        r"===`gpt-image-2\.6`\?Math\.ceil\(\w+\*\w+\[\w+\]\):\w+",
    ),
)


@dataclass(frozen=True)
class ImageModel:
    """An image model, and the output tokens its maker counts for the page's image."""

    model: DemoModel
    tokens: int
    # The maker's page that gives the count, or the section of it.
    source: str
    # Words on that page that the count rests on. ``check-links`` reads the page and stops if they have gone.
    says: str
    # What gives the count, in a few words: the maker's prices or its calculator.
    counted_by: str
    # The words the page links to ``source`` with.
    basis: str
    # The quality setting the count is for, where the maker has one.
    quality: str | None = None
    # The rule behind the count, where the maker's page works it out instead of writing it down.
    rule: CountRule | None = None
    # Where ``check-links`` reads those words instead, when the maker's page turns a script away.
    read_from: str | None = None


def _image(label: str, name: str, tokens: int, section: str) -> ImageModel:
    """One of Google's image models, which EcoLogits lists. Its count is in its section of Google's prices."""
    size = f"{IMAGE_REQUEST.width}x{IMAGE_REQUEST.height}px"
    return ImageModel(
        _same(label, "google", name, "Google", "known"),
        tokens,
        f"{IMAGE_PRICING}#{section}",
        rf"{size}[^.]*consume {tokens} tokens",
        counted_by="Google's prices",
        basis=f"Google's prices for {label}",
    )


_GOOGLE_MODEL_PAGES = "https://aistudio.google.com/docs/models"


def _google_image_as(label: str, code: str, tokens: int, stand_in: StandIn, assumption: str) -> ImageModel:
    """One of Google's image models that EcoLogits doesn't list, estimated as a model it does list.

    Its count is in its own section of Google's prices, like the counts of the models EcoLogits lists.
    """
    size = f"{IMAGE_REQUEST.width}x{IMAGE_REQUEST.height}px"
    return ImageModel(
        DemoModel(
            id=f"estimated/{code}",
            label=label,
            maker="Google",
            kind="estimated",
            stand_ins=(stand_in,),
            assumption=assumption,
            citations=(
                Citation(f"Google: {label}", f"{_GOOGLE_MODEL_PAGES}/{code}"),
                Citation(f"Google's prices for {label}", f"{IMAGE_PRICING}#{code}"),
            ),
        ),
        tokens,
        f"{IMAGE_PRICING}#{code}",
        rf"{size}[^.]*consume {tokens} tokens",
        counted_by="Google's prices",
        basis=f"Google's prices for {label}",
    )


_NANO_BANANA_21 = _google_image_as(
    "Nano Banana 2.1",
    "gemini-nano-banana-2.1",
    1120,
    _GEMINI_31_FLASH_IMAGE,
    "EcoLogits has no figures for Nano Banana 2.1, and Google hasn't said how big it is. Google calls it "
    "an update to Nano Banana 2, which is Gemini 3.1 Flash Image, a model EcoLogits does list. This page "
    "runs EcoLogits as if Gemini 3.1 Flash Image had written the image's tokens. That is a guess: an "
    "update can be bigger or smaller than the model before it.",
)
_NANO_BANANA_2_LITE = _google_image_as(
    "Nano Banana 2 Lite",
    "gemini-3.1-flash-lite-image",
    1120,
    _GEMINI_31_FLASH_LITE,
    "EcoLogits has no figures for Nano Banana 2 Lite, and Google hasn't said how big it is. Google's "
    "full name for it is Gemini 3.1 Flash Lite Image. This page runs EcoLogits as if Gemini 3.1 "
    "Flash-Lite, the text model of the same name, had written the image's tokens. That is a guess "
    "from the name alone: Google doesn't say what the image model is built on.",
)

_OPENAI_IMAGE_ASSUMPTION = (
    "EcoLogits has no figures for OpenAI's image models, and OpenAI hasn't said how big they are. "
    "This page runs EcoLogits as if GPT-4o had written the image's tokens. That is a guess. In March "
    "2025 OpenAI said it had built its image generator into GPT-4o. Its pages for the current image "
    "models don't say what they are built on. EcoLogits gives GPT-4o the same size as Gemini 2.5 "
    "Flash Image, one of the image models it does list. A bigger model would give higher figures and "
    "a smaller one lower. Each version comes as two models, Sunburst and Flare, and OpenAI's "
    "calculator gives one count for both."
)


def _openai_image(version: str, quality: str) -> ImageModel:
    """OpenAI's image models of one version, at one quality setting. EcoLogits doesn't list them."""
    name = f"GPT-Image-{version}"
    return ImageModel(
        DemoModel(
            id=f"estimated/gpt-image-{version}-{quality}",
            label=name,
            maker="OpenAI",
            kind="estimated",
            stand_ins=(_GPT_4O,),
            assumption=_OPENAI_IMAGE_ASSUMPTION,
            citations=(
                Citation("OpenAI: its calculator for the tokens of one image", OPENAI_IMAGE_CALCULATOR),
                Citation(
                    "OpenAI, March 2025: Introducing 4o Image Generation",
                    "https://openai.com/index/introducing-4o-image-generation/",
                ),
                Citation(f"OpenAI: {name} Sunburst", f"{_OPENAI_MODEL_PAGES}/gpt-image-{version}-sunburst"),
                Citation(f"OpenAI: {name} Flare", f"{_OPENAI_MODEL_PAGES}/gpt-image-{version}-flare"),
            ),
        ),
        openai_image_tokens(version, quality),
        OPENAI_IMAGE_CALCULATOR,
        r"Sunburst and Flare models in both GPT-Image-2\.6 and GPT-Image-2\.5, "
        r"the quality options are low ?, medium ?, high",
        counted_by="OpenAI's calculator",
        basis=(
            f"OpenAI's calculator, set to {name} (Sunburst and Flare), {quality} quality "
            f"and {IMAGE_REQUEST.width} by {IMAGE_REQUEST.height}"
        ),
        quality=quality,
        rule=_OPENAI_RULE,
    )


# Every image model whose maker publishes how many output tokens one image takes, which is the only
# count EcoLogits can be run on. First the three in EcoLogits' list, which are Google's. Then Google's two
# newer ones, which EcoLogits doesn't list. Then OpenAI's two current versions at three quality settings
# each. Each count is the maker's, for one image of 1024 by 1024 pixels; ``check-links`` reads Google's
# again from the section of its page named here, and OpenAI's rule from its calculator.
IMAGE_MODELS: tuple[ImageModel, ...] = (
    _image("Gemini 2.5 Flash Image", "gemini-2.5-flash-image", 1290, "gemini-2.5-flash-image"),
    _image("Gemini 3 Pro Image", "gemini-3-pro-image-preview", 1120, "gemini-3-pro-image"),
    _image("Gemini 3.1 Flash Image", "gemini-3.1-flash-image-preview", 1120, "gemini-3.1-flash-image"),
    _NANO_BANANA_21,
    _NANO_BANANA_2_LITE,
    *(_openai_image(version, quality) for version in ("2.6", "2.5") for quality in _OPENAI_GRID),
)


@dataclass(frozen=True)
class CheckedSource:
    """Where a figure or a statement on the page comes from.

    ``says`` holds words that page uses to give it. ``check-links`` reads the page and stops if
    they have gone. ``read_from`` is where it reads them instead, when the page that readers are
    sent to turns a script away.
    """

    label: str
    url: str
    says: tuple[str, ...]
    read_from: str | None = None


# The sources of the Real world and Comedy units. The page's script holds the sums.
COMPARISON_SOURCES: dict[str, CheckedSource] = {
    "car": CheckedSource(
        "US EPA",
        "https://www.epa.gov/greenvehicles/greenhouse-gas-emissions-typical-passenger-vehicle",
        (r"average passenger vehicle emits about 400 grams of CO ?2 per mile",),
    ),
    "brain": CheckedSource(
        "Balasubramanian, PNAS, 2021",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8364152/",
        # The paper writes "about" as the tilde operator, U+223C.
        (r"energy budget of \u223c ?20 W",),
        read_from="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8364152/fullTextXML",
    ),
    "cow": CheckedSource(
        "UC Davis",
        "https://www.ucdavis.edu/food/news/making-cattle-more-sustainable",
        (r"a single cow will belch about 220 pounds of methane",),
    ),
    "cow_other_end": CheckedSource(
        "Dressler et al., 2024",
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC10872685/",
        # Tags are read as spaces, so the 4 of the paper's CH4 stands apart.
        (r"Only 1% to 3% of the total CH ?4 produced is released by flatus",),
        read_from="https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10872685/fullTextXML",
    ),
    # The IPCC corrected its table of warming potentials on 7 October 2025. The corrected table is
    # only in its file of errata, a PDF, so readers are sent to the page that offers the file.
    "cow_warming": CheckedSource(
        "IPCC, 2025",
        "https://www.ipcc.ch/report/ar6/wg1/about/errata/",
        (
            r"Following a calculation error, Table.7\.15 should read as below",
            # The row for methane that doesn't come from fossil fuels: its lifetime, its radiative
            # efficiency, its warming over 20 years, then over 100 years. The file runs cells together.
            r"CH4-non fossil ?11\.8 ± 1\.8 ?5\.5 ± 1\.1 \xd710.4 ?74\.7 ± 24\.3 ?25\.3 ± 10\.4",
        ),
        read_from="https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Errata.pdf",
    ),
    "dog": CheckedSource(
        "American Kennel Club",
        "https://www.akc.org/expert-advice/health/puppy-drinking-enough-water/",
        (r"adult dogs need about one ounce of water per pound of body weight per day",),
    ),
    "retriever": CheckedSource(
        "American Kennel Club breed page",
        "https://www.akc.org/dog-breeds/golden-retriever/",
        (r"Weight: 65-75 pounds \(male\), 55-65 pounds \(female\)",),
    ),
}

# What the page states as fact beyond its figures, about images, video and hidden thinking: each
# statement with the page it rests on. The page links to these by name, as ``{{LINK:claim_<name>}}``.
CLAIM_SOURCES: dict[str, CheckedSource] = {
    "video_study": CheckedSource(
        "Jegham et al., 2026: the study behind EcoLogits' method for video",
        "https://arxiv.org/abs/2607.04553",
        (r"energy cost of generating a single 8-second 720p video",),
        read_from="https://arxiv.org/html/2607.04553",
    ),
    "gemini_thinking": CheckedSource(
        "Google: thinking in its Gemini models",
        "https://aistudio.google.com/docs/thinking",
        (r"Gemini models engage in dynamic thinking by default",),
    ),
    "nano_banana_2_lite_speed": CheckedSource(
        "Google: how fast Nano Banana 2 Lite answers",
        f"{_GOOGLE_MODEL_PAGES}/gemini-3.1-flash-lite-image",
        (r"Sub-2 second end-to-end latency",),
    ),
    "ecologits_upcoming": CheckedSource(
        "EcoLogits: its methods, and the ones still to come",
        docs_url("methodology/"),
        (r"Upcoming methodologies.{0,80}Embeddings Image Generation Multi-Modal",),
    ),
    "ecologits_multimodal": CheckedSource(
        "EcoLogits: its warning on models that make more than text",
        docs_url("tutorial/warnings_and_errors/", "model-arch-multimodal"),
        (
            r"EcoLogits uses energy benchmarking data from open source LLMs that can only generate text",
            r"other modalities such as image, audio or video are currently not fully supported",
        ),
    ),
    "anthropic_no_images": CheckedSource(
        "Anthropic: Can Claude generate or edit images?",
        "https://platform.claude.com/docs/en/build-with-claude/vision",
        (
            r"Claude is an image understanding model only",
            r"it cannot generate, produce, edit, manipulate, or create images",
        ),
    ),
    "openai_image_tool": CheckedSource(
        "OpenAI: its guide to making images",
        OPENAI_IMAGE_GUIDE,
        (r"select a supported mainline model at the top level and specify .{0,80} in the image generation",),
    ),
    "openai_image_2_retired": CheckedSource(
        "OpenAI: models it is retiring",
        "https://developers.openai.com/api/docs/deprecations",
        (r"gpt-image-2 , gpt-image-2-2026-04-21 Deprecated gpt-image-2\.6-sunburst or gpt-image-2\.6-flare",),
    ),
    "nano_banana_21": CheckedSource(
        "Google: Nano Banana 2.1",
        f"{_GOOGLE_MODEL_PAGES}/gemini-nano-banana-2.1",
        (r"An update to Nano Banana 2 \(\W*Gemini 3\.1 Flash Image",),
    ),
    "nano_banana_2_lite": CheckedSource(
        "Google: Nano Banana 2 Lite",
        f"{_GOOGLE_MODEL_PAGES}/gemini-3.1-flash-lite-image",
        (r"Gemini 3\.1 Flash Lite image \W*Nano Banana 2 Lite",),
    ),
    # Image models sold by the image, with no count of tokens, so EcoLogits can't be run on them.
    "flux_prices": CheckedSource(
        "Black Forest Labs: prices of the FLUX models",
        "https://docs.bfl.ml/quick_start/pricing",
        (r"Pay per image",),
    ),
    "imagen_shut_down": CheckedSource(
        "Google: Imagen is shut down",
        "https://aistudio.google.com/docs/imagen",
        (r"Imagen models are shut down\. Use Nano Banana for image generation",),
    ),
    "nova_canvas_prices": CheckedSource(
        "Amazon: prices of Nova Canvas",
        "https://aws.amazon.com/nova/pricing/",
        (r"Price per image generated for Premium quality Amazon Nova Canvas",),
    ),
    "titan_prices": CheckedSource(
        "Amazon: prices of Titan Image Generator",
        "https://aws.amazon.com/bedrock/pricing/",
        (r"Price per image generated for Premium quality Amazon Titan Image Generator",),
    ),
    "qwen_image_prices": CheckedSource(
        "Alibaba Cloud: prices of Qwen-Image",
        "https://www.alibabacloud.com/help/en/model-studio/model-pricing",
        (r"qwen-image-3\.0 International 1k \$[\d.]+/image",),
    ),
    "stability_prices": CheckedSource(
        "Stability AI: prices of Stable Image",
        "https://platform.stability.ai/pricing",
        (r"Credit pricing for Stability AI API services, including Stable Image",),
    ),
}


@dataclass(frozen=True)
class UnestimatedImage:
    """An image model EcoLogits can't be run on: its maker gives no count of output tokens for an image."""

    label: str
    maker: str
    # How its maker prices it, to finish "<maker> prices it ...".
    priced: str
    # The maker's page of prices, with the words on it that name the model and how it is priced.
    source: CheckedSource


def _unestimated(label: str, maker: str, priced: str, claim: str, *says: str) -> UnestimatedImage:
    """An image model with no token count. ``claim`` names its maker's page of prices in CLAIM_SOURCES."""
    page = CLAIM_SOURCES[claim]
    source = CheckedSource(f"{maker}: prices of {label}", page.url, says, page.read_from)
    return UnestimatedImage(label, maker, priced, source)


def _stable(label: str) -> UnestimatedImage:
    """One of Stability AI's image models, which its page of prices lists in the table under Generate."""
    listed = rf"Generate Service Description Price \(credits\) (?:(?!Upscale Service).)*{re.escape(label)} "
    return _unestimated(label, "Stability AI", "in credits, not tokens", "stability_prices", listed)


_BY_IMAGE = "by the image"
_BY_RESOLUTION = "by the image, at a price set by its resolution"
_BY_MEGAPIXEL = "by the megapixel"
_FLUX_2 = r"FLUX\.2 uses megapixel-based pricing"
_BFL = "Black Forest Labs"

# Image models that are on sale today but can't be given a bar: the maker sets a price for the image and
# publishes no count of output tokens, which is the only thing EcoLogits can be run on. The page lists
# them under the image table. ``check-links`` reads each maker's prices again. The list holds the makers
# whose pages a script can read, so it is not every image model there is.
UNESTIMATED_IMAGES: tuple[UnestimatedImage, ...] = (
    _unestimated(
        "Qwen-Image 3.0 Pro",
        "Alibaba",
        _BY_IMAGE,
        "qwen_image_prices",
        r"qwen-image-3\.0-pro International 1k \$[\d.]+/image",
    ),
    _unestimated(
        "Qwen-Image 3.0",
        "Alibaba",
        _BY_IMAGE,
        "qwen_image_prices",
        r"qwen-image-3\.0 International 1k \$[\d.]+/image",
    ),
    _unestimated(
        "Nova Canvas",
        "Amazon",
        _BY_IMAGE,
        "nova_canvas_prices",
        r"Price per image generated for Premium quality Amazon Nova Canvas",
    ),
    _unestimated(
        "Titan Image Generator v2",
        "Amazon",
        _BY_IMAGE,
        "titan_prices",
        r"Amazon Titan Image Generator v2",
        r"billed based on the total number of output images generated",
    ),
    _unestimated(
        "FLUX 3 Image",
        _BFL,
        _BY_RESOLUTION,
        "flux_prices",
        r"FLUX 3 Image is priced per image by resolution",
    ),
    _unestimated(
        "FLUX 3 Image Klein",
        _BFL,
        _BY_RESOLUTION,
        "flux_prices",
        r"FLUX 3 Image Klein is priced per image by output resolution",
    ),
    _unestimated("FLUX.2 [max]", _BFL, _BY_MEGAPIXEL, "flux_prices", _FLUX_2, r"FLUX\.2 \[max\] from"),
    _unestimated("FLUX.2 [pro]", _BFL, _BY_MEGAPIXEL, "flux_prices", _FLUX_2, r"FLUX\.2 \[pro\] from"),
    _unestimated("FLUX.2 [flex]", _BFL, _BY_MEGAPIXEL, "flux_prices", _FLUX_2, r"FLUX\.2 \[flex\] from"),
    _unestimated(
        "FLUX.2 [klein]",
        _BFL,
        _BY_MEGAPIXEL,
        "flux_prices",
        _FLUX_2,
        r"FLUX\.2 \[klein\] 4B from",
        r"FLUX\.2 \[klein\] 9B from",
    ),
    _stable("Stable Image Ultra"),
    _stable("Stable Image Core"),
    _stable("Stable Diffusion 3.5 Large"),
    _stable("Stable Diffusion 3.5 Large Turbo"),
    _stable("Stable Diffusion 3.5 Medium"),
    _stable("Stable Diffusion 3.5 Flash"),
)
