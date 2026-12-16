"""How accurate must a market timer be before this data could tell?"""

import numpy as np
import pandas as pd

from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.strategies import CANDIDATES
from alphaaudit.stats.timing import circular_shift_test


def noisy_oracle(
    truth: np.ndarray, accuracy: float, rng: np.random.Generator
) -> np.ndarray:
    """Flags that follow the truth with the given probability, else chance."""
    chance = rng.random(len(truth)) < truth.mean()
    informed = rng.random(len(truth)) < accuracy
    return np.where(informed, truth, chance)


def skill_frontier(market: backtest.Market, settings: Settings) -> pd.DataFrame:
    """Pass rate of simulated timers on the real return history.

    The truth is the worst fifth of months for the base portfolio. Each timer
    must clear the same threshold as a real rule after correcting for all
    candidates.
    """
    mix = pd.Series(settings.portfolio["base"])
    returns = market.forward[mix.index] @ mix
    truth = (returns <= returns.quantile(0.2)).to_numpy()
    base = pd.DataFrame(
        np.tile(mix.to_numpy(), (len(returns), 1)), returns.index, mix.index
    )
    narrow = backtest.Market(market.forward[mix.index], market.cash)
    cut = 1.0 - settings.portfolio["stressed_exposure"]
    threshold = settings.inference["alpha"] / len(CANDIDATES)
    rng = np.random.default_rng(settings.inference["seed"])
    rows = []
    for accuracy in settings.frontier["accuracies"]:
        passes, saved = 0, []
        for _ in range(settings.frontier["simulations"]):
            flags = noisy_oracle(truth, accuracy, rng)
            test = circular_shift_test(
                base,
                pd.Series(1.0 - cut * flags, index=returns.index),
                narrow,
                settings.portfolio["cost_bps"],
                settings.inference["min_shift_months"],
            )
            passes += test["p_drawdown"] <= threshold
            saved.append(test["drawdown_percentile"])
        rows.append(
            {
                "accuracy": accuracy,
                "pass_rate": passes / settings.frontier["simulations"],
                "median_percentile": float(np.median(saved)),
            }
        )
    return pd.DataFrame(rows)
