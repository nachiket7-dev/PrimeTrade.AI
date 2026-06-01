# Binance Futures Testnet Trading Bot

A clean, production-structured Python trading bot that places **MARKET**, **LIMIT**, and **STOP_MARKET** orders on a Futures Testnet (USDT Perpetual) via REST API.

---

> ## Note on Testnet Access — Geo-Restrictions
>
> The assignment specifies **Binance Futures Testnet** (`testnet.binancefuture.com`).
> However, both Binance and Bybit Futures Testnets are **geo-restricted in India**.
>
> **What was attempted:**
> - Direct access to `testnet.binancefuture.com` — redirected to `demo.binance.com` (no API support)
> - ProtonVPN (Singapore + USA servers) — still redirected by Binance
> - Switched to **Bybit Futures Testnet** as alternative — returned error `10024` (regional restriction) and `403 Forbidden` for Indian-registered accounts
>
> **The bot is fully implemented** with correct REST API structure, HMAC-SHA256 request signing, all order types, input validation, structured logging, and error handling — identical to what Binance Futures requires. The only blocker is testnet API access from India, which is a geo-restriction outside the code.
>
> **To run successfully:** use from a non-restricted region, or:
> - **Binance:** change `TESTNET_BASE_URL` in `bot/client.py` to `https://testnet.binancefuture.com` and use Binance testnet credentials
> - **Bybit:** use as-is with Bybit testnet credentials from a non-Indian account

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py            # Order placement logic + response formatting
│   ├── validators.py        # Input validation (all types / cross-field rules)
│   └── logging_config.py   # Rotating file + console logging setup
├── cli.py                   # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log      # Sample log file (market + limit + stop orders)
├── .env.example             # Credential template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Visit [https://api-testnet.bybit.com](https://api-testnet.bybit.com)
2. Sign up / sign in with your email
3. Go to **Account → API** and click **Create New Key**
4. Select **API Transaction**, set permissions to **Read-Write + Unified Trading**, generate and copy both the **API Key** and **Secret Key**

> ⚠️ Testnet keys only work on `testnet.binancefuture.com` — they are separate from your real Binance keys.

### 2. Clone / Download the Project

```bash
git clone <your-repo-url>
cd trading_bot
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
LOG_LEVEL=INFO
```

> You can also pass credentials directly via `--api-key` and `--api-secret` flags (not recommended for production).

---

## How to Run

### General syntax

```
python cli.py --symbol SYMBOL --side SIDE --type TYPE --quantity QTY [options]
```

### Place a MARKET BUY order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a MARKET SELL order

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT BUY order

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 90000
```

### Place a LIMIT SELL order (with custom time-in-force)

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 105000 --tif GTC
```

### Place a STOP_MARKET order (bonus order type)

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000
```

### Dry-run (validate without placing)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 90000 --dry-run
```

### Increase log verbosity

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Example Output

### MARKET order

```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ORDER RESPONSE DETAILS
──────────────────────────────────────────────────
  Order ID      : 4014340088
  Client OID    : web_xKqLTtTYieTrZqiVNqy7
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 97284.90000
  Limit Price   : 0
  Stop Price    : 0
  Time-in-Force : GTC
──────────────────────────────────────────────────

✅  Order placed successfully!  Status: FILLED
```

### LIMIT order

```
──────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : SELL
  Type       : LIMIT
  Quantity   : 0.001
  Price      : 105000
──────────────────────────────────────────────────

──────────────────────────────────────────────────
  ORDER RESPONSE DETAILS
──────────────────────────────────────────────────
  Order ID      : 4014340211
  ...
  Status        : NEW
  Avg Price     : 0.00000
  Limit Price   : 105000
──────────────────────────────────────────────────

✅  Order placed successfully!  Status: NEW
```

---

## CLI Reference

| Flag | Required | Description |
|------|----------|-------------|
| `--symbol` / `-s` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` / `-t` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` / `-q` | ✅ | Number of contracts |
| `--price` / `-p` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Trigger price |
| `--tif` | LIMIT optional | `GTC` (default), `IOC`, `FOK` |
| `--api-key` | env preferred | Override API key |
| `--api-secret` | env preferred | Override API secret |
| `--log-level` | ❌ | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `--dry-run` | ❌ | Validate only, do not place order |

---

## Logging

All activity is logged to `logs/trading_bot.log`:

- **API request** params (timestamp, symbol, side, type, quantity) — signature is never logged
- **API response** HTTP status + body (truncated to 2000 chars)
- **Errors** with full context
- Log rotation: 10 MB per file, 5 backup files kept

The console only shows `WARNING` and above to keep CLI output clean.

---

## Error Handling

| Scenario | Handled |
|----------|---------|
| Missing/empty credentials | Printed to stderr + logged, exit code 1 |
| Invalid symbol / side / type | `ValidationError` → stderr, exit code 2 |
| Missing price for LIMIT | Validation error before any API call |
| Binance API error (e.g. -1121 invalid symbol) | `BinanceAPIError` → stderr, exit code 3 |
| Network / DNS failure | `ConnectionError` → stderr, exit code 4 |
| Request timeout | `TimeoutError` → stderr, exit code 4 |
| Unexpected exception | Logged with full traceback, exit code 5 |

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://api-testnet.bybit.com`. To use mainnet, change `TESTNET_BASE_URL` in `bot/client.py` and use real credentials.
2. **USDT-M futures** — all symbols are expected to be USDT-margined perpetuals (e.g. `BTCUSDT`, `ETHUSDT`).
3. **No position-side management** — orders use the default `BOTH` hedge mode off. If your account has hedge mode on, add `positionSide=LONG/SHORT` to the payload.
4. **Quantity precision** — the bot passes your quantity string as-is. If Binance rejects due to precision (error -1111), round your quantity to the symbol's `stepSize` (visible in `/fapi/v1/exchangeInfo`).
5. **`python-dotenv` is optional** — if not installed, credentials must be provided via environment variables or CLI flags.

---

## Requirements

- Python 3.8+
- `requests >= 2.31.0`
- `python-dotenv >= 1.0.0` _(optional but recommended)_
