"""Performance through named market stress episodes."""

import numpy as np
import pandas as pd

from alphaaudit.audit.engine import Audit
from alphaaudit.core.config import Settings


def scorecard(audits: list[Audit], settings: Settings) -> pd.DataFrame:
    """Total return of each strategy and its control in every episode.

    Dates are decision dates, so a row covers the returns that follow them.
    """
    rows = []
    for name, (first, last) in settings.episodes.items():
        for audit in audits:
            own = audit.backtest["net"].loc[first:last]
            other = audit.control["net"].loc[first:last]
            if own.empty:
                continue
            rows.append(
                {
                    "episode": name,
                    "strategy": audit.name,
                    "return": float(np.prod(1 + own) - 1),
                    "control_return": float(np.prod(1 + other) - 1),
                }
            )
    return pd.DataFrame(rows)
