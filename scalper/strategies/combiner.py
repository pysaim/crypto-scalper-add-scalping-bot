"""Combine multiple strategy signals into one LONG-ONLY entry decision.

This bot only opens long positions and exits them via stop-loss / take-profit
(see RiskManager). It never opens shorts, so the combiner only ever produces
BUY or HOLD: each enabled strategy contributes a weighted BUY bias, and a
position opens only when the summed score clears `min_score_to_enter`. This
keeps the bot from acting on a single weak indicator.
"""
from __future__ import annotations

from dataclasses import dataclass

from .base import Action, Signal


@dataclass
class CombinedDecision:
    action: Action
    score: float
    reason: str         # concatenated reasons from contributing strategies


class SignalCombiner:
    def __init__(self, weights: dict[str, float], min_score_to_enter: float) -> None:
        self.weights = weights
        self.min_score = min_score_to_enter

    def combine(self, signals: dict[str, Signal]) -> CombinedDecision:
        buy_score = 0.0
        reasons: list[str] = []
        for name, sig in signals.items():
            # Long-only: only BUY bias counts toward an entry.
            if sig.action is Action.BUY:
                buy_score += self.weights.get(name, 1.0) * sig.strength
                reasons.append(f"{name}: {sig.reason}")

        if buy_score >= self.min_score:
            return CombinedDecision(Action.BUY, buy_score, "; ".join(reasons))
        return CombinedDecision(Action.HOLD, buy_score, "below entry threshold")
