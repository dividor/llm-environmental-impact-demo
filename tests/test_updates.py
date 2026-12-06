"""The update report: the snapshot it compares with, what it finds, and how it says it."""

from __future__ import annotations

import copy
import json
import re
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pytest
from ecologits.electricity_mix_repository import electricity_mixes
from ecologits.estimations import text_impacts
from ecologits.model_repository import models
from ecologits.tracers.utils import PROVIDER_CONFIG_MAP

from llm_impact_demo import check_links, updates
from llm_impact_demo.catalog import IMAGE_MODELS, MODELS
from llm_impact_demo.estimates import estimate
from llm_impact_demo.ranges import as_range
from llm_impact_demo.updates import (
    BASELINE,
    CHANGES_FOUND,
    SECTIONS,
    Difference,
    build_report,
    difference,
    is_newer,
    main,
    newest_release,
    now_listed,
    page_figures,
    read_snapshot,
    render,
    snapshot_text,
    source_problems,
    take_snapshot,
)
from llm_impact_demo.video import video_names

HAIKU = "anthropic/claude-haiku-4-5"
# The model that EcoLogits files Claude Haiku 4.5 under. The page uses its shorter name.
HAIKU_DATED = "anthropic: claude-haiku-4-5-20251001"
INSTALLED = version("ecologits")


@pytest.fixture(scope="module")
def snapshot() -> dict[str, Any]:
    """What the installed EcoLogits holds and what the page shows, taken once."""
    return take_snapshot()


@pytest.fixture
def changed(snapshot) -> dict[str, Any]:
    """An earlier snapshot, made by changing the present one in every way the report tells apart."""
    old = copy.deepcopy(snapshot)
    old["ecologits_version"] = "0.11.9"
    # A model the page uses through another of its names was slower.
    old["models"][HAIKU_DATED]["tokens_per_second"] = 60
    # A model the page does not use was a different size, and another has since been added.
    old["models"]["cohere: c4ai-aya-expanse-32b"]["parameters_billions"] = [30.0, 34.0]
    del old["models"]["openai: gpt-6.1-terra"]
    # A model EcoLogits has dropped since, and a name it no longer answers to.
    old["models"]["openai: gpt-3.5-turbo"] = old["models"]["openai: gpt-4o"]
    old["other_names"]["openai: gpt-3.5"] = {"is_another_name_for": "gpt-3.5-turbo"}
    old["providers"]["anthropic"]["energy_overhead_pue"] = [1.2, 1.3]
    old["countries"]["FRA"]["greenhouse_gas_kg_per_kwh"] = 0.09
    old["countries"]["FRA"]["notes"] = ["electricity-mix-wue-world", "electricity-mix-pe-world"]
    old["countries"]["ABW"]["notes"] = []
    old["video_models"]["klingai/kling-v2.6"]["makes_sound"] = False
    old["video_models"]["klingai/kling-v2.6"]["time_formula"] = {"m": 1}
    old["video_hardware"]["dgx_h800"]["chips"] = 4
    old["page"][f"text/{HAIKU}"]["energy_wh"] = [0.01, 0.02]
    del old["page"]["video/runway/gen-4.5"]
    old["page"]["text/openai/gpt-3.5-turbo"] = {
        **old["page"]["text/openai/gpt-5.5"],
        "label": "GPT-3.5 Turbo",
    }
    return old


def _report(old, new, newest=INSTALLED, problems=None):
    return render(build_report(old, new, newest, problems), old, new)


# ---- The snapshot


def test_the_committed_snapshot_is_the_one_this_code_takes(snapshot):
    assert BASELINE.read_text(encoding="utf-8") == snapshot_text(snapshot)


def test_the_snapshot_reads_back_as_it_was_written_with_one_entry_to_a_line(snapshot):
    text = snapshot_text(snapshot)
    assert json.loads(text) == snapshot
    entries = sum(len(snapshot[name]) for name in SECTIONS)
    # The two braces, the version, and each part's opening and closing lines.
    assert len(text.splitlines()) == entries + 2 * len(SECTIONS) + 3


def test_the_snapshot_holds_every_model_and_every_other_name_ecologits_answers_to(snapshot):
    assert snapshot["ecologits_version"] == INSTALLED
    assert len(snapshot["models"]) + len(snapshot["other_names"]) == len(models.list_models())
    found = models.find_model(provider="anthropic", model_name="claude-haiku-4-5")
    stands_for = snapshot["other_names"]["anthropic: claude-haiku-4-5"]["is_another_name_for"]
    fields = snapshot["models"][f"anthropic: {stands_for}"]
    assert fields["tokens_per_second"] == found.deployment.tps
    assert fields["seconds_to_first_token"] == found.deployment.ttft
    assert fields["parameters_billions"] == list(as_range(found.architecture.parameters))
    assert fields["notes"] == sorted(warning.code for warning in found.warnings)


