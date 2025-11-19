"""Configuration helpers for the ByteDance generation CLI."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

import typer

APP_NAME = "bytedance-seedance-cli"
CONFIG_DIR = Path(typer.get_app_dir(APP_NAME))
CONFIG_PATH = CONFIG_DIR / "config.json"


@dataclass
class ServiceConfig:
    """Stores configuration for the ByteDance APIs."""

    api_key: str = ""
    seedream_endpoint: str = ""
    seedance_pro_endpoint: str = ""
    seedance_fast_endpoint: str = ""
    seedance_lite_i2v_endpoint: str = ""

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "ServiceConfig":
        """Load configuration from disk, returning defaults if none exist."""

        if path.exists():
            raw = json.loads(path.read_text())
            return cls(**{**asdict(cls()), **raw})  # type: ignore[arg-type]
        return cls()

    def save(self, path: Path = CONFIG_PATH) -> None:
        """Persist the configuration to disk."""

        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(asdict(self), handle, indent=2)

    def as_dict(self) -> Dict[str, Any]:
        """Return the configuration as a plain dictionary."""

        return asdict(self)

    def require_api_key(self) -> str:
        """Return the API key, raising an error if it is missing."""

        if not self.api_key:
            raise MissingConfigurationError("API key is not configured. Run `python -m app.cli configure`.")
        return self.api_key

    def require_endpoint(self, field_name: str) -> str:
        """Return the configured endpoint for the requested field."""

        value = getattr(self, field_name, "")
        if not value:
            raise MissingConfigurationError(
                f"Endpoint '{field_name}' is missing. Run `python -m app.cli configure` to set it."
            )
        return value


class MissingConfigurationError(RuntimeError):
    """Raised when a required configuration value is missing."""


def reset_config(path: Path = CONFIG_PATH) -> None:
    """Remove the stored configuration file."""

    if path.exists():
        path.unlink()
