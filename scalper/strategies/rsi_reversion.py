"""Strategy 2: RSI mean-reversion.

When RSI drops into oversold territory the asset is statistically likely to
bounce (BUY). This bot is long-only, so the overbought side does not open a
short; instead, lower RSI simply means a stronger BUY bias and a neutral/high
RSI means no long bias. A staple of short-term mean-reversion scalping.
"""
from __future__ import annotations

import pandas as pd

from .base import Action, Signal, Strategy


class RsiReversion(Strategy):
    name = "rsi_reversion"

    def generate(self, candles: pd.DataFrame) -> Signal:
        period = int(self.params.get("period", 14))
        oversold = float(self.params.get("oversold", 35))
        if len(candles) < period + 2:
            return Signal(Action.HOLD, 0.0, "not enough data for RSI")

        delta = candles["close"].diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / loss.replace(0, 1e-9)
        rsi = 100 - (100 / (1 + rs))
        latest = rsi.iloc[-1]

        if latest <= oversold:
            # The deeper below the oversold line, the stronger the BUY bias.
            strength = min((oversold - latest) / oversold, 1.0)
            return Signal(Action.BUY, max(strength, 0.3),
                          f"RSI {latest:.1f} oversold (<= {oversold})")
        return Signal(Action.HOLD, 0.0, f"RSI {latest:.1f} not oversold")