def test_a_model_that_uses_part_of_itself_has_both_its_sizes(snapshot):
    found = models.find_model(provider="huggingface_hub", model_name="openai/gpt-oss-120b")
    fields = snapshot["models"]["huggingface_hub: openai/gpt-oss-120b"]
    assert fields["design"] == "moe"
    assert fields["parameters_billions"] == list(as_range(found.architecture.parameters.total))
    assert fields["parameters_in_use_billions"] == list(as_range(found.architecture.parameters.active))


def test_the_snapshot_holds_every_country_and_provider(snapshot):
    assert len(snapshot["countries"]) == len(electricity_mixes.list_electricity_mixes())
    france = electricity_mixes.find_electricity_mix(zone="FRA")
    assert snapshot["countries"]["FRA"]["greenhouse_gas_kg_per_kwh"] == france.gwp
    assert snapshot["countries"]["FRA"]["water_l_per_kwh"] == france.wue
    assert set(snapshot["providers"]) == set(PROVIDER_CONFIG_MAP)
    anthropic = PROVIDER_CONFIG_MAP["anthropic"]
    assert snapshot["providers"]["anthropic"] == {
        "location": anthropic.datacenter_location,
        "energy_overhead_pue": list(as_range(anthropic.datacenter_pue)),
        "cooling_water_l_per_kwh": list(as_range(anthropic.datacenter_wue)),
    }


def test_the_snapshot_holds_every_video_model_with_its_provider_and_server(snapshot):
    assert set(snapshot["video_models"]) == set(video_names())
    for fields in snapshot["video_models"].values():
        assert fields["provider"] in snapshot["video_providers"]
        assert fields["hardware"] in snapshot["video_hardware"]


def test_a_row_of_the_page_holds_ecologits_figures_for_one_answer(snapshot, page_data):
    tokens = page_data["requests"][0]["output_tokens"]
    impacts = text_impacts("anthropic/claude-haiku-4-5", input_tokens=0, output_tokens=tokens)
    row = snapshot["page"][f"text/{HAIKU}"]
    assert row["label"] == "Claude Haiku 4.5"
    assert row["request"] == f"Average answer ({tokens} tokens)"
    for name, figure in (
        ("energy_wh", impacts.energy),
        ("greenhouse_gas_g", impacts.gwp),
        ("water_ml", impacts.wcf),
    ):
        low, high = as_range(figure.value)
        assert row[name] == pytest.approx([low * 1000, high * 1000], rel=1e-5)


def test_a_row_estimated_as_several_models_spans_them_all(snapshot, page_data):
    tokens = page_data["requests"][0]["output_tokens"]
    nova = next(model for model in MODELS if model.id == "estimated/nova-2-lite")
    found = [estimate(stand_in, tokens, None).energy_kwh for stand_in in nova.stand_ins]
    lowest = min(low for low, _ in found) * 1000
    highest = max(high for _, high in found) * 1000
    assert snapshot["page"]["text/estimated/nova-2-lite"]["energy_wh"] == pytest.approx(
        [lowest, highest], rel=1e-5
    )


def test_the_page_has_a_row_for_every_text_image_and_video_model(snapshot, page_data):
    assert len(snapshot["page"]) == len(MODELS) + len(IMAGE_MODELS) + len(page_data["video_models"])
    image = snapshot["page"]["image/estimated/gpt-image-2.6-low"]
    assert image["label"] == "GPT-Image-2.6 (low quality)"
    assert image["request"] == "One image (824 tokens)"
    assert snapshot["page"]["video/klingai/kling-v3"]["request"] == "8-second video"
    # At 8 seconds the page has no row for a model EcoLogits lists at 5 and 10 seconds only.
    assert "video/klingai/kling-v2.6" not in snapshot["page"]


def test_two_rows_of_the_page_with_the_same_id_stop_the_snapshot(monkeypatch):
    monkeypatch.setattr(updates, "MODELS", (*MODELS, MODELS[0]))
    with pytest.raises(ValueError, match="Two rows of the page have the same id"):
        page_figures()


