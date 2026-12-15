import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = sorted((ROOT / "scripts").glob("*.sh"))
RUNNABLE = [s for s in SCRIPTS if not s.name.startswith("_")]
README = (ROOT / "README.md").read_text(encoding="utf-8")
posix = pytest.mark.skipif(
    os.name == "nt" or shutil.which("bash") is None, reason="needs a POSIX shell"
)


def test_every_script_is_documented():
    missing = [s.name for s in SCRIPTS if f"`scripts/{s.name}`" not in README]
    assert not missing, missing


def test_scripts_exist():
    assert len(RUNNABLE) >= 7


@posix
@pytest.mark.parametrize("script", SCRIPTS, ids=lambda s: s.name)
def test_script_is_strict_and_executable(script):
    text = script.read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/env bash\n")
    if not script.name.startswith("_"):
        assert "set -euo pipefail" in text
        assert os.access(script, os.X_OK), "run chmod +x"


@posix
@pytest.mark.parametrize("script", SCRIPTS, ids=lambda s: s.name)
def test_script_syntax(script):
    subprocess.run(["bash", "-n", str(script)], check=True)


@posix
@pytest.mark.parametrize("script", RUNNABLE, ids=lambda s: s.name)
def test_help_prints_usage_and_exits_cleanly(script):
    out = subprocess.run(
        ["bash", str(script), "--help"], capture_output=True, text=True, check=True
    )
    assert "Usage:" in out.stdout


@posix
@pytest.mark.parametrize("script", RUNNABLE, ids=lambda s: s.name)
def test_unknown_option_is_rejected(script):
    if script.name == "docker_run.sh":
        pytest.skip("passes unknown arguments to the container")
    out = subprocess.run(
        ["bash", str(script), "--definitely-not-an-option"],
        capture_output=True,
        text=True,
    )
    assert out.returncode != 0
    assert "unknown option" in out.stderr


@posix
def test_release_needs_a_version():
    out = subprocess.run(
        ["bash", str(ROOT / "scripts" / "release.sh")], capture_output=True, text=True
    )
    assert out.returncode != 0 and "give the version" in out.stderr
