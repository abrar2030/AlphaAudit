import numpy as np
import pandas as pd
import pytest
from alphaaudit.core import backtest
from alphaaudit.core.metrics import max_drawdown
from alphaaudit.data.panel import month_ends
from alphaaudit.data.synthetic import planted_panel
from alphaaudit.research.power import empirical_r2
from alphaaudit.stats.bootstrap import indices, paired_difference
from alphaaudit.stats.multiple import holm, overfitting_probability, spa_test


def test_drawdown_counts_a_first_month_loss():
    assert np.isclose(max_drawdown(np.array([-0.1, 0.05])), -0.1)


def test_backtest_charges_costs_and_pays_cash():
    dates = pd.date_range("2020-01-31", periods=3, freq="ME")
    market = backtest.Market(
        pd.DataFrame({"SPY": [0.0, 0.0, 0.0]}, index=dates),
        pd.Series(0.01, index=dates),
    )
    weights = pd.DataFrame({"SPY": [0.5, 0.5, 0.5]}, index=dates)
    out = backtest.run(weights, market, cost_bps=100)
    assert np.isclose(out["net"].iloc[0], 0.005 - 0.005)
    assert out["turnover"].iloc[1] < 0.01


def test_backtest_rejects_missing_dates():
    dates = pd.date_range("2020-01-31", periods=3, freq="ME")
    market = backtest.Market(
        pd.DataFrame({"SPY": [0.0] * 3}, index=dates), pd.Series(0.0, index=dates)
    )
    with pytest.raises(ValueError, match="lack"):
        backtest.run(pd.DataFrame({"SPY": [1.0]}, index=dates[:1]), market, 0)


def test_partial_month_is_dropped():
    index = pd.bdate_range("2026-01-01", "2026-03-13")
    assert month_ends(index)[-1] == pd.Timestamp("2026-02-27")


def test_bootstrap_interval_and_p_value_agree():
    rng = np.random.default_rng(0)
    a = rng.normal(0.02, 0.01, 200)
    b = a - 0.01
    idx = indices(200, 500, 6, rng)
    result = paired_difference(a, b, lambda x: x.mean(axis=-1), idx)
    assert result["ci_low"] > 0
    assert result["p_value"] < 0.05


def test_multiple_testing_tools():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    rng = np.random.default_rng(0)
    noise = rng.normal(0, 0.02, (120, 6))
    noise -= noise.mean(axis=0)
    idx = indices(120, 300, 6, rng)
    assert spa_test(noise, idx) > 0.5
    assert spa_test(noise + np.array([0.02, 0, 0, 0, 0, 0]), idx) < 0.05
    assert 0.0 <= overfitting_probability(noise, 8) <= 1.0


def test_planted_signal_has_the_requested_strength():
    null = empirical_r2(planted_panel(["SPY"], 0.0, start="1950-01-01"))
    strong = empirical_r2(planted_panel(["SPY"], 0.2, start="1950-01-01"))
    assert null < 0.02
    assert 0.12 < strong < 0.3
