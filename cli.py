#!/usr/bin/env python3
"""
cli.py – Command-line interface for the Binance Futures Testnet Trading Bot.

Usage examples:
    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

    # Stop-Market BUY (bonus)
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

    # Override API credentials inline (not recommended – use .env instead)
    python cli.py --api-key KEY --api-secret SECRET --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
"""

from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal
from pathlib import Path

# ── ensure project root is on path when running as a script ──────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ── load .env if python-dotenv is available ───────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; credentials can be set as env vars

from bot.logging_config import setup_logging, get_logger
from bot.validators import validate_order_inputs
from bot.client import BybitClient as BinanceClient, BinanceAPIError
from bot.orders import place_order, format_order_summary, format_order_response

# Initialise logging before anything else
setup_logging(log_level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance Futures Testnet Trading Bot\n"
            "Places MARKET, LIMIT, and STOP_MARKET orders on USDT-M Futures Testnet."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 100000
  python cli.py --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 95000
        """,
    )

    # ── credentials (fallback to env vars) ───────────────────────────────────
    creds = parser.add_argument_group("API Credentials (can also be set via env vars)")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY", ""),
        metavar="KEY",
        help="Binance Testnet API key (or set BINANCE_API_KEY env var).",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET", ""),
        metavar="SECRET",
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var).",
    )

    # ── order parameters ─────────────────────────────────────────────────────
    order = parser.add_argument_group("Order Parameters")
    order.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT.",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="Order side: BUY or SELL.",
    )
    order.add_argument(
        "--type", "-t",
        required=True,
        dest="order_type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="Order type: MARKET, LIMIT, or STOP_MARKET.",
    )
    order.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (number of contracts / coin amount).",
    )
    order.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders).",
    )
    order.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders).",
    )
    order.add_argument(
        "--tif",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        metavar="TIF",
        help="Time-in-force for LIMIT orders: GTC (default), IOC, FOK.",
    )

    # ── misc ─────────────────────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        default=os.getenv("LOG_LEVEL", "INFO"),
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs and print summary without placing the order.",
    )

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Re-initialise logging with the user-supplied level
    setup_logging(log_level=args.log_level)

    # ── credential check ─────────────────────────────────────────────────────
    api_key = args.api_key.strip()
    api_secret = args.api_secret.strip()
    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials are required.\n"
            "  Set BINANCE_API_KEY and BINANCE_API_SECRET as environment variables,\n"
            "  or pass --api-key and --api-secret on the command line.\n"
            "  See README.md for details.\n",
            file=sys.stderr,
        )
        logger.error("Missing API credentials – aborting.")
        return 1

    # ── input validation ─────────────────────────────────────────────────────
    try:
        validated = validate_order_inputs(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n[VALIDATION ERROR] {exc}\n", file=sys.stderr)
        logger.error("Validation failed: %s", exc)
        return 2

    symbol: str           = validated["symbol"]
    side: str             = validated["side"]
    order_type: str       = validated["order_type"]
    quantity: Decimal     = validated["quantity"]
    price                 = validated["price"]       # Decimal | None
    stop_price            = validated["stop_price"]  # Decimal | None

    # ── print request summary ─────────────────────────────────────────────────
    summary = format_order_summary(symbol, side, order_type, quantity, price, stop_price)
    print(summary)
    logger.info(
        "Order request | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    # ── dry-run exit ──────────────────────────────────────────────────────────
    if args.dry_run:
        print("\n[DRY RUN] Validation passed. No order was placed.\n")
        logger.info("Dry-run mode – order not placed.")
        return 0

    # ── initialise client ─────────────────────────────────────────────────────
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(f"\n[ERROR] {exc}\n", file=sys.stderr)
        logger.error("Client init failed: %s", exc)
        return 1

    # ── place order ───────────────────────────────────────────────────────────
    try:
        result = place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=args.tif,
        )
    except BinanceAPIError as exc:
        print(f"\n[API ERROR] {exc}\n", file=sys.stderr)
        logger.error("Order placement failed (BinanceAPIError): %s", exc)
        return 3
    except (ConnectionError, TimeoutError) as exc:
        print(f"\n[NETWORK ERROR] {exc}\n", file=sys.stderr)
        logger.error("Order placement failed (network): %s", exc)
        return 4
    except Exception as exc:
        print(f"\n[UNEXPECTED ERROR] {exc}\n", file=sys.stderr)
        logger.exception("Unexpected error during order placement: %s", exc)
        return 5

    # ── print response ────────────────────────────────────────────────────────
    response_str = format_order_response(result)
    print(response_str)
    logger.info("Order response | %s", result)

    status = result.get("status", "UNKNOWN")
    print(f"\n✅  Order placed successfully!  Status: {status}\n")
    logger.info("SUCCESS – order placed. orderId=%s status=%s", result.get("orderId"), status)

    return 0


if __name__ == "__main__":
    sys.exit(main())
