from dataclasses import replace

import numpy as np
import pandas as pd
from alphaaudit.audit.attribution import attribute
from alphaaudit.audit.dependence import leave_one_episode_out, worst_case
from alphaaudit.audit.engine import audit_weights
from alphaaudit.audit.leakage import truncation_test
from alphaaudit.core import backtest
from alphaaudit.core.strategies import CANDIDATES
from alphaaudit.data.panel import month_ends
from alphaaudit.research.frontier import noisy_oracle


def _timer(panel, lag):
    """Invest after a rise. A negative lag peeks at the coming month."""
    prices = panel["SPY"].reindex(month_ends(panel.index))
    change = prices.shift(lag) / prices - 1 if lag else prices / prices.shift(1) - 1
    return pd.DataFrame({"SPY": (change > 0).astype(float)})


def honest(panel, settings):
    return _timer(panel, 0)


def cheating(panel, settings):
    return _timer(panel, -1)


def _market(panel, settings):
    return backtest.Market.from_panel(panel, settings.data["assets"]).between(
        settings.data["evaluation_start"]
    )


def test_leakage_test_catches_a_cheat(panel, settings):
    dates = _market(panel, settings).forward.index
    assert truncation_test(honest, panel, settings, dates) == 0.0
    assert truncation_test(cheating, panel, settings, dates) > 0.5


def test_perfect_foresight_passes_timing_test(panel, settings):
    market = _market(panel, settings)
    weights = cheating(panel, settings)
    result = audit_weights("oracle", "external", weights, market, settings)
    assert result.timing is not None
    assert result.timing["p_drawdown"] < 0.05
    assert result.drawdown_test["diff"] > 0
    result.adjusted_p, result.leak = result.primary_p, 1.0
    assert result.verdict(0.05, 0.1) == "rejected: uses future data"


def test_control_matches_average_exposure(panel, settings):
    market = _market(panel, settings)
    weights = honest(panel, settings)
    result = audit_weights("honest", "external", weights, market, settings)
    held = backtest.align(weights, market)
    assert np.isclose(result.control["turnover"].iloc[0], held["SPY"].mean())


def test_every_builtin_strategy_is_causal(panel, settings):
    dates = _market(panel, settings).forward.index
    for strategy in CANDIDATES:
        weights = strategy.build(panel, settings)
        assert (weights.reindex(dates).fillna(0).sum(axis=1) <= 1 + 1e-9).all()
        leak = truncation_test(strategy.build, panel, settings, dates, cuts=2)
        assert leak <= 1e-8, strategy.name


def test_attribution_adds_up_to_the_net_return(panel, settings):
    market = _market(panel, settings)
    weights = honest(panel, settings)
    parts = attribute(weights, market, cost_bps=10)
    net = backtest.run(weights.reindex(market.forward.index), market, 10)["net"]
    assert np.allclose(parts.sum(axis=1), net)


def test_noisy_oracle_accuracy():
    rng = np.random.default_rng(0)
    truth = rng.random(5000) < 0.2
    assert (noisy_oracle(truth, 1.0, rng) == truth).all()
    assert abs(np.corrcoef(noisy_oracle(truth, 0.0, rng), truth)[0, 1]) < 0.05


def test_episode_removal_reports_the_worst_case(panel, settings):
    spec = replace(settings, episodes={"one": ["2011-01-31", "2011-12-31"]})
    market = _market(panel, spec)
    rows = leave_one_episode_out("honest", honest(panel, spec), market, spec)
    worst = worst_case(pd.DataFrame(rows), 0.05)
    assert list(worst["without"]) == ["one"]
