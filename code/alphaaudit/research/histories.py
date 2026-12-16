"""Rerun the rules on alternate histories built from blocks of real days."""

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from alphaaudit.audit.engine import constant_mix
from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.metrics import max_drawdown, sharpe
from alphaaudit.core.strategies import CANDIDATES

BLOCK_DAYS = 252


def resample(panel: pd.DataFrame, seed: int) -> pd.DataFrame:
    """A new history made of year-long blocks of joint daily observations."""
    rng = np.random.default_rng(seed)
    prices = panel.drop(columns=["VIX", "RF"])
    returns = prices.pct_change(fill_method=None)
    n = len(panel) - 1
    starts = rng.integers(0, n, n // BLOCK_DAYS + 2)
    picks = np.concatenate([(np.arange(BLOCK_DAYS) + s) % n for s in starts])[:n] + 1
    drawn = returns.iloc[picks].fillna(0.0).to_numpy()
    values = prices.iloc[0].bfill().to_numpy() * np.vstack(
        [np.ones(prices.shape[1]), np.cumprod(1 + drawn, axis=0)]
    )
    out = pd.DataFrame(values, index=panel.index, columns=prices.columns)
    for name in ("VIX", "RF"):
        out[name] = panel[name].to_numpy()[np.concatenate([[0], picks])]
    return out


def one_history(panel: pd.DataFrame, seed: int, settings: Settings) -> list[dict]:
    """Effect of every timing and risk rule in one alternate history."""
    mix = settings.portfolio["base"]
    spec = settings.override("data", assets=list(mix))
    history = resample(panel[[*mix, "VIX", "RF"]], seed)
    market = backtest.Market.from_panel(history, list(mix)).between(
        spec.data["evaluation_start"]
    )
    cost = spec.portfolio["cost_bps"]
    rows = []
    for strategy in CANDIDATES:
        if strategy.family == "forecast":
            continue
        held = backtest.align(strategy.build(history, spec), market)
        own = backtest.run(held, market, cost)
        other = backtest.run(constant_mix(held, market), market, cost)
        rows.append(
            {
                "history": seed,
                "strategy": strategy.name,
                "drawdown_saved": float(
                    max_drawdown(own["net"].to_numpy())
                    - max_drawdown(other["net"].to_numpy())
                ),
                "sharpe_diff": float(
                    sharpe(own["excess"].to_numpy())
                    - sharpe(other["excess"].to_numpy())
                ),
            }
        )
    return rows


def run(
    panel: pd.DataFrame, settings: Settings, count: int = 50, jobs: int = -1
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Many alternate histories and the share in which each rule helps."""
    results = Parallel(n_jobs=jobs)(
        delayed(one_history)(panel, seed, settings) for seed in range(count)
    )
    trials = pd.DataFrame([row for rows in results for row in rows])
    grouped = trials.assign(
        helps_drawdown=trials["drawdown_saved"] > 0,
        helps_sharpe=trials["sharpe_diff"] > 0,
    ).groupby("strategy")
    table = grouped[
        ["drawdown_saved", "sharpe_diff", "helps_drawdown", "helps_sharpe"]
    ].mean()
    table["histories"] = grouped.size()
    return trials, table.reset_index()
