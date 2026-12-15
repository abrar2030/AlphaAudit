import sys
import types

import pandas as pd
import pytest
from alphaaudit.data import panel as data


def _frame(days: int = 900, jump: float = 1.0) -> pd.DataFrame:
    index = pd.bdate_range("2015-01-01", periods=days)
    frame = pd.DataFrame(
        {"SPY": 100.0, "IEF": 100.0, "VIX": 20.0, "RF": 2.0}, index=index
    )
    frame.iloc[days // 2, 0] = 100.0 * jump
    return frame


def test_validate_rejects_corrupted_prices():
    with pytest.raises(ValueError, match="daily move"):
        data.validate(data.build_panel(_frame(jump=5.0)))


def test_validate_rejects_short_history():
    with pytest.raises(ValueError, match="three years"):
        data.build_panel(_frame(days=300))


def test_bill_yield_becomes_a_decimal():
    assert data.build_panel(_frame())["RF"].iloc[0] == pytest.approx(0.02)


def test_download_retries_then_succeeds(monkeypatch):
    calls = {"n": 0}

    class Ticker:
        def __init__(self, ticker):
            self.ticker = ticker

        def history(self, **_):
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("temporary")
            index = pd.date_range("2020-01-01", periods=3, tz="UTC")
            return pd.DataFrame({"Close": [1.0, 2.0, 3.0]}, index=index)

    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=Ticker))
    monkeypatch.setattr(data.time, "sleep", lambda _: None)
    series = data.download("SPY", "2020-01-01", None)
    assert calls["n"] == 3
    assert series.index.tz is None and len(series) == 3


def test_download_gives_up_with_a_clear_message(monkeypatch):
    class Ticker:
        def __init__(self, ticker):
            pass

        def history(self, **_):
            raise RuntimeError("blocked")

    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=Ticker))
    monkeypatch.setattr(data.time, "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="could not download SPY"):
        data.download("SPY", "2020-01-01", None, retries=2)


def test_cache_names_are_filesystem_safe(tmp_path):
    assert data.cache_path(tmp_path, "BTC-USD").name == "BTC_USD.csv"
    assert data.cache_path(tmp_path, "^VIX").name == "VIX.csv"
