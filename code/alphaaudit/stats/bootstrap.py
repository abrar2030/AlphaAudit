"""Stationary bootstrap for paired comparisons."""

from collections.abc import Callable

import numpy as np


def indices(n: int, draws: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """Index matrix of a stationary bootstrap."""
    restart = rng.random((draws, n)) < 1.0 / block
    restart[:, 0] = True
    starts = rng.integers(0, n, (draws, n))
    out = np.empty((draws, n), dtype=np.int64)
    out[:, 0] = starts[:, 0]
    for t in range(1, n):
        out[:, t] = np.where(restart[:, t], starts[:, t], (out[:, t - 1] + 1) % n)
    return out


def paired_difference(
    a: np.ndarray,
    b: np.ndarray,
    metric: Callable[[np.ndarray], np.ndarray],
    idx: np.ndarray,
) -> dict[str, float]:
    """Difference of a metric with an interval and p-value from the same draws."""
    observed = float(metric(a) - metric(b))
    diffs = metric(a[idx]) - metric(b[idx])
    tail = min(np.mean(diffs <= 0), np.mean(diffs >= 0))
    low, high = np.percentile(diffs, [2.5, 97.5])
    return {
        "diff": observed,
        "ci_low": float(low),
        "ci_high": float(high),
        "p_value": float(min(1.0, 2 * tail + 1 / len(diffs))),
    }
