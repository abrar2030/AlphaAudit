import json

import pytest
from alphaaudit.cli import main as cli
from alphaaudit.data.panel import cache_path
from alphaaudit.data.synthetic import planted_panel

SPEC_EDITS = (
    (
        'assets = ["SPY", "EFA", "TLT", "IEF", "HYG", "GLD", "DBC", "BTC-USD", '
        '"ETH-USD"]',
        'assets = ["SPY", "IEF", "GLD", "TLT"]',
    ),
    ('evaluation_start = "2008-01-01"', 'evaluation_start = "2010-01-01"'),
    ("draws = 4000", "draws = 200"),
    ("simulations = 200", "simulations = 5"),
)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    root = tmp_path_factory.mktemp("project")
    spec = cli.DEFAULT_SPEC.read_text()
    for old, new in SPEC_EDITS:
        assert old in spec
        spec = spec.replace(old, new)
    (root / "study.toml").write_text(spec)
    panel = planted_panel(
        ["SPY", "IEF", "GLD", "TLT"], start="2004-01-01", end="2017-12-29"
    )
    panel["RF"] *= 100
    raw = root / "raw"
    raw.mkdir()
    for name in panel:
        ticker = {"VIX": "^VIX", "RF": "^IRX"}.get(name, name)
        panel[name].to_csv(cache_path(raw, ticker))
    return root


def _run(project, *command):
    cli.main(
        [
            "--spec",
            str(project / "study.toml"),
            "--raw",
            str(project / "raw"),
            "--out",
            str(project / "results"),
            *command,
        ]
    )


def test_study_freeze_holdout_and_own_audit(project, capsys):
    _run(project, "study")
    out = project / "results"
    assert "Verdict" in (out / "report.md").read_text()
    assert json.loads((out / "summary.json").read_text())["strategies_tried"] == 9
    _run(project, "freeze")
    capsys.readouterr()
    _run(project, "holdout")
    status = json.loads(capsys.readouterr().out)
    assert status["spec_unchanged"] and status["new_months"] == 0
    weights = project / "mine.csv"
    weights.write_text(
        "date,SPY\n"
        + "".join(
            f"{d.date()},0.5\n"
            for d in cli.load_panel(
                cli.load_settings(project / "study.toml"), project / "raw"
            )
            .resample("BME")
            .last()
            .index
        )
    )
    _run(project, "audit", "--weights", str(weights), "--trials", "3")
    assert "look-ahead" in capsys.readouterr().out


def test_power_and_histories_commands(project):
    _run(project, "histories", "--count", "2", "--jobs", "1")
    assert (project / "results" / "histories.csv").exists()
    _run(project, "power", "--seeds", "1", "--jobs", "1")
    assert (project / "results" / "power.csv").exists()
