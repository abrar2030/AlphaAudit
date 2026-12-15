import pytest
from alphaaudit.core.config import load_settings
from alphaaudit.data.synthetic import planted_panel

ASSETS = ["SPY", "IEF", "GLD", "TLT"]


@pytest.fixture(scope="session")
def settings():
    spec = load_settings().override(
        "data", assets=ASSETS, evaluation_start="2010-01-01"
    )
    return spec.override("inference", draws=200)


@pytest.fixture(scope="session")
def panel():
    return planted_panel(ASSETS, start="2004-01-01", end="2017-12-29", seed=1)
