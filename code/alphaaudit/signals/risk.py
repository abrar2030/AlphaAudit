"""Volatility forecasts for the base portfolio."""

import numpy as np
import pandas as pd

from alphaaudit.core.config import Settings
from alphaaudit.data.panel import month_ends

HORIZON = 21
MIN_DAYS = 504


def base_returns(panel: pd.DataFrame, settings: Settings) -> pd.Series:
    """Daily returns of the base portfolio at constant weights."""
    weights = pd.Series(settings.portfolio["base"])
    returns = panel[list(weights.index)].pct_change(fill_method=None)
    return (returns @ weights).dropna()


def trailing(returns: pd.Series, settings: Settings) -> pd.Series:
    """Daily variance from a rolling window."""
    return (
        returns.rolling(settings.risk["trailing_days"])
        .var()
        .reindex(month_ends(returns.index))
    )


def ewma(returns: pd.Series, settings: Settings) -> pd.Series:
    """Daily variance with exponentially decaying weights."""
    lam = settings.risk["ewma_lambda"]
    smoothed = (returns**2).ewm(alpha=1 - lam, adjust=False, min_periods=63).mean()
    return smoothed.reindex(month_ends(returns.index))


def har(returns: pd.Series, settings: Settings) -> pd.Series:
    """Heterogeneous autoregression on daily, weekly and monthly variance."""
    squared = returns**2
    features = np.log(
        pd.DataFrame(
            {
                "day": squared,
                "week": squared.rolling(5).mean(),
                "month": squared.rolling(HORIZON).mean(),
            }
        )
        + 1e-8
    )
    future = np.log(squared.rolling(HORIZON).mean().shift(-HORIZON) + 1e-8)
    out = pd.Series(np.nan, index=month_ends(returns.index))
    for date in out.index:
        position = returns.index.get_loc(date)
        train = slice(0, max(0, position - HORIZON + 1))
        x, y = features.iloc[train].dropna(), future.iloc[train].dropna()
        x = x.loc[x.index.intersection(y.index)]
        if len(x) < MIN_DAYS:
            continue
        design = np.column_stack([np.ones(len(x)), x.to_numpy()])
        coef = np.linalg.lstsq(design, y.loc[x.index].to_numpy(), rcond=None)[0]
        residual = y.loc[x.index].to_numpy() - design @ coef
        point = coef @ np.concatenate([[1.0], features.loc[date].to_numpy()])
        out.loc[date] = np.exp(point) * np.mean(np.exp(residual))
    return out


MODELS = {"trailing": trailing, "ewma": ewma, "har": har}


def target_exposure(
    returns: pd.Series, variance: pd.Series, max_exposure: float = 1.0
) -> pd.Series:
    """Scale exposure to the median volatility seen so far, without leverage."""
    target = returns.rolling(HORIZON).var().expanding(MIN_DAYS).median()
    ratio = np.sqrt(target.reindex(variance.index) / variance)
    return ratio.clip(upper=max_exposure)


def qlike(panel: pd.DataFrame, settings: Settings, start: str) -> pd.DataFrame:
    """Loss of each variance forecast against the following month."""
    returns = base_returns(panel, settings)
    dates = month_ends(returns.index)
    squared = returns**2
    realised = pd.Series(
        [
            squared[(squared.index > a) & (squared.index <= b)].mean()
            for a, b in zip(dates[:-1], dates[1:], strict=True)
        ],
        index=dates[:-1],
    )
    rows = []
    for name, model in MODELS.items():
        ratio = (realised / model(returns, settings).reindex(realised.index))[
            realised.index >= pd.Timestamp(start)
        ].dropna()
        rows.append(
            {
                "model": name,
                "qlike": float((ratio - np.log(ratio) - 1).mean()),
                "months": len(ratio),
            }
        )
    return pd.DataFrame(rows)
