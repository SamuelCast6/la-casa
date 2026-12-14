"""Carga de la configuración (config.toml)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.toml"


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with path.open("rb") as f:
        return tomllib.load(f)
