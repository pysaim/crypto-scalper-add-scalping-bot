"""Entry point: wires everything together and runs the trading loop.

Flow per cycle:
  1. (Periodically) refresh the coin universe from CoinGecko.
  2. For each coin: fetch candles, run strategies, combine signals.
  3. Check existing positions for stop-loss / take-profit exits.
  4. Open new positions when the combined BUY score clears the threshold.
  5. Log trades and render the dashboard.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import schedule

from .config import load_config
from .dashboard import Dashboard
from .html_dashboard import HtmlDashboard
from .data.market_data import MarketData
from .execution.paper_broker import PaperBroker
from .logger import TradeLogger
from .portfolio import Portfolio, Position
from .risk.manager import RiskConfig, RiskManager
from .strategies.base import Action
from .strategies.bollinger_breakout import BollingerBreakout
from .strategies.combiner import SignalCombiner
from .strategies.ema_crossover import EmaCrossover
from .strategies.rsi_reversion import RsiReversion


def build_strategies(cfg: dict):
    """Instantiate only the strategies enabled in config."""
    registry = {
        "ema_crossover": EmaCrossover,
        "rsi_reversion": RsiReversion,
        "bollinger_breakout": BollingerBreakout,
    }
    active = {}
    weights = {}
    for name, scfg in cfg["strategies"].items():
        if name == "combiner" or not scfg.get("enabled"):
            continue
        params = {k: v for k, v in scfg.items() if k not in ("enabled", "weight")}
        active[name] = registry[name](**params)
        weights[name] = scfg.get("weight", 1.0)
    return active, weights


class Bot:
    def __init__(self, cfg: dict) -> None:
        self.cfg = cfg
        self.market = MarketData(
            cfg["universe"]["vs_currency"],
            min_interval_seconds=cfg["universe"].get("api_min_interval_seconds", 2.5),
        )
        self.strategies, weights = build_strategies(cfg)
        self.combiner = SignalCombiner(
            weights, cfg["strategies"]["combiner"]["min_score_to_enter"]
        )
        self.broker = PaperBroker(
            cfg["execution"]["fee_pct"], cfg["execution"]["slippage_pct"]
        )
        self.risk = RiskManager(RiskConfig(
            position_size_usd=cfg["risk"]["position_size_usd"],
            stop_loss_pct=cfg["risk"]["stop_loss_pct"],
            take_profit_pct=cfg["risk"]["take_profit_pct"],
            max_open_positions=cfg["risk"]["max_open_positions"],
        ))
        self.portfolio = Portfolio(cfg["execution"]["starting_cash_usd"])
        self.logger = TradeLogger(
            cfg["logging"]["csv_file"], cfg["logging"].get("google_sheets")
        )
        self.dashboard = Dashboard()
        # Optional HTML dashboard (writes a static, auto-refreshing file).
        html_cfg = cfg["logging"].get("html_dashboard", {})
        self.html_dashboard = (
            HtmlDashboard(
                output_path=html_cfg.get("output_path", "dashboard.html"),
                refresh_seconds=html_cfg.get("refresh_seconds", 30),
            )
            if html_cfg.get("enabled")
            else None
        )
        self.universe: list[dict] = []
        self.cycle = 0

    def _refresh_universe(self) -> None:
        u = self.cfg["universe"]
        self.universe = self.market.select_universe(
            u["min_market_cap_usd"], u["max_market_cap_usd"], u["top_n"]
        )
        print(f"[universe] tracking {len(self.universe)} coins")

    def _maybe_refresh_universe(self) -> None:
        every = self.cfg["universe"]["refresh_every_cycles"]
        if not self.universe or self.cycle % every == 0:
            self._refresh_universe()

    def _close_position(self, symbol: str, price: float, reason: str) -> None:
        pos = self.portfolio.positions[symbol]
        fill = self.broker.sell(symbol, price, pos.quantity)
        proceeds = fill.price * fill.quantity - fill.fee
        cost_basis = pos.entry_price * pos.quantity
        pnl = proceeds - cost_basis
        pnl_pct = (pnl / cost_basis * 100) if cost_basis else 0.0
        self.portfolio.close(symbol, proceeds, pnl)
        trade = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "coin": symbol, "side": "sell",
            "entry_price": round(pos.entry_price, 6),
            "exit_price": round(fill.price, 6),
            "quantity": round(pos.quantity, 6), "strategy": pos.strategy,
            "pnl_usd": round(pnl, 4), "pnl_pct": round(pnl_pct, 4),
            "reason": reason,
        }
        self.logger.log(trade)
        self.dashboard.record_trade(trade)
        if self.html_dashboard:
            self.html_dashboard.record_trade(trade)

    def _open_position(self, symbol: str, coin_id: str, price: float,
                       strategy: str, reason: str) -> None:
        size = self.risk.cfg.position_size_usd
        if self.portfolio.cash < size:
            return
        fill = self.broker.buy(symbol, price, size)
        cost = fill.price * fill.quantity + fill.fee
        self.portfolio.open(
            Position(symbol, coin_id, fill.price, fill.quantity, strategy, reason),
            cost,
        )

    def run_cycle(self) -> None:
        self.cycle += 1
        self._maybe_refresh_universe()
        prices: dict[str, float] = {}

        for coin in self.universe:
            symbol = coin["symbol"].upper()
            coin_id = coin["id"]
            try:
                candles = self.market.get_ohlc(coin_id, days=1)
            except Exception as exc:  # noqa: BLE001 - skip a coin, keep going
                print(f"[data] {symbol} fetch failed: {exc}")
                continue
            if candles.empty:
                continue
            price = float(candles["close"].iloc[-1])
            prices[symbol] = price

            # 1. Manage an existing position first (risk before new entries).
            if symbol in self.portfolio.positions:
                pos = self.portfolio.positions[symbol]
                reason = self.risk.exit_reason(pos.entry_price, price)
                if reason:
                    self._close_position(symbol, price, reason)
                continue

            # 2. Otherwise evaluate entry signals.
            signals = {n: s.generate(candles) for n, s in self.strategies.items()}
            decision = self.combiner.combine(signals)
            if decision.action is Action.BUY and self.risk.can_open(
                self.portfolio.open_count
            ):
                self._open_position(
                    symbol, coin_id, price,
                    strategy="+".join(self.strategies.keys()),
                    reason=decision.reason,
                )

        self.dashboard.render(self.portfolio, prices)
        if self.html_dashboard:
            self.html_dashboard.render(self.portfolio, prices)


def main() -> None:
    cfg = load_config()
    bot = Bot(cfg)
    interval = cfg["schedule"]["interval_seconds"]
    print(f"Starting bot. Cycle every {interval}s. Ctrl+C to stop.")
    bot.run_cycle()  # run once immediately
    schedule.every(interval).seconds.do(bot.run_cycle)
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
