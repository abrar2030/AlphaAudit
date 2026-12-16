"""Command line interface."""

import argparse
import importlib
import json
import logging
import sys
from pathlib import Path

import pandas as pd

from alphaaudit.audit.engine import Audit, audit_weights
from alphaaudit.audit.leakage import truncation_test
from alphaaudit.core import backtest
from alphaaudit.core.config import DEFAULT_SPEC, Settings, load_settings
from alphaaudit.data.panel import load_panel
from alphaaudit.pipeline import freeze, report, study
from alphaaudit.research import histories, power

log = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Argument parser."""
    parser = argparse.ArgumentParser(
        prog="alphaaudit",
        description="Test whether a strategy does more than hold less risk.",
    )
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--raw", type=Path, default=Path("data") / "raw")
    parser.add_argument("--out", type=Path, default=Path("results"))
    commands = parser.add_subparsers(dest="command", required=True)
    data = commands.add_parser("data", help="download or check the price cache")
    data.add_argument("--refresh", action="store_true")
    data.add_argument("--end", help="exclusive end date of the download")
    commands.add_parser("study", help="audit every built-in strategy")
    own = commands.add_parser("audit", help="audit your own strategy")
    source = own.add_mutually_exclusive_group(required=True)
    source.add_argument("--weights", type=Path, help="CSV of date and asset weights")
    source.add_argument("--strategy", help="module:function(panel, settings)")
    own.add_argument(
        "--trials", type=int, default=1, help="variants you tried, for correction"
    )
    sim = commands.add_parser("power", help="planted signal detection study")
    sim.add_argument("--seeds", type=int, default=20)
    sim.add_argument("--jobs", type=int, default=-1)
    alt = commands.add_parser("histories", help="rerun rules on alternate histories")
    alt.add_argument("--count", type=int, default=50)
    alt.add_argument("--jobs", type=int, default=-1)
    commands.add_parser("freeze", help="record the method before new data arrive")
    commands.add_parser("holdout", help="score months that arrived after the freeze")
    return parser


def describe(audit: Audit, settings: Settings) -> str:
    """Printable summary of one audit."""
    cfg = settings.inference
    lines = [
        f"{audit.name}: {audit.verdict(cfg['alpha'], cfg['sharpe_tolerance'])}",
        f"  months               {audit.metrics['months']:.0f}",
        f"  Sharpe               {audit.metrics['sharpe']:.2f} "
        f"(control {audit.control_metrics['sharpe']:.2f})",
        f"  max drawdown         {audit.metrics['max_drawdown']:.1%} "
        f"(control {audit.control_metrics['max_drawdown']:.1%})",
        f"  annual return        {audit.metrics['ann_return']:.1%} "
        f"(control {audit.control_metrics['ann_return']:.1%})",
        f"  adjusted p-value     {audit.adjusted_p:.3f}",
        "  Sharpe by cost (bps) "
        + ", ".join(f"{k}: {v:.2f}" for k, v in audit.cost_sharpe.items()),
        "  look-ahead           "
        + ("not testable from weights" if audit.leak is None else f"{audit.leak:.1e}"),
    ]
    return "\n".join(lines)


def audit_own(args: argparse.Namespace, settings: Settings, panel: pd.DataFrame) -> str:
    """Audit a weight file or a strategy function supplied by the user."""
    market = study.evaluation_market(panel, settings)
    build = None
    if args.weights:
        weights = pd.read_csv(args.weights, index_col=0, parse_dates=True)
        market = market.between(weights.index.min())
        market = backtest.Market(
            market.forward[market.forward.index <= weights.index.max()],
            market.cash[market.cash.index <= weights.index.max()],
        )
        name = args.weights.stem
    else:
        module, _, function = args.strategy.partition(":")
        sys.path.insert(0, str(Path.cwd()))
        build = getattr(importlib.import_module(module), function)
        weights, name = build(panel, settings), function
    result = audit_weights(name, "external", weights, market, settings)
    if build is not None:
        result.leak = truncation_test(build, panel, settings, market.forward.index)
    result.adjusted_p = min(1.0, result.primary_p * max(1, args.trials))
    args.out.mkdir(parents=True, exist_ok=True)
    result.backtest.to_csv(args.out / f"audit_{name}.csv")
    return describe(result, settings)


def main(argv: list[str] | None = None) -> None:
    """Entry point."""
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    settings = load_settings(args.spec)
    if args.command == "power":
        trials, table = power.run(settings, args.seeds, args.jobs)
        args.out.mkdir(parents=True, exist_ok=True)
        trials.to_csv(args.out / "power_trials.csv", index=False)
        table.to_csv(args.out / "power.csv", index=False)
        print(table.to_string(index=False))
        return
    refresh = args.command == "data" and args.refresh
    end = args.end if args.command == "data" else None
    panel = load_panel(settings, args.raw, refresh, end)
    record = args.out / "freeze.json"
    if args.command == "data":
        print(f"{panel.index[0].date()} to {panel.index[-1].date()}")
    elif args.command == "study":
        results = study.run(panel, settings)
        study.save(results, args.out)
        extra = {
            name: (
                pd.read_csv(args.out / f"{name}.csv")
                if (args.out / f"{name}.csv").exists()
                else None
            )
            for name in ("power", "histories")
        }
        print(f"report: {report.write(results, args.out, **extra)}")
    elif args.command == "histories":
        trials, table = histories.run(panel, settings, args.count, args.jobs)
        args.out.mkdir(parents=True, exist_ok=True)
        trials.to_csv(args.out / "histories_trials.csv", index=False)
        table.to_csv(args.out / "histories.csv", index=False)
        print(table.to_string(index=False))
    elif args.command == "audit":
        print(audit_own(args, settings, panel))
    elif args.command == "freeze":
        print(json.dumps(freeze.freeze(panel, settings, record), indent=2))
    else:
        table, status = freeze.holdout(panel, settings, record)
        print(json.dumps(status, indent=2))
        if len(table):
            table.to_csv(args.out / "holdout.csv", index=False)
            print(table.to_string(index=False))