def test_a_snapshot_says_why_the_page_cannot_be_built(monkeypatch):
    def gone() -> dict[str, Any]:
        raise ValueError("EcoLogits has no model 'claude-haiku-4-5' for 'anthropic'")

    monkeypatch.setattr(updates, "page_figures", gone)
    found = take_snapshot()
    assert "page" not in found
    assert found["page_error"] == "ValueError: EcoLogits has no model 'claude-haiku-4-5' for 'anthropic'"
    assert len(found["models"]) > 300


# ---- Comparing


def test_a_difference_lists_what_is_new_what_has_gone_and_what_changed():
    old = {"kept": {"size": 1, "speed": 2}, "dropped": {"size": 3}, "same": {"size": 4}}
    new = {"kept": {"size": 1, "speed": 5, "notes": ["x"]}, "added": {"size": 6}, "same": {"size": 4}}
    found = difference(old, new)
    assert found.added == ["added"]
    assert found.removed == ["dropped"]
    assert found.changed == {"kept": [("notes", None, ["x"]), ("speed", 2, 5)]}
    assert found
    assert not difference(old, old)
    assert not Difference()


def test_a_snapshot_compared_with_itself_needs_nothing(snapshot):
    report = build_report(snapshot, snapshot, INSTALLED, [])
    assert not report.needs_attention
    assert not report.newer_release
    text = render(report, snapshot, snapshot)
    assert f"The page is built with EcoLogits {INSTALLED}. No newer release is out." in text
    assert "Every source of the page passed its check." in text
    assert "Nothing changed, so there is nothing to do." in text
    assert "## What to do" not in text
    assert text.endswith("to do.\n")


def test_a_new_model_with_the_name_of_an_estimated_row_is_pointed_out():
    added = [
        "amazon: nova-pro-v1",
        "huggingface_hub: meta-llama/Llama-3.3-70B-Instruct",
        "openai: gpt-image-2.6",
    ]
    assert now_listed(added) == [
        ("Amazon Nova Pro", "amazon: nova-pro-v1"),
        ("GPT-Image-2.6", "openai: gpt-image-2.6"),
        ("Llama 3.3 70B Instruct", "huggingface_hub: meta-llama/Llama-3.3-70B-Instruct"),
    ]
    assert now_listed(["openai: gpt-7", "anthropic: claude-haiku-4-5"]) == []


@pytest.mark.parametrize(
    ("release", "than", "newer"),
    [
        ("0.12.10", "0.12.9", True),
        ("0.13", "0.12.5", True),
        ("0.12.0", "0.12.0", False),
        ("0.11.3", "0.12.0", False),
    ],
)
def test_releases_are_compared_number_by_number(release, than, newer):
    assert is_newer(release, than) is newer


def test_a_release_that_is_not_a_number_is_refused():
    with pytest.raises(ValueError, match="not a release number"):
        is_newer("0.13.0rc1", "0.12.0")


def test_the_newest_release_is_read_from_pypi(monkeypatch):
    asked = []

    def pypi(url: str) -> bytes:
        asked.append(url)
        return b'{"info": {"version": "0.13.1"}}'

    monkeypatch.setattr(updates, "fetch", pypi)
    assert newest_release() == "0.13.1"
    assert asked == ["https://pypi.org/pypi/ecologits/json"]


@pytest.mark.parametrize("given", ['"0.13.0rc1"', "13", "null"])
def test_a_newest_release_that_is_not_a_release_number_is_refused(monkeypatch, given):
    monkeypatch.setattr(updates, "fetch", lambda url: f'{{"info": {{"version": {given}}}}}'.encode())
    with pytest.raises(ValueError, match="not a release number"):
        newest_release()


def test_the_sources_that_fail_come_from_the_link_check(monkeypatch):
    failed = [("https://example.com/prices", "the page no longer says: 1290 tokens")]
    monkeypatch.setattr(check_links, "find_problems", lambda: (failed, ["Checked 1 link"]))
    assert source_problems() == failed


# ---- The report in words


def test_the_report_names_what_the_page_uses_and_counts_the_rest(snapshot, changed):
    text = _report(changed, snapshot, problems=[])
    assert (
        f"EcoLogits {INSTALLED} is installed. The page was last built with 0.11.9. No newer release" in text
    )
    assert "- EcoLogits' models: 1 new, 1 gone, 2 changed. The page uses 1 of them." in text
    # The page calls this model by another of its names, and the change is still marked as the page's.
    assert (
        f"- `{HAIKU_DATED}` (**on the page**: Amazon Nova 2 Lite, Claude Haiku 4.5): "
        "tokens per second was 60, now 90." in text
    )
    assert "- `openai: gpt-6.1-terra`\n" in text
    assert "The page does not use the other one. The diff of `data/ecologits_snapshot.json` shows it." in text
    assert (
        "**Gone (1)**\n\nThe page does not use it. The diff of `data/ecologits_snapshot.json` shows it."
        in text
    )
    assert "c4ai-aya-expanse" not in text


