"""Is the timing of exposure better than the same exposure at other times?"""

import numpy as np
import pandas as pd

from alphaaudit.core import backtest
from alphaaudit.core.metrics import max_drawdown, sharpe


def circular_shift_test(
    base: pd.DataFrame,
    exposure: pd.Series,
    market: backtest.Market,
    cost_bps: float,
    min_shift: int,
) -> dict[str, float]:
    """Compare the real exposure path with every circular shift of itself.

    Shifts keep the average exposure and its persistence and break the link to
    the market, so they show what timing adds beyond holding less risk.
    """
    values = exposure.to_numpy()
    n = len(values)
    shifts = [0, *range(min_shift, n - min_shift)]
    paths = np.stack([np.roll(values, k) for k in shifts])
    weights = base.to_numpy()[None] * paths[:, :, None]
    rf = market.cash.to_numpy()
    net, _ = backtest.simulate(
        weights, market.forward.fillna(0.0).to_numpy(), rf, cost_bps
    )
    drawdown, ratio = max_drawdown(net), sharpe(net - rf)
    null = len(shifts) - 1
    return {
        "p_drawdown": float((1 + np.sum(drawdown[1:] >= drawdown[0])) / (1 + null)),
        "p_sharpe": float((1 + np.sum(ratio[1:] >= ratio[0])) / (1 + null)),
        "drawdown_percentile": float(np.mean(drawdown[1:] < drawdown[0])),
        "median_shifted_drawdown": float(np.median(drawdown[1:])),
    }
