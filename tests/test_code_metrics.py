"""The complexity gate measures Python and JavaScript, and fails only when a file is over a limit."""

from __future__ import annotations

import code_metrics
import pytest

SIMPLE_PYTHON = "def double(value):\n    return value * 2\n"
SIMPLE_SCRIPT = "function double(value) {\n  return value * 2;\n}\n"
# One function with 25 branches, which is over the limit of 20.
BRANCHY_PYTHON = "def pick(n):\n" + "".join(f"    if n == {at}:\n        return {at}\n" for at in range(25))
BRANCHY_SCRIPT = (
    "function pick(n) {\n" + "".join(f"  if (n === {at}) return {at};\n" for at in range(25)) + "}\n"
)


def _folder(tmp_path, files: dict[str, str]) -> str:
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return str(tmp_path)


def test_a_simple_python_file_passes(tmp_path):
    (tmp_path / "simple.py").write_text(SIMPLE_PYTHON, encoding="utf-8")
    row = code_metrics.measure(tmp_path / "simple.py")
    assert row["cyclomatic_max"] == 1
    assert row["cognitive_max"] == 0
    assert row["mi"] > code_metrics.MIN_MAINTAINABILITY
    assert row["bad"] is False


def test_a_script_is_measured_for_cyclomatic_complexity_only(tmp_path):
    (tmp_path / "simple.js").write_text(SIMPLE_SCRIPT, encoding="utf-8")
    row = code_metrics.measure(tmp_path / "simple.js")
    assert row == {"path": str(tmp_path / "simple.js"), "cyclomatic_max": 1, "bad": False}


@pytest.mark.parametrize(("name", "text"), [("branchy.py", BRANCHY_PYTHON), ("branchy.js", BRANCHY_SCRIPT)])
def test_a_function_with_too_many_branches_is_over_the_limit(tmp_path, name, text):
    (tmp_path / name).write_text(text, encoding="utf-8")
    row = code_metrics.measure(tmp_path / name)
    assert row["cyclomatic_max"] > code_metrics.MAX_CYCLOMATIC
    assert row["bad"] is True


def test_the_gate_passes_a_folder_of_simple_files(tmp_path, capsys):
    folder = _folder(
        tmp_path, {"simple.py": SIMPLE_PYTHON, "simple.js": SIMPLE_SCRIPT, "notes.txt": "ignored"}
    )
    assert code_metrics.main(["--fail-on-bad", "--paths", folder]) == 0
    assert "Checked 2 files; 0 are over a limit." in capsys.readouterr().out


def test_the_gate_fails_a_folder_with_a_file_over_the_limit(tmp_path, capsys):
    folder = _folder(tmp_path, {"simple.py": SIMPLE_PYTHON, "branchy.py": BRANCHY_PYTHON})
    assert code_metrics.main(["--fail-on-bad", "--paths", folder]) == 1
    assert "Checked 2 files; 1 are over a limit." in capsys.readouterr().out
    # Without --fail-on-bad the gate only reports.
    assert code_metrics.main(["--paths", folder]) == 0


def test_the_gate_writes_every_files_figures_when_asked(tmp_path):
    folder = _folder(tmp_path, {"simple.py": SIMPLE_PYTHON})
    output = tmp_path / "metrics.json"
    code_metrics.main(["--paths", folder, "--output", str(output)])
    assert '"cyclomatic_max": 1' in output.read_text(encoding="utf-8")


def test_a_folder_that_does_not_exist_is_refused(tmp_path):
    with pytest.raises(SystemExit, match="No such folder"):
        code_metrics.main(["--paths", str(tmp_path / "missing")])
