"""Every reasonable variant of each rule, not only the pre-registered one."""

from functools import partial
from typing import Any

import numpy as np
import pandas as pd

from alphaaudit.audit.engine import constant_mix
from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.metrics import max_drawdown, sharpe
from alphaaudit.core.strategies import overlay, volatility_target
from alphaaudit.stats.bootstrap import indices
from alphaaudit.stats.multiple import overfitting_probability, spa_test

OVERLAY_KNOBS = {
    "hmm": ("refit_days",),
    "jump": ("jump_penalty",),
    "trend": ("trend_months",),
    "volrule": ("vol_quantile",),
}
TARGET_KNOBS = {"trailing": ("trailing_days",), "ewma": ("ewma_lambda",), "har": ()}


def variants(panel: pd.DataFrame, settings: Settings) -> list[tuple[str, str, Any]]:
    """Name, rule and weights of every variant."""
    out = []
    grid = settings.variants
    for rule, (knob,) in OVERLAY_KNOBS.items():
        for value in grid[knob]:
            spec = settings.override("regimes", **{knob: value})
            flags_at_zero = overlay(
                panel, spec.override("portfolio", stressed_exposure=0.0), rule
            )
            full = pd.Series(settings.portfolio["base"])
            invested = flags_at_zero.sum(axis=1) / full.sum()
            for level in grid["stressed_exposure"]:
                scale = level + (1.0 - level) * invested
                weights = pd.DataFrame(np.outer(scale, full), scale.index, full.index)
                out.append((f"{rule} {knob}={value} cut={level}", rule, weights))
    for model, knobs in TARGET_KNOBS.items():
        build = partial(volatility_target, model=model)
        if not knobs:
            out.append((model, model, build(panel, settings)))
            continue
        for value in grid[knobs[0]]:
            spec = settings.override("risk", **{knobs[0]: value})
            out.append((f"{model} {knobs[0]}={value}", model, build(panel, spec)))
    return out


def run(
    panel: pd.DataFrame, market: backtest.Market, settings: Settings
) -> tuple[pd.DataFrame, dict[str, float]]:
    """Effects of all variants against matched controls."""
    cost = settings.portfolio["cost_bps"]
    rows, differences, excess = [], [], []
    for name, rule, weights in variants(panel, settings):
        held = backtest.align(weights, market)
        own = backtest.run(held, market, cost)
        other = backtest.run(constant_mix(held, market), market, cost)
        rows.append(
            {
                "variant": name,
                "rule": rule,
                "drawdown_saved": float(
                    max_drawdown(own["net"].to_numpy())
                    - max_drawdown(other["net"].to_numpy())
                ),
                "sharpe_diff": float(
                    sharpe(own["excess"].to_numpy())
                    - sharpe(other["excess"].to_numpy())
                ),
            }
        )
        differences.append((own["net"] - other["net"]).to_numpy())
        excess.append(own["excess"].to_numpy())
    table = pd.DataFrame(rows)
    stacked = np.column_stack(differences)
    cfg = settings.inference
    idx = indices(
        len(stacked),
        cfg["draws"],
        cfg["block_months"],
        np.random.default_rng(cfg["seed"]),
    )
    summary = {
        "variants": len(table),
        "share_saving_drawdown": float((table["drawdown_saved"] > 0).mean()),
        "share_adding_sharpe": float((table["sharpe_diff"] > 0).mean()),
        "spa_p_value": spa_test(stacked, idx),
        "overfitting_probability": overfitting_probability(
            np.column_stack(excess), cfg["pbo_blocks"]
        ),
    }
    return table, summary
