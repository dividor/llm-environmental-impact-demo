"""What the tests share: the page's data, built once, and the quality script's folder."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from llm_impact_demo.build import build_data

# The quality gate is a script, not part of the package, so its folder is put on the path for its test.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "quality"))


@pytest.fixture(scope="session")
def page_data() -> dict[str, Any]:
    """Everything the page is built from. Building it also runs the build's own checks against EcoLogits."""
    return build_data()
