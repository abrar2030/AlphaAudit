"""Split a strategy's return into static mix, timing, selection and costs."""

import numpy as np
import pandas as pd

from alphaaudit.core import backtest

PARTS = ("static_mix", "exposure_timing", "selection", "costs")


def attribute(
    weights: pd.DataFrame, market: backtest.Market, cost_bps: float
) -> pd.DataFrame:
    """Monthly attribution whose columns add up exactly to the net return.

    static_mix holds the average weights, exposure_timing scales that mix up
    and down, and selection is whatever changes its composition.
    """
    held = backtest.align(weights, market)
    returns = market.forward.fillna(0.0)
    mean = held.mean()
    average = float(mean.sum())
    exposure = held.sum(axis=1)
    scale = exposure / average
    mix_return = returns @ mean
    scaled = pd.DataFrame(np.outer(scale, mean), held.index, held.columns)
    turnover = backtest.run(held, market, cost_bps)["turnover"]
    return pd.DataFrame(
        {
            "static_mix": mix_return + (1.0 - average) * market.cash,
            "exposure_timing": (scale - 1.0) * mix_return
            - (exposure - average) * market.cash,
            "selection": ((held - scaled) * returns).sum(axis=1),
            "costs": -turnover * cost_bps / 10000.0,
        }
    )


def annualised(parts: pd.DataFrame) -> dict[str, float]:
    """Arithmetic annual contribution of each part."""
    return {name: float(parts[name].mean() * 12) for name in PARTS}
