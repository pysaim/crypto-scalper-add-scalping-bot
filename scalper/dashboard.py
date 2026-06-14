"""Terminal dashboard: open positions, recent trades, and performance."""
from __future__ import annotations

from collections import deque
from typing import Any

from rich.console import Console
from rich.table import Table

from .portfolio import Portfolio


class Dashboard:
    def __init__(self, max_recent: int = 10) -> None:
        self.console = Console()
        self.recent: deque[dict[str, Any]] = deque(maxlen=max_recent)

    def record_trade(self, trade: dict[str, Any]) -> None:
        self.recent.appendleft(trade)

    def render(self, portfolio: Portfolio, prices: dict[str, float]) -> None:
        self.console.clear()
        self.console.rule("[bold cyan]Crypto Scalping Paper Bot")

        # --- Performance summary ---
        equity = portfolio.cash + sum(
            prices.get(p.symbol, p.entry_price) * p.quantity
            for p in portfolio.positions.values()
        )
        total_pnl = equity - portfolio.starting_cash
        summary = Table.grid(padding=(0, 2))
        summary.add_row("Cash", f"${portfolio.cash:,.2f}")
        summary.add_row("Equity", f"${equity:,.2f}")
        summary.add_row("Realized P&L", f"${portfolio.realized_pnl:,.2f}")
        summary.add_row("Total P&L", f"${total_pnl:,.2f}")
        summary.add_row("Closed trades", str(portfolio.closed_trades))
        summary.add_row("Win rate", f"{portfolio.win_rate:.1f}%")
        self.console.print(summary)

        # --- Open positions ---
        pos_table = Table(title="Open Positions", expand=True)
        for col in ("Coin", "Entry", "Current", "Qty", "Unrealized P&L", "Strategy"):
            pos_table.add_column(col)
        for p in portfolio.positions.values():
            cur = prices.get(p.symbol, p.entry_price)
            upnl = (cur - p.entry_price) * p.quantity
            color = "green" if upnl >= 0 else "red"
            pos_table.add_row(
                p.symbol, f"{p.entry_price:.4f}", f"{cur:.4f}",
                f"{p.quantity:.4f}", f"[{color}]{upnl:+.2f}[/{color}]", p.strategy,
            )
        self.console.print(pos_table)

        # --- Recent trades ---
        trade_table = Table(title="Recent Trades", expand=True)
        for col in ("Time", "Coin", "Strategy", "P&L $", "P&L %", "Reason"):
            trade_table.add_column(col)
        for t in self.recent:
            pnl = float(t.get("pnl_usd", 0) or 0)
            color = "green" if pnl >= 0 else "red"
            trade_table.add_row(
                str(t.get("timestamp", ""))[:19], t.get("coin", ""),
                t.get("strategy", ""), f"[{color}]{pnl:+.2f}[/{color}]",
                f"{t.get('pnl_pct', 0):+.2f}%", str(t.get("reason", ""))[:50],
            )
        self.console.print(trade_table)
