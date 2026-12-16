"""Corrections for having tried many strategies."""

from itertools import combinations

import numpy as np
from scipy.stats import kurtosis, norm, skew

from alphaaudit.core.metrics import sharpe

EULER = 0.5772156649015329


def holm(p_values: list[float]) -> list[float]:
    """Holm adjusted p-values in the input order."""
    order = np.argsort(p_values)
    out, running = [0.0] * len(p_values), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[i]))
        out[i] = running
    return out


def deflated_sharpe(excess: np.ndarray, trial_sharpes: list[float]) -> float:
    """Probability that the Sharpe ratio beats the best expected from noise.

    trial_sharpes are annualised Sharpe ratios of every variant tried.
    """
    monthly = excess.mean() / excess.std(ddof=1)
    trials = max(len(trial_sharpes), 2)
    spread = (
        np.std(np.array(trial_sharpes) / np.sqrt(12), ddof=1) if trials > 1 else 0.0
    )
    threshold = spread * (
        (1 - EULER) * norm.ppf(1 - 1 / trials)
        + EULER * norm.ppf(1 - 1 / (trials * np.e))
    )
    n = len(excess)
    g3, g4 = skew(excess), kurtosis(excess, fisher=False)
    scale = np.sqrt(1 - g3 * monthly + (g4 - 1) / 4 * monthly**2)
    return float(norm.cdf((monthly - threshold) * np.sqrt(n - 1) / scale))


def spa_test(differences: np.ndarray, idx: np.ndarray) -> float:
    """Hansen's test that no strategy beats its control on mean return.

    differences has one column per strategy and one row per month.
    """
    n = len(differences)
    mean = differences.mean(axis=0)
    boot = differences[idx].mean(axis=1)
    omega = np.sqrt(n) * boot.std(axis=0, ddof=1)
    omega = np.where(omega > 0, omega, 1.0)
    observed = max(0.0, float(np.max(np.sqrt(n) * mean / omega)))
    keep = mean >= -omega / np.sqrt(n) * np.sqrt(2 * np.log(np.log(n)))
    centred = boot - np.where(keep, mean, 0.0)
    null = np.maximum(0.0, (np.sqrt(n) * centred / omega).max(axis=1))
    return float((np.sum(null >= observed) + 1) / (len(null) + 1))


def overfitting_probability(excess: np.ndarray, blocks: int) -> float:
    """Probability of backtest overfitting by symmetric cross-validation.

    excess has one column per strategy and one row per month.
    """
    parts = np.array_split(np.arange(len(excess)), blocks)
    below, total = 0, 0
    for chosen in combinations(range(blocks), blocks // 2):
        train = np.concatenate([parts[i] for i in chosen])
        test = np.concatenate([parts[i] for i in range(blocks) if i not in chosen])
        best = int(np.argmax(sharpe(excess[train].T)))
        out_of_sample = sharpe(excess[test].T)
        rank = (np.sum(out_of_sample <= out_of_sample[best])) / (len(out_of_sample) + 1)
        below += rank <= 0.5
        total += 1
    return below / total
