"""Tracks cash, open positions, and realized profit/loss."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Position:
    symbol: str
    coin_id: str
    entry_price: float
    quantity: float
    strategy: str
    reason: str
    opened_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class Portfolio:
    def __init__(self, starting_cash_usd: float) -> None:
        self.cash = starting_cash_usd
        self.starting_cash = starting_cash_usd
        self.positions: dict[str, Position] = {}
        self.realized_pnl = 0.0
        self.closed_trades = 0
        self.wins = 0

    def open(self, pos: Position, cost: float) -> None:
        self.cash -= cost
        self.positions[pos.symbol] = pos

    def close(self, symbol: str, proceeds: float, pnl: float) -> None:
        self.cash += proceeds
        self.realized_pnl += pnl
        self.closed_trades += 1
        if pnl > 0:
            self.wins += 1
        self.positions.pop(symbol, None)

    @property
    def win_rate(self) -> float:
        return (self.wins / self.closed_trades * 100) if self.closed_trades else 0.0

    @property
    def open_count(self) -> int:
        return len(self.positions)
