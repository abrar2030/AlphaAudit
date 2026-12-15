"""Study specification loaded from a TOML file."""

import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

PACKAGE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_SPEC = PACKAGE_DIR / "configs" / "study.toml"


@dataclass(frozen=True)
class Settings:
    """Parsed specification with section access."""

    data: dict[str, Any]
    portfolio: dict[str, Any]
    regimes: dict[str, Any]
    risk: dict[str, Any]
    forecasting: dict[str, Any]
    inference: dict[str, Any]
    frontier: dict[str, Any]
    variants: dict[str, Any]
    episodes: dict[str, Any]
    path: Path = field(default=DEFAULT_SPEC)

    def override(self, section: str, **values: Any) -> "Settings":
        """Copy with some values of one section replaced."""
        changes: dict[str, Any] = {section: {**getattr(self, section), **values}}
        return replace(self, **changes)


def load_settings(path: Path = DEFAULT_SPEC) -> Settings:
    """Read a specification file."""
    with path.open("rb") as handle:
        return Settings(**tomllib.load(handle), path=path)
