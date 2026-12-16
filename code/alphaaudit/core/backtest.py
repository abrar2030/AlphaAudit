"""Monthly backtest with weight drift and transaction costs."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from alphaaudit.data.panel import month_ends


@dataclass(frozen=True)
class Market:
    """Monthly simple returns and the monthly cash rate, indexed by month end.

    The row at date d holds the return earned from d to the next month end.
    """

    forward: pd.DataFrame
    cash: pd.Series

    @classmethod
    def from_panel(cls, panel: pd.DataFrame, assets: list[str]) -> "Market":
        """Build forward returns from a daily panel."""
        dates = month_ends(panel.index)
        prices = panel[[a for a in assets if a in panel]].reindex(dates)
        forward = (prices.shift(-1) / prices - 1.0).iloc[:-1]
        cash = (panel["RF"].reindex(dates) / 12.0).iloc[:-1]
        return cls(forward, cash)

    def between(self, start: str | pd.Timestamp) -> "Market":
        """Decision dates on or after start."""
        keep = self.forward.index >= pd.Timestamp(start)
        return Market(self.forward[keep], self.cash[keep])


def align(weights: pd.DataFrame, market: Market) -> pd.DataFrame:
    """Weights on the market's dates and assets, rejecting gaps and bad rows."""
    unknown = set(weights.columns) - set(market.forward.columns)
    if unknown:
        raise ValueError(f"unknown assets in weights: {sorted(unknown)}")
    missing = market.forward.index.difference(weights.index)
    if len(missing):
        raise ValueError(
            f"weights lack {len(missing)} dates, first {missing[0].date()}"
        )
    out = weights.reindex(index=market.forward.index, columns=market.forward.columns)
    out = out.fillna(0.0)
    held_without_price = (out != 0) & market.forward.isna()
    if held_without_price.to_numpy().any():
        raise ValueError("weights hold an asset on a date without a price")
    return out


def simulate(
    weights: np.ndarray, returns: np.ndarray, cash: np.ndarray, cost_bps: float
) -> tuple[np.ndarray, np.ndarray]:
    """Net returns and turnover of many weight paths at once.

    weights has shape (paths, months, assets).
    """
    paths, months, _ = weights.shape
    net, turnover = np.empty((paths, months)), np.empty((paths, months))
    held = np.zeros((paths, weights.shape[2]))
    for t in range(months):
        w = weights[:, t]
        turnover[:, t] = np.abs(w - held).sum(axis=1)
        gross = w @ returns[t] + (1.0 - w.sum(axis=1)) * cash[t]
        net[:, t] = gross - turnover[:, t] * cost_bps / 10000.0
        held = w * (1.0 + returns[t]) / (1.0 + gross)[:, None]
    return net, turnover


def run(weights: pd.DataFrame, market: Market, cost_bps: float) -> pd.DataFrame:
    """Net returns of target weights rebalanced monthly; the rest is cash."""
    w = align(weights, market).to_numpy()[None]
    r = market.forward.fillna(0.0).to_numpy()
    rf = market.cash.to_numpy()
    net, turnover = simulate(w, r, rf, cost_bps)
    return pd.DataFrame(
        {"net": net[0], "excess": net[0] - rf, "turnover": turnover[0]},
        index=market.forward.index,
    )
