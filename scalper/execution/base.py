"""Broker interface. Swapping paper <-> live trading means swapping the broker."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Fill:
    """Result of an executed order."""

    symbol: str
    side: str            # "buy" or "sell"
    price: float         # effective price after fees/slippage
    quantity: float
    fee: float


class Broker(ABC):
    @abstractmethod
    def buy(self, symbol: str, price: float, usd_amount: float) -> Fill:
        ...

    @abstractmethod
    def sell(self, symbol: str, price: float, quantity: float) -> Fill:
        ...
