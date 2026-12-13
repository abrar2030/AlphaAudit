"""Constant exposure controls for the regime overlays."""

import logging

import numpy as np
import pandas as pd

from alphaaudit import config
from alphaaudit.backtest import strategies as st
from alphaaudit.backtest.engine import monthly_data, performance, portfolio_returns
from alphaaudit.backtest.stats import paired_sharpe_test
from alphaaudit.data.store import load_features, load_panel
from alphaaudit.models.black_litterman import build_universe
from alphaaudit.models.forecasting import load_forecasts

log = logging.getLogger(__name__)

CONTROLS = (
    ("Regime_60_40", "Constant_60_40", st.static_60_40),
    ("Regime_Market", "Constant_Market", st.market_reference),
)


def constant_exposure(weights: pd.DataFrame, scale: float) -> pd.DataFrame:
    """Hold a fixed fraction of the risky weights and the rest in cash."""
    out = weights.copy()
    risky = [c for c in out.columns if c != "CASH"]
    out[risky] = out[risky] * scale
    out["CASH"] = 1.0 - out[risky].sum(axis=1)
    return out


def exposure_controls(
    universe: dict[pd.Timestamp, list[str]],
    log_rets: pd.DataFrame,
    rf: pd.Series,
    regime: pd.Series,
) -> pd.DataFrame:
    """Compare each overlay with a constant mix of equal average exposure."""
    simple = np.expm1(log_rets)
    rows = []
    for overlay_name, control_name, base_rule in CONTROLS:
        base = base_rule(universe)
        overlay = st.regime_overlay(base, regime)
        timed = portfolio_returns(overlay, simple, rf)
        cash = float(overlay.loc[timed.index, "CASH"].mean())
        control = portfolio_returns(constant_exposure(base, 1.0 - cash), simple, rf)
        test = paired_sharpe_test(
            timed["net"] - timed["rf"], control["net"] - control["rf"]
        )
        for name, bt, avg_cash in (
            (overlay_name, timed, cash),
            (control_name, control, cash),
        ):
            metrics = performance(bt)
            rows.append(
                {
                    "Strategy": name,
                    "AvgCash": avg_cash,
                    **{
                        k: metrics[k]
                        for k in ("AnnReturn", "AnnVol", "Sharpe", "MaxDrawdown")
                    },
                    "SharpeDiffVsControl": (
                        test["diff"] if name == overlay_name else np.nan
                    ),
                    "p_value": test["p_value"] if name == overlay_name else np.nan,
                }
            )
    return pd.DataFrame(rows)


def run(paths: config.Paths = config.PATHS) -> pd.DataFrame:
    """Controls stage."""
    _, log_rets, rf = monthly_data(load_panel(paths))
    universe = build_universe(load_forecasts(paths), log_rets)
    table = exposure_controls(universe, log_rets, rf, load_features(paths)["regime"])
    table.to_csv(paths.tables / "exposure_control.csv", index=False)
    log.info("exposure controls written")
    return table
