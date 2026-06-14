"""Market data access via the free CoinGecko API (no API key required).

Responsibilities:
  * Select the trading universe (top N coins inside a market-cap window).
  * Fetch recent OHLC candles for indicator calculation.

Free-tier reality: CoinGecko rate-limits unauthenticated requests (roughly
10-30 calls/minute). The bot makes one OHLC call per tracked coin per cycle,
so we must pace ourselves. This module enforces a minimum interval between
calls and backs off exponentially on HTTP 429.
"""
from __future__ import annotations

import time
from typing import Any

import pandas as pd
import requests

_BASE = "https://api.coingecko.com/api/v3"
_TIMEOUT = 20
_MAX_RETRIES = 4


class MarketData:
    def __init__(self, vs_currency: str = "usd",
                 min_interval_seconds: float = 2.5) -> None:
        self.vs_currency = vs_currency
        # Minimum spacing between consecutive API calls (rate limiting).
        self.min_interval_seconds = max(0.0, float(min_interval_seconds))
        self._last_call_ts = 0.0
        self._session = requests.Session()
        self._session.headers.update({"accept": "application/json"})

    def _throttle(self) -> None:
        """Block just long enough to respect min_interval_seconds."""
        elapsed = time.monotonic() - self._last_call_ts
        wait = self.min_interval_seconds - elapsed
        if wait > 0:
            time.sleep(wait)
        self._last_call_ts = time.monotonic()

    def _get(self, path: str, params: dict[str, Any]) -> Any:
        """GET with pacing + exponential backoff on rate-limit (HTTP 429).

        Retries up to _MAX_RETRIES times, doubling the wait each time a 429
        is returned (15s, 30s, 60s, ...). Other HTTP errors raise immediately.
        """
        url = f"{_BASE}{path}"
        backoff = 15.0
        last_resp = None
        for attempt in range(_MAX_RETRIES):
            self._throttle()
            resp = self._session.get(url, params=params, timeout=_TIMEOUT)
            last_resp = resp
            if resp.status_code == 429:
                # Respect Retry-After header if present, else exponential backoff.
                retry_after = resp.headers.get("Retry-After")
                sleep_for = float(retry_after) if retry_after else backoff
                print(f"[data] rate limited (429); backing off {sleep_for:.0f}s")
                time.sleep(sleep_for)
                backoff *= 2
                continue
            resp.raise_for_status()
            return resp.json()
        # Exhausted retries; surface the last response's error.
        last_resp.raise_for_status()

    def select_universe(
        self,
        min_market_cap_usd: float,
        max_market_cap_usd: float,
        top_n: int,
    ) -> list[dict[str, Any]]:
        """Return up to top_n coins whose market cap is within the window.

        Coins are ranked by 24h volume (more volume = more scalping
        opportunity) after filtering by market cap.
        """
        coins: list[dict[str, Any]] = []
        # Scan a few pages of the market-cap ranking to find mid-caps.
        for page in range(1, 5):
            batch = self._get(
                "/coins/markets",
                {
                    "vs_currency": self.vs_currency,
                    "order": "market_cap_desc",
                    "per_page": 250,
                    "page": page,
                    "price_change_percentage": "24h",
                },
            )
            if not batch:
                break
            for c in batch:
                mc = c.get("market_cap") or 0
                if min_market_cap_usd <= mc <= max_market_cap_usd:
                    coins.append(c)
            # Once we are well below the window there is no point scanning more.
            if batch and (batch[-1].get("market_cap") or 0) < min_market_cap_usd:
                break
        coins.sort(key=lambda c: c.get("total_volume") or 0, reverse=True)
        return coins[:top_n]

    def get_ohlc(self, coin_id: str, days: int = 1) -> pd.DataFrame:
        """Fetch OHLC candles for a coin as a DataFrame.

        Returns columns: timestamp, open, high, low, close.
        On the free tier, days=1 yields ~30-minute granularity which is the
        finest available without an API key. This means consecutive bot
        cycles within the same 30-minute window see the SAME latest candle.
        """
        raw = self._get(
            f"/coins/{coin_id}/ohlc",
            {"vs_currency": self.vs_currency, "days": days},
        )
        df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        return df
