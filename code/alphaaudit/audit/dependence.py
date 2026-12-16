"""Does a timing result survive the removal of any single crisis?"""

import pandas as pd

from alphaaudit.audit.engine import audit_weights
from alphaaudit.core import backtest
from alphaaudit.core.config import Settings


def leave_one_episode_out(
    name: str,
    weights: pd.DataFrame,
    market: backtest.Market,
    settings: Settings,
) -> list[dict]:
    """Repeat the drawdown test with each episode's months deleted."""
    rows = []
    for episode, (first, last) in settings.episodes.items():
        inside = (market.forward.index >= first) & (market.forward.index <= last)
        if not inside.any():
            continue
        rest = backtest.Market(market.forward[~inside], market.cash[~inside])
        result = audit_weights(name, "external", weights, rest, settings)
        if result.timing is None:
            continue
        rows.append(
            {
                "strategy": name,
                "without": episode,
                "drawdown_saved": result.drawdown_test["diff"],
                "p_value": result.timing["p_drawdown"],
            }
        )
    return rows


def worst_case(rows: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """The removal that hurts each strategy most."""
    worst = rows.loc[rows.groupby("strategy", sort=False)["p_value"].idxmax()]
    return worst.assign(survives=worst["p_value"] <= threshold).reset_index(drop=True)
