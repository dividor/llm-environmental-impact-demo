"""A figure as a range: EcoLogits gives some figures as one number and others as a low and a high."""

from __future__ import annotations

from typing import Any

Range = tuple[float, float]


def as_range(value: Any) -> Range:
    """EcoLogits gives a float, or a range with ``min`` and ``max``."""
    if hasattr(value, "min") and hasattr(value, "max"):
        return (float(value.min), float(value.max))
    return (float(value), float(value))
