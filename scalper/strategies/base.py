"""Strategy interface and the Signal type shared by all strategies."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Action(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class Signal:
    """One strategy's opinion for one coin on one cycle."""

    action: Action
    strength: float          # 0..1 confidence used for weighting
    reason: str              # human-readable explanation, logged with trades


class Strategy(ABC):
    """Base class. A strategy turns a candle DataFrame into a Signal."""

    name: str = "base"

    def __init__(self, **params) -> None:
        self.params = params

    @abstractmethod
    def generate(self, candles: pd.DataFrame) -> Signal:
        """Return a Signal given recent OHLC candles (oldest first)."""
        raise NotImplementedError
