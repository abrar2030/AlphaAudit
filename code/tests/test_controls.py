import numpy as np
import pandas as pd

from alphaaudit import config
from alphaaudit.backtest.controls import constant_exposure, exposure_controls
from alphaaudit.backtest.holdout import spec_hash


def test_constant_exposure_keeps_weights_summing_to_one():
    w = pd.DataFrame({"SPY": [0.6, 0.6], "IEF": [0.4, 0.4], "CASH": [0.0, 0.0]})
    out = constant_exposure(w, 0.75)
    assert np.allclose(out["CASH"], 0.25)
    assert np.allclose(out.sum(axis=1), 1.0)


def test_control_matches_overlay_average_cash():
    dates = pd.date_range("2015-01-31", periods=48, freq="ME")
    rng = np.random.default_rng(0)
    rets = pd.DataFrame(
        rng.normal(0.005, 0.03, (48, len(config.ASSETS))),
        index=dates,
        columns=config.ASSETS,
    )
    rf = pd.Series(0.001, index=dates)
    regime = pd.Series((np.arange(48) % 3 == 0).astype(float), index=dates)
    universe = {d: ["SPY", "IEF", "GLD"] for d in dates}
    table = exposure_controls(universe, rets, rf, regime).set_index("Strategy")
    cash = table.loc["Regime_60_40", "AvgCash"]
    assert cash == table.loc["Constant_60_40", "AvgCash"]
    assert 0.0 < cash < 1.0


def test_spec_hash_ignores_data_end_date(monkeypatch):
    before = spec_hash()
    monkeypatch.setattr(config, "END_DATE", "2030-01-01")
    assert spec_hash() == before
    monkeypatch.setattr(config, "TAU", 0.1)
    assert spec_hash() != before
