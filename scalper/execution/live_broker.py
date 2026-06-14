"""Live broker template using ccxt. DISABLED by default.

This is intentionally inert. To go live you must:
  1. Install ccxt (already in requirements.txt).
  2. Provide API keys in config.yaml under execution.live.
  3. Read this code fully, then remove the RuntimeError guard below.

Live trading risks REAL money. Test on paper extensively first.
"""
from __future__ import annotations

from .base import Broker, Fill


class LiveBroker(Broker):
    def __init__(self, exchange: str, api_key: str, api_secret: str,
                 fee_pct: float = 0.001) -> None:
        # Safety guard - remove only when you fully understand the risks.
        raise RuntimeError(
            "LiveBroker is disabled. Read scalper/execution/live_broker.py, "
            "add API keys, and remove this guard to enable real trading."
        )
        # --- Reference implementation (unreachable until guard removed) ---
        # import ccxt
        # self.fee_pct = fee_pct
        # self.client = getattr(ccxt, exchange)({
        #     "apiKey": api_key,
        #     "secret": api_secret,
        #     "enableRateLimit": True,
        # })

    def buy(self, symbol: str, price: float, usd_amount: float) -> Fill:
        # quantity = usd_amount / price
        # order = self.client.create_market_buy_order(symbol, quantity)
        # return Fill(symbol, "buy", order["average"], order["filled"],
        #             order.get("fee", {}).get("cost", 0.0))
        raise NotImplementedError

    def sell(self, symbol: str, price: float, quantity: float) -> Fill:
        # order = self.client.create_market_sell_order(symbol, quantity)
        # return Fill(symbol, "sell", order["average"], order["filled"],
        #             order.get("fee", {}).get("cost", 0.0))
        raise NotImplementedError
