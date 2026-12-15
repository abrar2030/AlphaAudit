"""Performance statistics of monthly returns."""

import numpy as np
import pandas as pd


def sharpe(excess: np.ndarray) -> np.ndarray:
    """Annualised Sharpe ratio along the last axis."""
    sd = excess.std(axis=-1, ddof=1)
    safe = np.where(sd > 0, sd, 1.0)
    return np.where(sd > 0, excess.mean(axis=-1) / safe * np.sqrt(12), 0.0)


def max_drawdown(net: np.ndarray) -> np.ndarray:
    """Worst fall from a running peak, counting the starting value as a peak."""
    curve = np.cumprod(1.0 + net, axis=-1)
    peak = np.maximum(np.maximum.accumulate(curve, axis=-1), 1.0)
    return (curve / peak - 1.0).min(axis=-1)


def summarise(bt: pd.DataFrame) -> dict[str, float]:
    """Headline statistics of one backtest."""
    net = bt["net"].to_numpy()
    return {
        "ann_return": float(np.prod(1.0 + net) ** (12 / len(net)) - 1.0),
        "ann_vol": float(net.std(ddof=1) * np.sqrt(12)),
        "sharpe": float(sharpe(bt["excess"].to_numpy())),
        "max_drawdown": float(max_drawdown(net)),
        "turnover": float(bt["turnover"].mean() * 12),
        "months": float(len(net)),
    }