def test_the_report_puts_each_kind_of_value_into_words(snapshot, changed):
    text = _report(changed, snapshot, problems=[])
    assert "- `anthropic` (**on the page**: " in text
    assert "energy overhead pue was 1.2 to 1.3, now 1.09 to 1.14." in text
    assert "- `FRA` (**on the page**: France): greenhouse gas kg per kwh was 0.09, now " in text
    assert "; notes was electricity-mix-wue-world, electricity-mix-pe-world, now nothing." in text
    assert "## Electricity by country\n\n**Changed (2)**" in text
    assert "ABW" not in text
    assert "makes sound was no, now yes" in text
    assert 'time formula was {"m": 1}, now {' in text
    assert "- `dgx_h800`: chips was 4, now 8." in text


def test_the_report_shows_the_figures_that_moved_as_before_and_now(snapshot, changed):
    text = _report(changed, snapshot, problems=[])
    row = snapshot["page"][f"text/{HAIKU}"]
    low, high = (f"{end:.4g}" for end in row["energy_wh"])
    assert "- Rows of the page: 1 new, 1 gone, 1 changed." in text
    assert f"| Claude Haiku 4.5 | {row['request']} | 0.01 to 0.02 → **{low} to {high}** | " in text
    assert "**New rows (1)**\n\n- Runway Gen-4.5\n" in text
    assert "**Rows that have gone (1)**\n\n- GPT-3.5 Turbo\n" in text
    assert "## What to do\n\n1. Read the changes above." in text
    assert "`uv run update-report --write-snapshot`" in text


def test_the_report_points_out_a_model_ecologits_may_now_list_itself(snapshot):
    new = copy.deepcopy(snapshot)
    new["models"]["amazon: nova-pro-v1"] = new["models"]["openai: gpt-4o"]
    text = _report(snapshot, new, problems=[])
    assert "## Models EcoLogits may now list itself" in text
    assert "- Amazon Nova Pro: EcoLogits now lists `amazon: nova-pro-v1`." in text
    assert "1. Look at the models EcoLogits may now list itself." in text


def test_the_report_says_when_a_newer_ecologits_is_out(snapshot):
    report = build_report(snapshot, snapshot, "99.0.0", [])
    assert report.newer_release
    assert report.needs_attention
    text = render(report, snapshot, snapshot)
    assert f"The page is built with EcoLogits {INSTALLED}. **EcoLogits 99.0.0 is out.**" in text
    assert '1. Install the new release and run this report again: `uv add "ecologits==99.0.0"`' in text
    assert "Nothing changed" not in text


def test_the_report_says_why_the_page_cannot_be_built_and_compares_no_rows(snapshot):
    new = {key: value for key, value in snapshot.items() if key != "page"}
    new["page_error"] = "ValueError: EcoLogits has no model 'gpt-5.5' for 'openai'"
    report = build_report(snapshot, new, None, None)
    assert report.needs_attention
    assert not report.differences["page"]
    text = render(report, snapshot, new)
    assert "- **The page cannot be built with this EcoLogits.**" in text
    assert (
        "## Why the page cannot be built\n\n`ValueError: EcoLogits has no model 'gpt-5.5' for 'openai'`"
        in text
    )
    assert "- The page's sources were not checked, because the page cannot be built." in text
    assert "## Figures on the page" not in text
    assert "1. Make the page build again." in text
    assert "newer release" not in text


def test_the_report_lists_the_sources_that_failed(snapshot):
    failed = [("https://example.com/prices", "the page no longer says: 1290 tokens")]
    report = build_report(snapshot, snapshot, None, failed)
    assert report.needs_attention
    text = render(report, snapshot, snapshot)
    assert "- **1 source of the page failed the check.**" in text
    assert (
        "## Sources that failed the check\n\n- https://example.com/prices: the page no longer says: 1290"
        in text
    )
    assert "1. Open each source that failed" in text


def test_the_report_says_when_the_source_check_was_skipped(snapshot):
    text = _report(snapshot, snapshot, newest=None, problems=None)
    assert "- The page's sources were not checked, because the check was skipped." in text
    assert f"- The page is built with EcoLogits {INSTALLED}.\n" in text


# ---- The command


