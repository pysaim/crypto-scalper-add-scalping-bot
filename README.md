# Crypto Scalping Paper Trading Bot

A **paper trading** (simulated, no real money) bot that monitors mid-cap
cryptocurrencies and runs multiple scalping strategies on a schedule. It logs
every trade with full detail, manages risk with stop-loss / take-profit, and
shows a live terminal dashboard.

> **Read this first — honest expectations**
>
> - This is a **learning / experimentation** project. It trades fake money.
> - It uses only **free** data sources (CoinGecko, no API key required).
> - Paper-trading results **do not** reliably predict live results. Real
>   scalping is dominated by fees, slippage, and latency. This bot *simulates*
>   fees and slippage to be realistic, but a live exchange will behave
>   differently. Do not assume profitability.
> - The strategies here are standard, well-documented techniques (EMA
>   crossover, RSI mean-reversion, Bollinger Band breakout). They are not a
>   secret edge.

## What it does

- Selects the **top 20 coins by volume with a market cap between $50M and $200M**
  (configurable) using the free CoinGecko API.
- Runs **3 scalping strategies** and combines their signals.
- Opens/closes **simulated** positions automatically.
- Applies **stop-loss** and **take-profit** risk management.
- Logs every trade to **CSV** (always) and **Google Sheets** (optional).
- Prints a **live terminal dashboard**: open positions, recent trades, P&L.
- Runs on a **2–3 minute schedule** (configurable).

## Quick start

```bash
# 1. Clone
git clone https://gitlab.com/pysaim1/crypto-scalper.git
cd crypto-scalper

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy and edit config
cp config.example.yaml config.yaml

# 5. Run (CSV logging works immediately, Sheets is optional)
python -m scalper.main
```

That's it. Trades are written to `trades.csv` and shown in the terminal.

### Important: data freshness and rate limits

This bot uses the **free** CoinGecko API, which has two consequences you should
understand:

- **Candles are coarse (~30 minutes).** The free OHLC endpoint returns roughly
  30-minute candles. So even though the bot wakes up every ~2.5 minutes, the
  latest price/candle usually does **not** change between cycles. The bot
  simply re-evaluates risk on open positions until a genuinely new candle
  arrives. Do not expect a flurry of trades every cycle.
- **Rate limits are tight (~10-30 calls/min).** The bot makes one call per
  tracked coin per cycle, so it paces requests using
  `universe.api_min_interval_seconds` and backs off automatically on HTTP 429.
  With 20 coins at 2.5s spacing, one cycle's data fetch takes ~50s, which is
  why the default schedule interval is 150s. If you track more coins, increase
  `schedule.interval_seconds` accordingly.

To trade on finer candles and avoid these limits, switch to a real exchange
feed later (see *Going live*).

## Configuration

All behaviour is controlled by `config.yaml`. See `config.example.yaml` for the
full annotated reference. Key settings:

| Setting | Meaning |
|---|---|
| `universe.min_market_cap_usd` | Lower market-cap bound (default 50,000,000) |
| `universe.max_market_cap_usd` | Upper market-cap bound (default 200,000,000) |
| `universe.top_n` | How many coins to track (default 20) |
| `schedule.interval_seconds` | How often to run a cycle (default 150 = 2.5 min) |
| `universe.api_min_interval_seconds` | Min seconds between CoinGecko calls (rate limiting) |
| `strategies.combiner.min_score_to_enter` | Entry threshold; lower = more trades |
| `risk.stop_loss_pct` | Stop-loss as a fraction, e.g. 0.01 = 1% |
| `risk.take_profit_pct` | Take-profit as a fraction, e.g. 0.02 = 2% |
| `risk.position_size_usd` | Simulated capital per position |
| `execution.fee_pct` | Simulated per-side trading fee |
| `execution.slippage_pct` | Simulated slippage per fill |

## Enabling Google Sheets logging (optional)

The bot logs to CSV out of the box. To **also** log to a Google Sheet:

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project (free) and enable the **Google Sheets API** and
   **Google Drive API**.
3. Create a **Service Account**, then create a **JSON key** for it. Download it.
4. Save the file as `google_credentials.json` in the project root.
5. Create a Google Sheet, and **share it** with the service account email
   (looks like `name@project.iam.gserviceaccount.com`) as an Editor.
6. In `config.yaml` set:
   ```yaml
   logging:
     google_sheets:
       enabled: true
       spreadsheet_name: "Crypto Scalper Log"
       credentials_file: "google_credentials.json"
   ```

## HTML dashboard (optional)

In addition to the terminal dashboard, the bot can write a self-contained,
auto-refreshing `dashboard.html`. Enable it in `config.yaml`:

```yaml
logging:
  html_dashboard:
    enabled: true
    output_path: "dashboard.html"
    refresh_seconds: 30
```

The bot rewrites the file every cycle. Just open `dashboard.html` in your
browser; it refreshes itself (no web server needed) and shows the performance
summary, open positions, and recent trades.

## Going live later (real exchange)

The bot is built so the **only** thing you swap is the execution layer.
See `scalper/execution/` — there are two implementations behind one interface:

- `PaperBroker` (default): simulates fills with fees + slippage.
- `LiveBroker` (template): uses [`ccxt`](https://github.com/ccxt/ccxt) to place
  real orders. It is **intentionally not active** and requires you to add API
  keys and remove the safety guard.

To go live (do this only after extensive paper testing, and at your own risk):

1. `pip install ccxt` (already in requirements).
2. Add exchange API keys to `config.yaml` under `execution.live`.
3. Set `execution.mode: live`.
4. Open `scalper/execution/live_broker.py` and remove the `RuntimeError` safety
   guard once you have read and understood the code.

**Warning:** live trading risks real money. Start with the smallest possible
size. The author of this template is not responsible for any losses.

## Project layout

```
scalper/
  main.py               # entry point + scheduler
  config.py             # loads and validates config.yaml
  data/
    market_data.py      # CoinGecko: universe selection + OHLC candles
  strategies/
    base.py             # Strategy interface
    ema_crossover.py    # Strategy 1
    rsi_reversion.py    # Strategy 2
    bollinger_breakout.py  # Strategy 3
    combiner.py         # combines multiple strategy signals
  execution/
    base.py             # Broker interface
    paper_broker.py     # simulated fills (default)
    live_broker.py      # ccxt template (disabled by default)
  risk/
    manager.py          # stop-loss / take-profit / position sizing
  portfolio.py          # tracks cash, open positions, realized P&L
  logger.py             # CSV + optional Google Sheets trade logging
  dashboard.py          # terminal dashboard
```

## Disclaimer

This software is provided for educational purposes only and is **not financial
advice**. Cryptocurrency trading carries substantial risk of loss.
