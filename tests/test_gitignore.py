"""Secrets, article drafts and build leftovers stay out of Git."""

from __future__ import annotations

import subprocess

from llm_impact_demo.build import ROOT


def _ignored(paths: list[str]) -> list[str]:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin"],
        cwd=ROOT,
        input="\n".join(paths) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    return result.stdout.splitlines()


def test_secrets_drafts_and_leftovers_are_ignored():
    ignored = [
        ".env",
        ".env.local",
        "blog/article-draft.md",
        ".venv/bin/python",
        "src/llm_impact_demo/__pycache__/build.cpython-312.pyc",
        "outputs/demo/._index.html",
        ".DS_Store",
        "outputs/update-report.md",
    ]
    assert _ignored(ignored) == ignored


def test_the_page_its_sources_and_the_example_settings_are_kept():
    kept = [".env.example", "outputs/demo/index.html", "web/demo.js", "data/sample_requests.toml", "uv.lock"]
    assert _ignored(kept) == []