def test_the_command_finds_nothing_to_do_on_the_committed_state(capsys):
    assert main(["--skip-release-check", "--skip-source-check"]) == 0
    assert "Nothing changed, so there is nothing to do." in capsys.readouterr().out


def test_the_command_writes_the_report_and_says_something_needs_a_look(
    snapshot, changed, monkeypatch, tmp_path, capsys
):
    baseline = tmp_path / "old.json"
    baseline.write_text(snapshot_text(changed), encoding="utf-8")
    assert read_snapshot(baseline) == changed
    failed = [("https://example.com/prices", "could not be fetched")]
    monkeypatch.setattr(updates, "take_snapshot", lambda: snapshot)
    monkeypatch.setattr(updates, "newest_release", lambda: INSTALLED)
    monkeypatch.setattr(updates, "source_problems", lambda: failed)
    output = tmp_path / "reports" / "update-report.md"
    assert main(["--baseline", str(baseline), "--output", str(output)]) == CHANGES_FOUND
    text = output.read_text(encoding="utf-8")
    assert text == capsys.readouterr().out
    assert text.startswith("# What changed for the page\n\n## In short\n")
    assert "- https://example.com/prices: could not be fetched." in text


def test_the_command_checks_no_sources_when_the_page_cannot_be_built(snapshot, monkeypatch, capsys):
    broken = {key: value for key, value in snapshot.items() if key != "page"}
    broken["page_error"] = "ImportError: cannot import name 'text_impacts'"

    def never() -> list[tuple[str, str]]:
        raise AssertionError("The sources were checked although the page cannot be built")

    monkeypatch.setattr(updates, "take_snapshot", lambda: broken)
    monkeypatch.setattr(updates, "source_problems", never)
    assert main(["--skip-release-check"]) == CHANGES_FOUND
    assert "`ImportError: cannot import name 'text_impacts'`" in capsys.readouterr().out


def test_the_command_prints_a_release_only_when_it_is_newer(monkeypatch, capsys):
    monkeypatch.setattr(updates, "newest_release", lambda: "99.0.0")
    assert main(["--newer-release"]) == 0
    assert capsys.readouterr().out == "99.0.0\n"
    monkeypatch.setattr(updates, "newest_release", lambda: INSTALLED)
    assert main(["--newer-release"]) == 0
    assert capsys.readouterr().out == ""


def test_the_command_writes_the_snapshot_where_it_is_told(tmp_path, capsys):
    written = tmp_path / "snapshot.json"
    assert main(["--write-snapshot", "--baseline", str(written)]) == 0
    assert written.read_text(encoding="utf-8") == BASELINE.read_text(encoding="utf-8")
    assert f"Wrote {written}" in capsys.readouterr().out


def test_the_command_writes_no_snapshot_when_the_page_cannot_be_built(monkeypatch, tmp_path, capsys):
    def gone() -> dict[str, Any]:
        raise ValueError("EcoLogits has no model 'gpt-5.5' for 'openai'")

    monkeypatch.setattr(updates, "page_figures", gone)
    written = tmp_path / "snapshot.json"
    assert main(["--write-snapshot", "--baseline", str(written)]) == 1
    assert not written.exists()
    assert "The snapshot was not written, because the page cannot be built" in capsys.readouterr().err


# ---- The weekly workflow


def _workflow(name: str) -> str:
    return (updates.ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")


def test_the_weekly_workflow_asks_the_command_only_for_what_it_offers():
    """The workflow runs on GitHub alone, so a renamed option would only show up there."""
    workflow = _workflow("weekly-update.yml")
    used = set(
        re.findall(r"(?<![\w-])--[a-z][a-z-]+", " ".join(re.findall(r"update-report[^\n]*", workflow)))
    )
    used |= set(re.findall(r"options\+?=\((--[a-z-]+)", workflow))
    offered = set(
        re.findall(r'add_argument\(\s*"(--[a-z-]+)"', Path(updates.__file__).read_text(encoding="utf-8"))
    )
    assert used == {"--newer-release", "--output", "--skip-release-check", "--write-snapshot"}
    assert used <= offered


def test_the_weekly_workflow_reads_the_commands_exit_status_as_the_command_gives_it():
    assert f'[ "$status" -ne {CHANGES_FOUND} ]' in _workflow("weekly-update.yml")


def test_ci_checks_the_snapshot_and_dependabot_leaves_ecologits_to_the_weekly_check():
    assert (
        "uv run update-report --write-snapshot\n          git diff --exit-code data/ecologits_snapshot.json"
        in (_workflow("ci.yml"))
    )
    dependabot = (updates.ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    assert '- dependency-name: "ecologits"\n' in dependabot
