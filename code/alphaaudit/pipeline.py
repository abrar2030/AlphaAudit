"""Stage registry and command line logic."""

import argparse
import logging
import time
from importlib import import_module
from typing import Any

from alphaaudit import config, logs

log = logging.getLogger(__name__)

STAGE_MODULES = {
    "data": "alphaaudit.data.loader",
    "regimes": "alphaaudit.models.regime_detection",
    "features": "alphaaudit.features.build_features",
    "forecast": "alphaaudit.models.forecasting",
    "diagnostics": "alphaaudit.models.diagnostics",
    "shap": "alphaaudit.models.shap_analysis",
    "portfolio": "alphaaudit.backtest.engine",
    "controls": "alphaaudit.backtest.controls",
    "sensitivity": "alphaaudit.backtest.sensitivity",
    "windows": "alphaaudit.backtest.windows",
    "holdout": "alphaaudit.backtest.holdout",
    "figures": "alphaaudit.reporting.figures",
    "report": "alphaaudit.reporting.report",
    "deck": "alphaaudit.reporting.deck",
    "notebooks": "alphaaudit.reporting.notebooks",
}
STAGES = list(STAGE_MODULES)


def run_stage(
    name: str,
    paths: config.Paths = config.PATHS,
    refresh: bool = False,
    assets: list[str] | None = None,
    n_jobs: int = -1,
) -> Any:
    """Run one stage by name."""
    if name not in STAGE_MODULES:
        raise ValueError(f"unknown stage {name}")
    module = import_module(STAGE_MODULES[name])
    if name == "data":
        return module.run(paths, refresh)
    if name in ("forecast", "diagnostics"):
        return module.run(paths, assets, n_jobs)
    return module.run(paths)


def build_parser() -> argparse.ArgumentParser:
    """Command line parser."""
    parser = argparse.ArgumentParser(
        prog="run.py",
        description="AlphaAudit: testing Regime-Aware ML Allocation Against Simple Benchmarks pipeline",
    )
    parser.add_argument("stage", choices=STAGES + ["all"])
    parser.add_argument(
        "--refresh", action="store_true", help="re-download prices from Yahoo Finance"
    )
    parser.add_argument(
        "--assets", nargs="*", help="restrict forecasting to these tickers"
    )
    parser.add_argument(
        "--jobs", type=int, default=-1, help="parallel workers for forecasting"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="logging verbosity",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Command line entry point."""
    args = build_parser().parse_args(argv)
    logs.configure(args.log_level)
    config.PATHS.ensure()
    for stage in STAGES if args.stage == "all" else [args.stage]:
        t0 = time.time()
        run_stage(stage, config.PATHS, args.refresh, args.assets, args.jobs)
        log.info("stage %s finished in %.1fs", stage, time.time() - t0)
