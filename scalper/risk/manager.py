"""Risk management: stop-loss, take-profit, and open-position limits."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskConfig:
    position_size_usd: float
    stop_loss_pct: float
    take_profit_pct: float
    max_open_positions: int


class RiskManager:
    def __init__(self, cfg: RiskConfig) -> None:
        self.cfg = cfg

    def can_open(self, open_count: int) -> bool:
        """Respect the maximum number of concurrent positions."""
        return open_count < self.cfg.max_open_positions

    def stop_loss_price(self, entry_price: float) -> float:
        return entry_price * (1 - self.cfg.stop_loss_pct)

    def take_profit_price(self, entry_price: float) -> float:
        return entry_price * (1 + self.cfg.take_profit_pct)

    def exit_reason(self, entry_price: float, current_price: float) -> str | None:
        """Return 'stop_loss' / 'take_profit' if a level is hit, else None."""
        if current_price <= self.stop_loss_price(entry_price):
            return "stop_loss"
        if current_price >= self.take_profit_price(entry_price):
            return "take_profit"
        return None
