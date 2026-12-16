import json

import pandas as pd
import pytest
from alphaaudit.data.synthetic import planted_panel
from alphaaudit.pipeline import freeze

from tests.conftest import ASSETS


def test_freeze_record_is_never_replaced(panel, settings, tmp_path):
    path = tmp_path / "freeze.json"
    first = freeze.freeze(panel, settings, path)
    later = planted_panel(ASSETS, start="2004-01-01", end="2018-06-29", seed=1)
    assert freeze.freeze(later, settings, path) == first


def test_holdout_scores_only_months_after_the_freeze(panel, settings, tmp_path):
    path = tmp_path / "freeze.json"
    freeze.freeze(panel, settings, path)
    later = planted_panel(ASSETS, start="2004-01-01", end="2018-06-29", seed=1)
    table, status = freeze.holdout(later, settings, path)
    assert status["spec_unchanged"]
    assert status["new_months"] >= 5
    assert len(table) == 9
    assert (table["months"] == status["new_months"]).all()


def test_holdout_flags_a_changed_specification(panel, settings, tmp_path):
    path = tmp_path / "freeze.json"
    freeze.freeze(panel, settings, path)
    record = json.loads(path.read_text())
    path.write_text(json.dumps({**record, "spec_hash": "0" * 64}))
    _, status = freeze.holdout(panel, settings, path)
    assert not status["spec_unchanged"]


def test_holdout_needs_a_freeze_record(panel, settings, tmp_path):
    with pytest.raises(FileNotFoundError):
        freeze.holdout(panel, settings, tmp_path / "missing.json")


def test_spec_hash_ignores_line_endings(settings, tmp_path):
    text = settings.path.read_bytes().replace(b"\r\n", b"\n")
    crlf = tmp_path / "study.toml"
    crlf.write_bytes(text.replace(b"\n", b"\r\n"))
    assert freeze.spec_hash(settings) == freeze.spec_hash(
        type(settings)(
            **{
                k: getattr(settings, k)
                for k in (
                    "data",
                    "portfolio",
                    "regimes",
                    "risk",
                    "forecasting",
                    "inference",
                    "frontier",
                    "variants",
                    "episodes",
                )
            },
            path=crlf,
        )
    )


def test_frozen_dates_are_real_dates(panel, settings, tmp_path):
    record = freeze.freeze(panel, settings, tmp_path / "freeze.json")
    assert pd.Timestamp(record["data_through"]) <= panel.index[-1]
