"""HTML dashboard: writes a self-contained dashboard.html every cycle.

The page auto-refreshes in the browser (meta refresh) so you can simply open
`dashboard.html` and watch it update. No web server required; everything is
inlined into one static file the bot rewrites each cycle.
"""
from __future__ import annotations

import html
from collections import deque
from datetime import datetime, timezone
from typing import Any

from .portfolio import Portfolio


class HtmlDashboard:
    def __init__(self, output_path: str = "dashboard.html",
                 refresh_seconds: int = 30, max_recent: int = 20) -> None:
        self.output_path = output_path
        self.refresh_seconds = refresh_seconds
        self.recent: deque[dict[str, Any]] = deque(maxlen=max_recent)

    def record_trade(self, trade: dict[str, Any]) -> None:
        """Keep the most recent closed trades for the table."""
        self.recent.appendleft(trade)

    def render(self, portfolio: Portfolio, prices: dict[str, float]) -> None:
        """Write the current state to a static HTML file."""
        equity = portfolio.cash + sum(
            prices.get(p.symbol, p.entry_price) * p.quantity
            for p in portfolio.positions.values()
        )
        total_pnl = equity - portfolio.starting_cash
        page = self._build_page(portfolio, prices, equity, total_pnl)
        # Write atomically-ish: full overwrite each cycle.
        with open(self.output_path, "w", encoding="utf-8") as fh:
            fh.write(page)

    # ----- internal helpers ------------------------------------------------
    def _build_page(self, portfolio: Portfolio, prices: dict[str, float],
                    equity: float, total_pnl: float) -> str:
        updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        pnl_class = "pos" if total_pnl >= 0 else "neg"
        cards = f"""
        <div class="cards">
          <div class="card"><span>Cash</span><b>${portfolio.cash:,.2f}</b></div>
          <div class="card"><span>Equity</span><b>${equity:,.2f}</b></div>
          <div class="card"><span>Realized P&amp;L</span><b>${portfolio.realized_pnl:,.2f}</b></div>
          <div class="card"><span>Total P&amp;L</span><b class="{pnl_class}">${total_pnl:,.2f}</b></div>
          <div class="card"><span>Closed trades</span><b>{portfolio.closed_trades}</b></div>
          <div class="card"><span>Win rate</span><b>{portfolio.win_rate:.1f}%</b></div>
        </div>"""
        return (
            "<!doctype html><html lang=\"en\"><head>"
            "<meta charset=\"utf-8\">"
            f"<meta http-equiv=\"refresh\" content=\"{self.refresh_seconds}\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Crypto Scalping Paper Bot</title>"
            f"<style>{self._css()}</style></head><body>"
            "<h1>Crypto Scalping Paper Bot</h1>"
            f"<p class=\"updated\">Last updated: {updated} "
            f"&middot; auto-refresh every {self.refresh_seconds}s</p>"
            f"{cards}"
            "<h2>Open Positions</h2>"
            f"{self._positions_table(portfolio, prices)}"
            "<h2>Recent Trades</h2>"
            f"{self._trades_table()}"
            "<p class=\"disclaimer\">Paper trading (simulated). Not financial advice.</p>"
            "</body></html>"
        )

    def _positions_table(self, portfolio: Portfolio,
                         prices: dict[str, float]) -> str:
        if not portfolio.positions:
            return "<p class=\"empty\">No open positions.</p>"
        rows = []
        for p in portfolio.positions.values():
            cur = prices.get(p.symbol, p.entry_price)
            upnl = (cur - p.entry_price) * p.quantity
            cls = "pos" if upnl >= 0 else "neg"
            rows.append(
                "<tr>"
                f"<td>{html.escape(p.symbol)}</td>"
                f"<td>{p.entry_price:.6f}</td>"
                f"<td>{cur:.6f}</td>"
                f"<td>{p.quantity:.6f}</td>"
                f"<td class=\"{cls}\">{upnl:+.2f}</td>"
                f"<td>{html.escape(str(p.strategy))}</td>"
                "</tr>"
            )
        return (
            "<table><thead><tr>"
            "<th>Coin</th><th>Entry</th><th>Current</th><th>Qty</th>"
            "<th>Unrealized P&amp;L</th><th>Strategy</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        )

    def _trades_table(self) -> str:
        if not self.recent:
            return "<p class=\"empty\">No trades yet.</p>"
        rows = []
        for t in self.recent:
            pnl = float(t.get("pnl_usd", 0) or 0)
            cls = "pos" if pnl >= 0 else "neg"
            rows.append(
                "<tr>"
                f"<td>{html.escape(str(t.get('timestamp', ''))[:19])}</td>"
                f"<td>{html.escape(str(t.get('coin', '')))}</td>"
                f"<td>{html.escape(str(t.get('strategy', '')))}</td>"
                f"<td class=\"{cls}\">{pnl:+.2f}</td>"
                f"<td class=\"{cls}\">{float(t.get('pnl_pct', 0) or 0):+.2f}%</td>"
                f"<td>{html.escape(str(t.get('reason', '')))}</td>"
                "</tr>"
            )
        return (
            "<table><thead><tr>"
            "<th>Time</th><th>Coin</th><th>Strategy</th>"
            "<th>P&amp;L $</th><th>P&amp;L %</th><th>Reason</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        )

    @staticmethod
    def _css() -> str:
        return (
            "body{font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:24px;"
            "background:#0f1115;color:#e6e6e6}"
            "h1{margin:0 0 4px;font-size:22px}"
            "h2{margin:24px 0 8px;font-size:16px;color:#9ad}"
            ".updated{color:#888;font-size:12px;margin:0 0 16px}"
            ".cards{display:flex;flex-wrap:wrap;gap:12px}"
            ".card{background:#1a1d24;border:1px solid #262a33;border-radius:8px;"
            "padding:10px 14px;min-width:120px}"
            ".card span{display:block;color:#8a90a0;font-size:11px;"
            "text-transform:uppercase;letter-spacing:.5px}"
            ".card b{font-size:18px}"
            "table{border-collapse:collapse;width:100%;font-size:13px;"
            "background:#1a1d24;border-radius:8px;overflow:hidden}"
            "th,td{padding:8px 10px;text-align:left;border-bottom:1px solid #262a33}"
            "th{background:#222631;color:#9aa3b2;font-weight:600}"
            "tr:last-child td{border-bottom:none}"
            ".pos{color:#3fb950}.neg{color:#f85149}"
            ".empty{color:#888;font-style:italic}"
            ".disclaimer{margin-top:24px;color:#666;font-size:11px}"
        )
