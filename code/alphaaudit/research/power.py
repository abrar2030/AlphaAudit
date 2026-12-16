"""Can the forecasters find a signal of known strength?"""

import logging
from typing import Any

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from alphaaudit.audit.engine import audit_weights
from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.strategies import forecast_tilt, inverse_vol
from alphaaudit.data.synthetic import planted_panel
from alphaaudit.signals import returns

log = logging.getLogger(__name__)

LEVELS = (0.0, 0.01, 0.03, 0.10)
MODELS = ("ridge", "gbm")
ASSETS = ["SPY", "EFA", "TLT", "IEF", "HYG", "GLD", "DBC"]


def one_trial(r2: float, seed: int, settings: Settings) -> list[dict[str, Any]]:
    """Run both forecasters on one synthetic history."""
    spec = settings.override("data", assets=ASSETS)
    panel = planted_panel(ASSETS, r2, seed=seed)
    market = backtest.Market.from_panel(panel, ASSETS).between(
        spec.data["evaluation_start"]
    )
    control = inverse_vol(panel, spec)
    rows = []
    for kind in MODELS:
        predictions = returns.forecast(panel, spec, kind)
        stats = returns.skill(predictions, spec.data["evaluation_start"])
        result = audit_weights(
            kind,
            "forecast",
            forecast_tilt(panel, spec, kind, predictions),
            market,
            spec,
            control,
        )
        test = result.sharpe_test
        rows.append(
            {
                "planted_r2": r2,
                "seed": seed,
                "model": kind,
                "r2_oos": stats["r2_oos"],
                "mean_ic": stats["mean_ic"],
                "sharpe_diff": test["diff"],
                "p_value": test["p_value"],
            }
        )
    return rows


def summarise(trials: pd.DataFrame, alpha: float) -> pd.DataFrame:
    """Detection rates for each signal strength and model."""
    trials = trials.assign(
        forecast_detected=trials["r2_oos"] > 0,
        portfolio_detected=(trials["sharpe_diff"] > 0) & (trials["p_value"] < alpha),
    )
    columns = [
        "r2_oos",
        "mean_ic",
        "sharpe_diff",
        "forecast_detected",
        "portfolio_detected",
    ]
    grouped = trials.groupby(["planted_r2", "model"])
    out = grouped[columns].mean()
    out["trials"] = grouped.size()
    return out.reset_index()


def run(
    settings: Settings, seeds: int = 20, jobs: int = -1
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All signal strengths across seeds."""
    spec = settings.override("inference", draws=1000)
    results = Parallel(n_jobs=jobs)(
        delayed(one_trial)(r2, seed, spec) for r2 in LEVELS for seed in range(seeds)
    )
    trials = pd.DataFrame([row for rows in results for row in rows])
    return trials, summarise(trials, settings.inference["alpha"])


def empirical_r2(panel: pd.DataFrame) -> float:
    """Share of next month's SPY return explained by this month's."""
    market = backtest.Market.from_panel(panel, ["SPY"])
    forward = np.log1p(market.forward["SPY"])
    return float(forward.autocorr() ** 2)
