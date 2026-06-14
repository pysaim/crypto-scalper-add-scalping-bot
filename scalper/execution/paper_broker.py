"""Paper (simulated) broker. Default execution engine.

Applies a configurable fee and slippage so simulated fills are pessimistic and
closer to real-world behaviour than a naive mid-price fill.
"""
from __future__ import annotations

from .base import Broker, Fill


class PaperBroker(Broker):
    def __init__(self, fee_pct: float, slippage_pct: float) -> None:
        self.fee_pct = fee_pct
        self.slippage_pct = slippage_pct

    def buy(self, symbol: str, price: float, usd_amount: float) -> Fill:
        # Buys fill slightly worse (higher) than quoted.
        eff_price = price * (1 + self.slippage_pct)
        quantity = usd_amount / eff_price
        fee = usd_amount * self.fee_pct
        return Fill(symbol, "buy", eff_price, quantity, fee)

    def sell(self, symbol: str, price: float, quantity: float) -> Fill:
        # Sells fill slightly worse (lower) than quoted.
        eff_price = price * (1 - self.slippage_pct)
        proceeds = eff_price * quantity
        fee = proceeds * self.fee_pct
        return Fill(symbol, "sell", eff_price, quantity, fee)
