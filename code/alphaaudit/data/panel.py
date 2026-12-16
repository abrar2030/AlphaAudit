"""Price download, caching and the validated daily panel."""

import logging
import time
from pathlib import Path

import pandas as pd

from alphaaudit.core.config import Settings

log = logging.getLogger(__name__)

SERIES = {"VIX": "^VIX", "RF": "^IRX"}
REQUIRED = ["SPY", "IEF", "VIX", "RF"]


def cache_path(raw: Path, ticker: str) -> Path:
    """Cache file of one ticker."""
    return raw / (ticker.replace("^", "").replace("-", "_") + ".csv")


def download(ticker: str, start: str, end: str | None, retries: int = 3) -> pd.Series:
    """Adjusted closes from Yahoo Finance with retries."""
    import yfinance as yf

    last: Exception | None = None
    for attempt in range(retries):
        try:
            history = yf.Ticker(ticker).history(
                start=start, end=end, auto_adjust=True, actions=False
            )
            if len(history):
                close = history["Close"]
                close.index = (
                    pd.DatetimeIndex(close.index).tz_localize(None).normalize()
                )
                return close[~close.index.duplicated(keep="last")].sort_index()
        except Exception as exc:
            last = exc
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"could not download {ticker} from Yahoo Finance: {last}")


def fetch(
    settings: Settings, raw: Path, refresh: bool = False, end: str | None = None
) -> pd.DataFrame:
    """Cached series for every asset, the VIX and the bill yield."""
    raw.mkdir(parents=True, exist_ok=True)
    tickers = {a: a for a in settings.data["assets"]} | SERIES
    out = {}
    for name, ticker in tickers.items():
        path = cache_path(raw, ticker)
        if refresh or not path.exists():
            series = download(ticker, settings.data["start"], end)
            series.rename(name).to_csv(path)
        out[name] = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    return pd.DataFrame(out)


def build_panel(raw: pd.DataFrame) -> pd.DataFrame:
    """Business day panel with the bill yield as a decimal."""
    index = pd.bdate_range(raw.index.min(), raw.index.max())
    panel = raw.sort_index().reindex(index).ffill(limit=5)
    panel["RF"] = panel["RF"] / 100.0
    panel = panel.dropna(subset=REQUIRED)
    validate(panel)
    return panel


def validate(panel: pd.DataFrame) -> None:
    """Raise on series that look corrupted."""
    moves = panel.drop(columns=["VIX", "RF"], errors="ignore").pct_change(
        fill_method=None
    )
    for name, move in moves.abs().max().items():
        limit = 0.8 if str(name).endswith("-USD") else 0.6
        if move > limit:
            raise ValueError(f"{name} has a daily move of {move:.0%}, check the data")
    if len(panel) < 756:
        raise ValueError("at least three years of daily data are needed")


def load_panel(
    settings: Settings, raw: Path, refresh: bool = False, end: str | None = None
) -> pd.DataFrame:
    """Download or read the cache and return the validated panel."""
    panel = build_panel(fetch(settings, raw, refresh, end))
    log.info("panel: %s to %s", panel.index[0].date(), panel.index[-1].date())
    return panel


def month_ends(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last trading day of each complete month."""
    index = pd.DatetimeIndex(index)
    last = pd.Series(index, index=index).groupby(index.to_period("M")).max()
    dates = pd.DatetimeIndex(last.values)
    if len(dates) and dates[-1] < dates[-1] + pd.offsets.BMonthEnd(0):
        dates = dates[:-1]
    return dates
