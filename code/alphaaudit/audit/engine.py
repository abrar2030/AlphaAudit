"""The audit of one strategy against the right control."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from alphaaudit.core import backtest
from alphaaudit.core.config import Settings
from alphaaudit.core.metrics import max_drawdown, sharpe, summarise
from alphaaudit.stats.bootstrap import indices, paired_difference
from alphaaudit.stats.timing import circular_shift_test

LEAK_TOLERANCE = 1e-8


@dataclass
class Audit:
    """Everything measured about one strategy."""

    name: str
    family: str
    backtest: pd.DataFrame
    control: pd.DataFrame
    metrics: dict[str, float]
    control_metrics: dict[str, float]
    sharpe_test: dict[str, float]
    drawdown_test: dict[str, float]
    timing: dict[str, float] | None
    cost_sharpe: dict[int, float]
    leak: float | None = None
    adjusted_p: float = field(default=np.nan)

    @property
    def uses_timing(self) -> bool:
        """Whether the claim to test is exposure timing."""
        return self.timing is not None

    @property
    def effect(self) -> float:
        """Primary effect: drawdown saved for timing, else Sharpe gained."""
        key = self.drawdown_test if self.uses_timing else self.sharpe_test
        return key["diff"]

    @property
    def primary_p(self) -> float:
        """p-value of the primary effect."""
        if self.timing is not None:
            return self.timing["p_drawdown"]
        return self.sharpe_test["p_value"]

    def verdict(self, alpha: float, sharpe_tolerance: float) -> str:
        """Plain statement of what survived."""
        if self.leak is not None and self.leak > LEAK_TOLERANCE:
            return "rejected: uses future data"
        passed = self.effect > 0 and self.adjusted_p < alpha
        if self.uses_timing:
            if passed and self.sharpe_test["diff"] > -sharpe_tolerance:
                return "protects beyond holding less"
            if self.effect > 0:
                return "shallower drawdown, could be luck"
            return "no better than holding less"
        if passed:
            return "beats its control"
        if self.effect > 0:
            return "ahead of control, could be luck"
        return "no better than control"


def constant_mix(weights: pd.DataFrame, market: backtest.Market) -> pd.DataFrame:
    """Hold the strategy's average weights at every date."""
    mean = weights.mean()
    exposure = mean.sum()
    out = pd.DataFrame(
        np.tile(mean.to_numpy(), (len(market.forward), 1)),
        index=market.forward.index,
        columns=mean.index,
    )
    out = out.where(market.forward[mean.index].notna(), 0.0)
    total = out.sum(axis=1).replace(0, np.nan)
    return out.mul(exposure / total, axis=0).fillna(0.0)


def audit_weights(
    name: str,
    family: str,
    weights: pd.DataFrame,
    market: backtest.Market,
    settings: Settings,
    control_weights: pd.DataFrame | None = None,
) -> Audit:
    """Measure a weight path against a control."""
    cfg, cost = settings.inference, settings.portfolio["cost_bps"]
    held = backtest.align(weights, market)
    control = (
        constant_mix(held, market)
        if control_weights is None
        else backtest.align(control_weights, market)
    )
    bt = backtest.run(held, market, cost)
    ct = backtest.run(control, market, cost)
    idx = indices(
        len(bt), cfg["draws"], cfg["block_months"], np.random.default_rng(cfg["seed"])
    )
    exposure = held.sum(axis=1)
    timing = None
    if control_weights is None and exposure.std() > 1e-6:
        composition = held.div(exposure.replace(0, np.nan), axis=0)
        composition = composition.fillna(composition.mean())
        timing = circular_shift_test(
            composition, exposure, market, cost, cfg["min_shift_months"]
        )
    return Audit(
        name=name,
        family=family,
        backtest=bt,
        control=ct,
        metrics=summarise(bt),
        control_metrics=summarise(ct),
        sharpe_test=paired_difference(
            bt["excess"].to_numpy(), ct["excess"].to_numpy(), sharpe, idx
        ),
        drawdown_test=paired_difference(
            bt["net"].to_numpy(), ct["net"].to_numpy(), max_drawdown, idx
        ),
        timing=timing,
        cost_sharpe={
            c: summarise(backtest.run(held, market, c))["sharpe"]
            for c in settings.portfolio["cost_grid"]
        },
    )
