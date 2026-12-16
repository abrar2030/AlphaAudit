"""Walk-forward return forecasts from a pooled panel of assets."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from alphaaudit.core.config import Settings
from alphaaudit.data.panel import month_ends


def features(panel: pd.DataFrame, assets: list[str]) -> pd.DataFrame:
    """Month-end features of every asset, indexed by date and asset."""
    dates = month_ends(panel.index)
    vix = panel["VIX"]
    market = {
        "vix": np.log(vix),
        "vix_z": (vix - vix.rolling(252).mean()) / vix.rolling(252).std(),
    }
    frames = []
    for asset in assets:
        price = panel[asset]
        ret = np.log(price).diff()
        vol = ret.rolling(63).std()
        columns = {
            f"mom_{h}": np.log(price).diff(h) / (vol * np.sqrt(h))
            for h in (21, 63, 126, 252)
        }
        columns["trend"] = price / price.rolling(200).mean() - 1
        columns["drawdown"] = price / price.rolling(252).max() - 1
        columns["vol"] = vol
        frame = pd.DataFrame(columns | market).reindex(dates)
        frame["asset"] = asset
        frames.append(frame)
    out = pd.concat(frames).rename_axis("date").reset_index()
    return out.set_index(["date", "asset"]).dropna().sort_index()


def next_returns(panel: pd.DataFrame, assets: list[str]) -> pd.Series:
    """Return from each month end to the next, indexed by date and asset."""
    prices = panel[assets].reindex(month_ends(panel.index))
    forward = (prices.shift(-1) / prices - 1.0).iloc[:-1]
    return forward.stack().rename_axis(["date", "asset"])


def estimator(kind: str, settings: Settings) -> Any:
    """Unfitted regression model."""
    if kind == "ridge":
        return Ridge(alpha=settings.forecasting["ridge_alpha"])
    if kind == "gbm":
        return HistGradientBoostingRegressor(
            max_depth=2,
            learning_rate=0.03,
            max_iter=100,
            min_samples_leaf=50,
            early_stopping=False,
            random_state=settings.inference["seed"],
        )
    raise ValueError(f"unknown model {kind}")


def forecast(panel: pd.DataFrame, settings: Settings, kind: str) -> pd.DataFrame:
    """Forecasts and the historical mean for each date and asset.

    A model used at date d is trained on targets that were realised by d.
    """
    assets = [a for a in settings.data["assets"] if a in panel]
    cfg = settings.forecasting
    x = features(panel, assets)
    y = next_returns(panel, assets)
    y = y[y.index.isin(x.index)]
    scale = x["vol"] * np.sqrt(21)
    scaled = y / scale.reindex(y.index)
    dates = x.index.get_level_values("date").unique()
    when = x.index.get_level_values("date")
    target_when = scaled.index.get_level_values("date")
    rows = []
    for i in range(cfg["min_train_months"], len(dates), cfg["refit_months"]):
        block = dates[i : i + cfg["refit_months"]]
        past = target_when < dates[i]
        train = scaled[past]
        inputs = x.loc[train.index]
        mean, sd = inputs.mean(), inputs.std().replace(0, 1.0)
        model = estimator(kind, settings).fit(
            ((inputs - mean) / sd).to_numpy(), train.to_numpy()
        )
        test = x[when.isin(block)]
        prediction = model.predict(((test - mean) / sd).to_numpy())
        history = y[y.index.get_level_values("date") < dates[i]]
        baseline = history.groupby(level="asset").mean()
        names = test.index.get_level_values("asset")
        rows.append(
            pd.DataFrame(
                {
                    "forecast": prediction * scale.reindex(test.index).to_numpy(),
                    "hist_mean": baseline.reindex(names).to_numpy(),
                },
                index=test.index,
            )
        )
    out = pd.concat(rows)
    out["target"] = y.reindex(out.index)
    return out


def skill(forecasts: pd.DataFrame, start: str) -> dict[str, float]:
    """Out-of-sample R2 and rank IC, each averaged over assets.

    Averaging keeps the most volatile assets from dominating a pooled ratio.
    """
    frame = forecasts.dropna()
    frame = frame[frame.index.get_level_values("date") >= pd.Timestamp(start)]
    squared = pd.DataFrame(
        {
            "model": (frame["target"] - frame["forecast"]) ** 2,
            "mean": (frame["target"] - frame["hist_mean"]) ** 2,
        }
    )
    totals = squared.groupby(level="asset").sum()
    ic = frame.groupby(level="asset")[["forecast", "target"]].apply(
        lambda g: g["forecast"].rank().corr(g["target"].rank())
    )
    return {
        "r2_oos": float((1.0 - totals["model"] / totals["mean"]).mean()),
        "mean_ic": float(ic.mean()),
        "observations": float(len(frame)),
    }
