"""Strategy 3: Bollinger Band mean-reversion.

Price at or below the lower band often signals an oversold snap-back (BUY).
This bot is long-only, so the upper band does not open a short; price near the
lower band gives a BUY bias and price in the upper half gives no long bias.
Effective on the volatile mid-cap coins this bot targets.
"""
from __future__ import annotations

import pandas as pd

from .base import Action, Signal, Strategy


class BollingerBreakout(Strategy):
    name = "bollinger_breakout"

    def generate(self, candles: pd.DataFrame) -> Signal:
        period = int(self.params.get("period", 20))
        num_std = float(self.params.get("num_std", 2.0))
        if len(candles) < period + 1:
            return Signal(Action.HOLD, 0.0, "not enough data for Bollinger")

        close = candles["close"]
        mid = close.rolling(period).mean()
        std = close.rolling(period).std()
        mid_v = mid.iloc[-1]
        lower = mid_v - num_std * std.iloc[-1]
        price = close.iloc[-1]
        lower_half = (mid_v - lower) or 1e-9

        # BUY bias grows as price approaches/breaches the lower band.
        if price <= mid_v:
            proximity = (mid_v - price) / lower_half  # 0 at mid, ~1 at lower band
            strength = min(max(proximity, 0.0), 1.0)
            if price < lower:
                return Signal(Action.BUY, 1.0,
                              f"price {price:.4f} below lower band {lower:.4f}")
            if strength >= 0.5:
                return Signal(Action.BUY, strength,
                              f"price {price:.4f} near lower band {lower:.4f}")
        return Signal(Action.HOLD, 0.0, "price in upper half of bands (no long bias)")
