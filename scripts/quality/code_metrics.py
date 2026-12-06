"""Complexity gate for the Python and JavaScript in this repository.

Adapted from dividor/tiered-taxonomy-tagging (MIT), with the same limits: a function's cyclomatic and
cognitive complexity must be 20 or less, and a Python file's maintainability index 10 or more.

Cyclomatic complexity is measured for Python and JavaScript, by lizard. Cognitive complexity and the
maintainability index are measured for Python only.

    uv run python scripts/quality/code_metrics.py --fail-on-bad --paths src tests scripts web
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any

import lizard
from cognitive_complexity.api import get_cognitive_complexity
from radon.metrics import mi_visit

MAX_CYCLOMATIC = 20
MAX_COGNITIVE = 20
MIN_MAINTAINABILITY = 10.0
SUFFIXES = (".py", ".js", ".cjs")


def _cyclomatic(path: Path, source: str) -> int:
    """The highest cyclomatic complexity of any function in the file."""
    analysis = lizard.analyze_file.analyze_source_code(str(path), source)
    return max((function.cyclomatic_complexity for function in analysis.function_list), default=0)


def _cognitive(source: str) -> int:
    """The highest cognitive complexity of any function in a Python file."""
    functions = [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return max((get_cognitive_complexity(function) for function in functions), default=0)


def measure(path: Path) -> dict[str, Any]:
    """One file's figures, and whether any of them is over its limit."""
    source = path.read_text(encoding="utf-8")
    cyclomatic = _cyclomatic(path, source)
    row: dict[str, Any] = {
        "path": str(path),
        "cyclomatic_max": cyclomatic,
        "bad": cyclomatic > MAX_CYCLOMATIC,
    }
    if path.suffix == ".py":
        cognitive = _cognitive(source)
        maintainability = mi_visit(source, multi=True)
        row.update(cognitive_max=cognitive, mi=maintainability)
        row["bad"] = row["bad"] or cognitive > MAX_COGNITIVE or maintainability < MIN_MAINTAINABILITY
    return row


def find_files(roots: list[str]) -> list[Path]:
    """Every Python and JavaScript file under the given folders."""
    missing = [root for root in roots if not Path(root).is_dir()]
    if missing:
        raise SystemExit(f"No such folder: {', '.join(missing)}")
    return sorted({path for root in roots for suffix in SUFFIXES for path in Path(root).rglob(f"*{suffix}")})


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="+", default=["src", "tests", "scripts", "web"])
    parser.add_argument("--fail-on-bad", action="store_true", help="Exit with 1 when a file is over a limit")
    parser.add_argument("--output", type=Path, help="Write every file's figures here as JSON")
    args = parser.parse_args(arguments)
    rows = [measure(path) for path in find_files(args.paths)]
    bad = [row for row in rows if row["bad"]]
    if args.output:
        args.output.write_text(
            json.dumps({"files": rows, "bad_files": bad}, indent=2) + "\n", encoding="utf-8"
        )
    for row in bad:
        print(row)
    print(f"Checked {len(rows)} files; {len(bad)} are over a limit.")
    return int(bool(bad) and args.fail_on_bad)


if __name__ == "__main__":
    raise SystemExit(main())
