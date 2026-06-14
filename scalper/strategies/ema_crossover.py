"""Strategy 1: EMA crossover / trend bias (trend-following).

Classic scalping signal. When the fast EMA is above the slow EMA the short-term
trend is up (BUY bias); when below, the trend is down (no long bias).

Unlike a pure crossover trigger (which only fires on a single candle and so
rarely lines up across coins), this emits a CONTINUOUS bias: as long as the
fast EMA stays above the slow EMA we keep a mild-to-strong BUY bias scaled by
their separation. A fresh crossover is treated as the strongest signal. This
makes the bot actually trade on coarse (~30-min) free-tier candles.
"""
from __future__ import annotations

import pandas as pd

from .base import Action, Signal, Strategy


class EmaCrossover(Strategy):
    name = "ema_crossover"

    def generate(self, candles: pd.DataFrame) -> Signal:
        fast_p = int(self.params.get("fast_period", 9))
        slow_p = int(self.params.get("slow_period", 21))
        if len(candles) < slow_p + 2:
            return Signal(Action.HOLD, 0.0, "not enough data for EMA")

        close = candles["close"]
        fast = close.ewm(span=fast_p, adjust=False).mean()
        slow = close.ewm(span=slow_p, adjust=False).mean()

        prev_diff = fast.iloc[-2] - slow.iloc[-2]
        curr_diff = fast.iloc[-1] - slow.iloc[-1]
        # Separation as a fraction of price, scaled into a 0..1 strength.
        separation = abs(curr_diff) / close.iloc[-1] * 50
        strength = min(separation, 1.0)
        just_crossed_up = prev_diff <= 0 < curr_diff

        if curr_diff > 0:
            # Ongoing uptrend: continuous BUY bias; boost on a fresh crossover.
            if just_crossed_up:
                return Signal(Action.BUY, 1.0, f"EMA{fast_p} crossed above EMA{slow_p}")
            return Signal(Action.BUY, max(strength, 0.3),
                          f"EMA{fast_p} above EMA{slow_p} (uptrend)")
        return Signal(Action.HOLD, 0.0, f"EMA{fast_p} below EMA{slow_p} (no long bias)")
