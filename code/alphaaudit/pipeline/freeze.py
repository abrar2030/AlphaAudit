"""Freeze the method, then score only months that arrive afterwards."""

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

from alphaaudit.audit.engine import constant_mix
from alphaaudit.core import backtest
from alphaaudit.core.config import PACKAGE_DIR, Settings
from alphaaudit.core.strategies import BENCHMARKS, CANDIDATES
from alphaaudit.data.panel import month_ends
from alphaaudit.pipeline import study

METHOD = (
    "signals",
    "stats",
    "audit",
    "core/backtest.py",
    "core/metrics.py",
    "core/strategies.py",
    "data/panel.py",
)


def spec_hash(settings: Settings) -> str:
    """Digest of the specification file and the method's source code."""
    digest = hashlib.sha256(settings.path.read_bytes().replace(b"\r\n", b"\n"))
    for entry in METHOD:
        path = PACKAGE_DIR / entry
        for source in sorted(path.glob("*.py")) if path.is_dir() else [path]:
            code = source.read_bytes().replace(b"\r\n", b"\n")
            digest.update(source.name.encode() + code)
    return digest.hexdigest()


def freeze(panel: pd.DataFrame, settings: Settings, path: Path) -> dict[str, Any]:
    """Write the freeze record once; an existing record is never replaced."""
    if path.exists():
        return json.loads(path.read_text())
    record = {
        "frozen_on": date.today().isoformat(),
        "data_through": str(month_ends(panel.index)[-1].date()),
        "spec_hash": spec_hash(settings),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2))
    return record


def holdout(
    panel: pd.DataFrame, settings: Settings, path: Path
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Total returns of each strategy and its control after the freeze."""
    if not path.exists():
        raise FileNotFoundError("no freeze record, run the freeze command first")
    record = json.loads(path.read_text())
    market = study.evaluation_market(panel, settings)
    new = market.forward.index >= pd.Timestamp(record["data_through"])
    status = {
        **record,
        "spec_unchanged": spec_hash(settings) == record["spec_hash"],
        "new_months": int(new.sum()),
    }
    rows = []
    if new.any():
        named = {s.name: s for s in BENCHMARKS}
        cost = settings.portfolio["cost_bps"]
        for strategy in CANDIDATES:
            weights = backtest.align(strategy.build(panel, settings), market)
            control = (
                backtest.align(named[strategy.control].build(panel, settings), market)
                if strategy.control
                else constant_mix(weights[~new], market)
            )
            own = backtest.run(weights, market, cost)["net"][new]
            other = backtest.run(control, market, cost)["net"][new]
            rows.append(
                {
                    "strategy": strategy.name,
                    "return": float((1 + own).prod() - 1),
                    "control_return": float((1 + other).prod() - 1),
                    "months": int(new.sum()),
                }
            )
    return pd.DataFrame(rows), status
