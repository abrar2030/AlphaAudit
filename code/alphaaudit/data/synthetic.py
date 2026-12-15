"""Synthetic panels with a known amount of return predictability."""

import numpy as np
import pandas as pd


def planted_panel(
    assets: list[str],
    r2: float = 0.0,
    start: str = "2003-01-01",
    end: str = "2026-11-30",
    seed: int = 0,
) -> pd.DataFrame:
    """Panel where each asset's own last month explains a share r2 of its next.

    The signal differs between assets, so a portfolio can act on it. With r2
    equal to zero the returns are unpredictable, which gives a placebo.
    """
    if not 0.0 <= r2 < 1.0:
        raise ValueError("r2 must be in [0, 1)")
    rng = np.random.default_rng(seed)
    index = pd.bdate_range(start, end)
    months = index.to_period("M")
    labels = months.unique()
    slot = labels.get_indexer(months)
    vol = 0.01
    common = rng.normal(size=len(index))
    columns = {}
    for asset in assets:
        noise = vol * (0.6 * common + 0.8 * rng.normal(size=len(index)))
        returns = noise + 0.0003
        previous = 0.0
        for i in range(len(labels)):
            days = slot == i
            returns[days] += np.sqrt(r2) * previous / days.sum()
            previous = returns[days].sum() - 0.0003 * days.sum()
        columns[asset] = 100.0 * np.exp(np.cumsum(returns))
    panel = pd.DataFrame(columns, index=index)
    level = np.zeros(len(labels))
    for i in range(1, len(labels)):
        level[i] = 0.7 * level[i - 1] + np.sqrt(1 - 0.7**2) * rng.normal()
    panel["VIX"] = 20.0 * np.exp(
        0.25 * level[slot] + 0.02 * rng.normal(size=len(index))
    )
    panel["RF"] = 0.02
    return panel
