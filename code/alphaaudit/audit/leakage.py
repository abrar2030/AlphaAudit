"""Detect look-ahead by recomputing a strategy on truncated data."""

import numpy as np
import pandas as pd

from alphaaudit.core.config import Settings
from alphaaudit.core.strategies import Builder


def truncation_test(
    build: Builder,
    panel: pd.DataFrame,
    settings: Settings,
    dates: pd.DatetimeIndex,
    cuts: int = 4,
) -> float:
    """Largest weight change caused by removing later data.

    A causal strategy returns exactly zero.
    """
    full = build(panel, settings)
    worst = 0.0
    for position in np.linspace(len(dates) * 0.2, len(dates) - 2, cuts).astype(int):
        cut = dates[position]
        short = build(panel.loc[:cut], settings)
        seen = dates[dates <= cut]
        a = full.reindex(seen).fillna(0.0)
        b = short.reindex(index=seen, columns=a.columns).fillna(0.0)
        worst = max(worst, float((a - b).abs().to_numpy().max()))
    return worst
