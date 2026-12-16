import subprocess
import sys
import tomllib
from pathlib import Path

import alphaaudit
from alphaaudit.cli import main as cli

ROOT = Path(__file__).resolve().parents[2]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_documents_every_command():
    parser = cli.build_parser()
    actions = [a for a in parser._actions if hasattr(a, "choices") and a.choices]
    commands = {name for a in actions for name in a.choices if name != "-h"}
    missing = [c for c in commands if f"`alphaaudit {c}" not in README]
    assert not missing, missing


def test_readme_documents_every_setting():
    spec = tomllib.loads(
        (ROOT / "code" / "alphaaudit" / "configs" / "study.toml").read_text()
    )
    missing = [
        f"{section}.{key}"
        for section, values in spec.items()
        for key in values
        if section != "episodes" and f"`{key}`" not in README
    ]
    assert not missing, missing


def test_readme_documents_every_strategy():
    from alphaaudit.core.strategies import BENCHMARKS, CANDIDATES

    names = [s.name for s in CANDIDATES + BENCHMARKS]
    assert not [n for n in names if f"`{n}`" not in README]


def test_version_is_consistent():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["version"] == alphaaudit.__version__


def test_python_dash_m_entry_point():
    out = subprocess.run(
        [sys.executable, "-m", "alphaaudit", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "audit" in out.stdout


def test_dev_requirements_match_the_dev_extra():
    extra = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
        "optional-dependencies"
    ]["dev"]
    lines = (ROOT / "infrastructure" / "requirements-dev.txt").read_text().split("\n")
    pinned = {line.strip() for line in lines if line.strip() and line[0] != "-"}
    assert pinned == set(extra)


def test_runtime_requirements_are_pinned_versions_of_the_dependencies():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    names = {
        d.split(">")[0].split("=")[0].split("<")[0] for d in project["dependencies"]
    }
    lines = (ROOT / "infrastructure" / "requirements.txt").read_text().split("\n")
    pinned = {line.split("=")[0].split(">")[0] for line in lines if line.strip()}
    assert names <= pinned
