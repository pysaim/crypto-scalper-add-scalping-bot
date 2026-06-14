"""Load and validate configuration from config.yaml."""
from __future__ import annotations

import os
from typing import Any

import yaml


def load_config(path: str = "config.yaml") -> dict[str, Any]:
    """Read the YAML config file into a plain dict.

    Falls back to config.example.yaml so the bot can run out of the box.
    """
    if not os.path.exists(path) and os.path.exists("config.example.yaml"):
        path = "config.example.yaml"
    with open(path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    _validate(cfg)
    return cfg


def _validate(cfg: dict[str, Any]) -> None:
    """Basic sanity checks so misconfiguration fails fast and clearly."""
    uni = cfg["universe"]
    if uni["min_market_cap_usd"] >= uni["max_market_cap_usd"]:
        raise ValueError("universe.min_market_cap_usd must be < max_market_cap_usd")
    if uni["top_n"] < 1:
        raise ValueError("universe.top_n must be >= 1")
    if cfg["schedule"]["interval_seconds"] < 1:
        raise ValueError("schedule.interval_seconds must be >= 1")
    risk = cfg["risk"]
    for k in ("stop_loss_pct", "take_profit_pct"):
        if not 0 < risk[k] < 1:
            raise ValueError(f"risk.{k} must be between 0 and 1")
