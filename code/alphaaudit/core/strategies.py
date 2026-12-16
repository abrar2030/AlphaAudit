"""Built-in strategies. A strategy maps a daily panel to month-end weights."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd

from alphaaudit.core.config import Settings
from alphaaudit.data.panel import month_ends
from alphaaudit.signals import regimes, returns, risk

Builder = Callable[[pd.DataFrame, Settings], pd.DataFrame]


@dataclass(frozen=True)
class Strategy:
    """A named weight rule and what it should be compared with.

    control names a benchmark; None means a constant mix of the same average
    exposure as the strategy.
    """

    name: str
    family: str
    build: Builder
    control: str | None = None


def _base(exposure: pd.Series, settings: Settings) -> pd.DataFrame:
    """Base portfolio scaled by an exposure path."""
    weights = pd.Series(settings.portfolio["base"])
    return pd.DataFrame(
        np.outer(exposure.to_numpy(), weights.to_numpy()),
        index=exposure.index,
        columns=weights.index,
    )


def overlay(panel: pd.DataFrame, settings: Settings, rule: str) -> pd.DataFrame:
    """Cut the base portfolio's exposure when a stress rule fires."""
    flags = regimes.RULES[rule](panel, settings).reindex(month_ends(panel.index))
    cut = 1.0 - settings.portfolio["stressed_exposure"]
    return _base((1.0 - cut * flags).dropna(), settings)


def volatility_target(
    panel: pd.DataFrame, settings: Settings, model: str
) -> pd.DataFrame:
    """Scale the base portfolio by a volatility forecast."""
    daily = risk.base_returns(panel, settings)
    variance = risk.MODELS[model](daily, settings)
    return _base(risk.target_exposure(daily, variance).dropna(), settings)


def _universe(panel: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Inverse volatility of each asset once it has enough history."""
    assets = [a for a in settings.data["assets"] if a in panel]
    dates = month_ends(panel.index)
    history = panel[assets].reindex(dates).notna().cumsum()
    vol = np.log(panel[assets]).diff().rolling(63).std().reindex(dates)
    eligible = history >= settings.forecasting["min_asset_months"]
    return (1.0 / vol).where(eligible)


def _normalise(raw: pd.DataFrame) -> pd.DataFrame:
    """Rows that sum to one, dropping dates with no eligible asset."""
    total = raw.sum(axis=1)
    return raw[total > 0].div(total[total > 0], axis=0).fillna(0.0)


def static_base(panel: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Constant base portfolio."""
    return _base(pd.Series(1.0, index=month_ends(panel.index)), settings)


def equal_weight(panel: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Equal weights across eligible assets."""
    return _normalise(_universe(panel, settings).notna().astype(float))


def inverse_vol(panel: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Weights proportional to inverse volatility."""
    return _normalise(_universe(panel, settings))


def forecast_tilt(
    panel: pd.DataFrame,
    settings: Settings,
    kind: str,
    predictions: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Inverse volatility weights tilted toward higher forecasts.

    Dates before the first forecast hold the untilted portfolio.
    """
    base = _universe(panel, settings)
    if predictions is None:
        predictions = returns.forecast(panel, settings, kind)
    scale = returns.features(panel, list(base.columns))["vol"] * np.sqrt(21)
    score = (predictions["forecast"] / scale.reindex(predictions.index)).unstack()
    score = score.reindex(columns=base.columns).where(base.reindex(score.index).notna())
    z = score.sub(score.mean(axis=1), axis=0)
    z = z.div(score.std(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    multiplier = (1.0 + settings.forecasting["tilt"] * z).clip(0.0, 2.0)
    multiplier = multiplier.reindex(base.index).fillna(1.0)
    return _normalise(base * multiplier)


BENCHMARKS = [
    Strategy("static_60_40", "benchmark", static_base),
    Strategy("equal_weight", "benchmark", equal_weight),
    Strategy("inverse_vol", "benchmark", inverse_vol),
]

CANDIDATES = (
    [
        Strategy(f"{rule}_overlay", "timing", partial(overlay, rule=rule))
        for rule in regimes.RULES
    ]
    + [
        Strategy(f"voltarget_{model}", "risk", partial(volatility_target, model=model))
        for model in risk.MODELS
    ]
    + [
        Strategy(
            f"ml_{kind}", "forecast", partial(forecast_tilt, kind=kind), "inverse_vol"
        )
        for kind in ("ridge", "gbm")
    ]
)
