"""The places whose electricity the page offers for where a model runs.

EcoLogits has electricity figures for more than 200 countries and territories,
and for the world as a whole. A model can only run where there is a data
center to run it, so the page offers the world average and the countries
where Amazon Web Services, Microsoft Azure or Google Cloud lists a region
that is open today. It names them as the Unicode CLDR does in English (read
through Babel). The page starts on the world average, because it doesn't know
which data center answers a request.
"""

from __future__ import annotations

import json
import unicodedata

from babel import Locale
from babel.core import get_global

from llm_impact_demo.sources import ELECTRICITY, PACKAGE

WORLD = "WOR"
WORLD_LABEL = "World average"

# The clouds' own lists of their regions, as (who keeps the list, its address).
CLOUD_LISTS: dict[str, tuple[str, str]] = {
    "aws": (
        "Amazon Web Services",
        "https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions.html",
    ),
    # Amazon's two regions in China are run by local companies and listed apart.
    "aws_china": (
        "Amazon Web Services in China",
        "https://docs.amazonaws.cn/en_us/aws/latest/userguide/endpoints-arns.html",
    ),
    "azure": ("Microsoft Azure", "https://learn.microsoft.com/en-us/azure/reliability/regions-list"),
    "google": ("Google Cloud", "https://cloud.google.com/compute/docs/regions-zones"),
}

# Every country with a cloud region that was open on 5 December 2026, by EcoLogits' code, with one
# region there: (the list it is on, the region as that list names it). Regions a list marks as
# announced or coming soon don't count. ``check-links`` reads the lists again and stops if a region
# has gone from its list. It can't tell when a list gains a country, so that needs a fresh look.
DATA_CENTERS: dict[str, tuple[str, str]] = {
    "ARE": ("aws", "Middle East (UAE)"),
    "AUS": ("aws", "Asia Pacific (Sydney)"),
    "AUT": ("azure", "Austria East"),
    "BEL": ("azure", "Belgium Central"),
    "BHR": ("aws", "Middle East (Bahrain)"),
    "BRA": ("aws", "South America (São Paulo)"),
    "CAN": ("aws", "Canada (Central)"),
    "CHE": ("aws", "Europe (Zurich)"),
    "CHL": ("azure", "Chile Central"),
    "CHN": ("aws_china", "China (Beijing)"),
    "DEU": ("aws", "Europe (Frankfurt)"),
    "DNK": ("azure", "Denmark East"),
    "ESP": ("aws", "Europe (Spain)"),
    "FIN": ("google", "Hamina, Finland"),
    "FRA": ("aws", "Europe (Paris)"),
    "GBR": ("aws", "Europe (London)"),
    "HKG": ("aws", "Asia Pacific (Hong Kong)"),
    "IDN": ("aws", "Asia Pacific (Jakarta)"),
    "IND": ("aws", "Asia Pacific (Mumbai)"),
    "IRL": ("aws", "Europe (Ireland)"),
    "ISR": ("aws", "Israel (Tel Aviv)"),
    "ITA": ("aws", "Europe (Milan)"),
    "JPN": ("aws", "Asia Pacific (Tokyo)"),
    "KOR": ("aws", "Asia Pacific (Seoul)"),
    "MEX": ("aws", "Mexico (Central)"),
    "MYS": ("aws", "Asia Pacific (Malaysia)"),
    "NLD": ("google", "Eemshaven, Netherlands"),
    "NOR": ("azure", "Norway East"),
    "NZL": ("aws", "Asia Pacific (New Zealand)"),
    "POL": ("azure", "Poland Central"),
    "QAT": ("azure", "Qatar Central"),
    # Google's region in Dammam is open, but only to customers Google has approved.
    "SAU": ("google", "Dammam, Saudi Arabia"),
    "SGP": ("aws", "Asia Pacific (Singapore)"),
    "SWE": ("aws", "Europe (Stockholm)"),
    "THA": ("aws", "Asia Pacific (Thailand)"),
    "TWN": ("aws", "Asia Pacific (Taipei)"),
    "USA": ("aws", "US East (N. Virginia)"),
    "ZAF": ("aws", "Africa (Cape Town)"),
}
# EcoLogits' data has one entry that is neither a country nor the world. The page leaves it out.
_NOT_A_COUNTRY = frozenset({"EEE"})


def _zone_codes() -> list[str]:
    data = json.loads((PACKAGE / ELECTRICITY).read_text(encoding="utf-8"))
    return [entry["name"] for entry in data["electricity_mixes"]]


def _two_letter_codes() -> dict[str, str]:
    """Each country the page offers (a three-letter code) with the two-letter code CLDR names it by."""
    aliases = get_global("territory_aliases")
    known = set(_zone_codes()) - {WORLD} - _NOT_A_COUNTRY
    missing = sorted(set(DATA_CENTERS) - known)
    if missing:
        raise ValueError(f"EcoLogits has no electricity figures for {missing}, which have a cloud region")
    found = {}
    for code in DATA_CENTERS:
        short = aliases.get(code)
        if not short or len(short) != 1:
            raise ValueError(f"CLDR has no single country for EcoLogits' zone {code!r}")
        found[code] = short[0]
    return found


def _sort_key(label: str) -> str:
    """Names in A to Z order whatever their accents, so Réunion sorts with R."""
    return unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii").casefold()


def places() -> list[tuple[str, str]]:
    """Every place the page offers, as (EcoLogits' code, name): the world first, then countries A to Z."""
    names = Locale("en").territories
    countries = [(code, names[short]) for code, short in _two_letter_codes().items()]
    return [(WORLD, WORLD_LABEL), *sorted(countries, key=lambda place: _sort_key(place[1]))]
