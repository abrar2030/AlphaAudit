"""Run every built-in strategy and correct for having tried several."""

import json
import logging
from typing import Any

import numpy as np
import pandas as pd

from alphaaudit.audit.attribution import annualised, attribute
from alphaaudit.audit.dependence import leave_one_episode_out, worst_case
from alphaaudit.audit.engine import Audit, audit_weights
from alphaaudit.audit.episodes import scorecard
from alphaaudit.audit.leakage import truncation_test
from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.strategies import BENCHMARKS, CANDIDATES, Strategy
from alphaaudit.research import speccurve
from alphaaudit.research.frontier import skill_frontier
from alphaaudit.signals import returns, risk
from alphaaudit.stats.bootstrap import indices
from alphaaudit.stats.multiple import (
    deflated_sharpe,
    holm,
    overfitting_probability,
    spa_test,
)

log = logging.getLogger(__name__)


def evaluation_market(panel: pd.DataFrame, settings: Settings) -> backtest.Market:
    """Monthly returns from the evaluation start."""
    market = backtest.Market.from_panel(panel, settings.data["assets"])
    return market.between(settings.data["evaluation_start"])


def audit_strategy(
    strategy: Strategy,
    panel: pd.DataFrame,
    market: backtest.Market,
    settings: Settings,
    check_leakage: bool = True,
) -> tuple[Audit, pd.DataFrame]:
    """Build, audit and leak test one strategy."""
    weights = strategy.build(panel, settings)
    control = None
    if strategy.control is not None:
        named = {s.name: s for s in BENCHMARKS}[strategy.control]
        control = named.build(panel, settings)
    result = audit_weights(
        strategy.name, strategy.family, weights, market, settings, control
    )
    if check_leakage:
        result.leak = truncation_test(
            strategy.build, panel, settings, market.forward.index
        )
    return result, weights


def results_table(audits: list[Audit], settings: Settings) -> pd.DataFrame:
    """One row per candidate with its verdict."""
    cfg = settings.inference
    rows = []
    for a in audits:
        rows.append(
            {
                "strategy": a.name,
                "family": a.family,
                "sharpe": a.metrics["sharpe"],
                "control_sharpe": a.control_metrics["sharpe"],
                "max_drawdown": a.metrics["max_drawdown"],
                "control_drawdown": a.control_metrics["max_drawdown"],
                "ann_return": a.metrics["ann_return"],
                "control_return": a.control_metrics["ann_return"],
                "turnover": a.metrics["turnover"],
                "sharpe_diff": a.sharpe_test["diff"],
                "sharpe_low": a.sharpe_test["ci_low"],
                "sharpe_high": a.sharpe_test["ci_high"],
                "drawdown_saved": a.drawdown_test["diff"],
                "drawdown_low": a.drawdown_test["ci_low"],
                "drawdown_high": a.drawdown_test["ci_high"],
                "shift_percentile": (
                    a.timing["drawdown_percentile"] if a.timing else np.nan
                ),
                "p_value": a.primary_p,
                "adjusted_p": a.adjusted_p,
                "leak": a.leak,
                "verdict": a.verdict(cfg["alpha"], cfg["sharpe_tolerance"]),
            }
        )
    return pd.DataFrame(rows)


def run(panel: pd.DataFrame, settings: Settings) -> dict[str, Any]:
    """The full pre-registered study."""
    market = evaluation_market(panel, settings)
    audits, benchmarks, parts, removals = [], {}, [], []
    for strategy in CANDIDATES:
        log.info("auditing %s", strategy.name)
        result, weights = audit_strategy(strategy, panel, market, settings)
        audits.append(result)
        split = attribute(weights, market, settings.portfolio["cost_bps"])
        parts.append({"strategy": strategy.name, **annualised(split)})
        if result.uses_timing:
            removals += leave_one_episode_out(strategy.name, weights, market, settings)
    for bench in BENCHMARKS:
        weights = backtest.align(bench.build(panel, settings), market)
        benchmarks[bench.name] = backtest.run(
            weights, market, settings.portfolio["cost_bps"]
        )
    for audit, p in zip(audits, holm([a.primary_p for a in audits]), strict=True):
        audit.adjusted_p = p
    trials = [a.metrics["sharpe"] for a in audits]
    cfg = settings.inference
    differences = np.column_stack(
        [(a.backtest["net"] - a.control["net"]).to_numpy() for a in audits]
    )
    idx = indices(
        len(differences),
        cfg["draws"],
        cfg["block_months"],
        np.random.default_rng(cfg["seed"]),
    )
    excess = np.column_stack([a.backtest["excess"].to_numpy() for a in audits])
    forecasting = []
    for kind in ("ridge", "gbm"):
        stats = returns.skill(
            returns.forecast(panel, settings, kind),
            settings.data["evaluation_start"],
        )
        forecasting.append({"model": kind, **stats})
    table = results_table(audits, settings)
    table["deflated_sharpe"] = [
        deflated_sharpe(a.backtest["excess"].to_numpy(), trials) for a in audits
    ]
    log.info("running specification curve")
    curve, curve_summary = speccurve.run(panel, market, settings)
    log.info("running skill frontier")
    removed = pd.DataFrame(removals)
    return {
        "dependence": removed,
        "dependence_worst": worst_case(removed, cfg["alpha"] / len(audits)),
        "attribution": pd.DataFrame(parts),
        "episodes": scorecard(audits, settings),
        "frontier": skill_frontier(market, settings),
        "variants": curve,
        "variant_summary": curve_summary,
        "audits": audits,
        "benchmarks": benchmarks,
        "results": table,
        "forecast_skill": pd.DataFrame(forecasting),
        "volatility_skill": risk.qlike(
            panel, settings, settings.data["evaluation_start"]
        ),
        "summary": {
            "first_decision": str(market.forward.index[0].date()),
            "last_decision": str(market.forward.index[-1].date()),
            "months": len(market.forward),
            "strategies_tried": len(audits),
            "spa_p_value": spa_test(differences, idx),
            "overfitting_probability": overfitting_probability(
                excess, cfg["pbo_blocks"]
            ),
        },
    }


def save(results: dict[str, Any], out: Any) -> None:
    """Write tables, returns and the summary."""
    out.mkdir(parents=True, exist_ok=True)
    for key in (
        "results",
        "forecast_skill",
        "volatility_skill",
        "attribution",
        "dependence",
        "dependence_worst",
        "episodes",
        "frontier",
        "variants",
    ):
        results[key].to_csv(out / f"{key}.csv", index=False)
    pd.DataFrame(
        {a.name: a.backtest["net"] for a in results["audits"]}
        | {n: bt["net"] for n, bt in results["benchmarks"].items()}
    ).to_csv(out / "returns.csv")
    summary = {**results["summary"], "variants": results["variant_summary"]}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
