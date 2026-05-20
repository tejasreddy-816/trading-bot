#!/usr/bin/env python3
"""
cli.py — Command-line interface for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

# Stop-Market BUY (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 85000

# Override credentials inline (not recommended for production)
python cli.py --api-key KEY --api-secret SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap

from dotenv import load_dotenv

load_dotenv()

print(os.getenv("BINANCE_API_KEY"))

from bot.client import BinanceFuturesClient
from bot.logging_config import setup_logger
from bot.orders import OrderResult, OrderService
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logger("trading_bot.cli")

# ── ANSI colour helpers ───────────────────────────────────────────────────────
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"

def _c(text: str, colour: str) -> str:
    """Wrap text in an ANSI colour if stdout is a TTY."""
    return f"{colour}{text}{RESET}" if sys.stdout.isatty() else text


# ── Output helpers ─────────────────────────────────────────────────────────────

def print_request_summary(
    symbol: str, side: str, order_type: str, quantity: float,
    price: float | None, stop_price: float | None,
) -> None:
    print()
    print(_c("━" * 52, CYAN))
    print(_c(f"  ORDER REQUEST SUMMARY", BOLD))
    print(_c("━" * 52, CYAN))
    print(f"  Symbol     : {_c(symbol, BOLD)}")
    print(f"  Side       : {_c(side, GREEN if side == 'BUY' else RED)}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    print(_c("━" * 52, CYAN))
    print()


def print_order_result(result: OrderResult) -> None:
    if result.success:
        print(_c("  ✅  ORDER PLACED SUCCESSFULLY", GREEN + BOLD))
        print(_c("─" * 52, GREEN))
        print(f"  Order ID          : {result.order_id}")
        print(f"  Client Order ID   : {result.client_order_id}")
        print(f"  Symbol            : {result.symbol}")
        print(f"  Side              : {_c(result.side, GREEN if result.side == 'BUY' else RED)}")
        print(f"  Type              : {result.order_type}")
        print(f"  Status            : {_c(result.status, YELLOW)}")
        print(f"  Original Qty      : {result.orig_qty}")
        print(f"  Executed Qty      : {result.executed_qty}")
        if result.avg_price and result.avg_price not in ("0", "0.00", ""):
            print(f"  Avg Fill Price    : {result.avg_price}")
        if result.price and result.price not in ("0", "0.00", ""):
            print(f"  Limit Price       : {result.price}")
        print(_c("─" * 52, GREEN))
    else:
        print(_c("  ❌  ORDER FAILED", RED + BOLD))
        print(_c("─" * 52, RED))
        print(f"  Error: {result.error}")
        print(_c("─" * 52, RED))
    print()


# ── Argument parsing ──────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=textwrap.dedent(
            """\
            Binance Futures Testnet — Order Placement CLI
            ─────────────────────────────────────────────
            Place MARKET, LIMIT, or STOP_MARKET orders on the
            Binance USDT-M Futures Testnet.

            Credentials are read from environment variables by default:
              BINANCE_API_KEY
              BINANCE_API_SECRET
            """
        ),
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY  --type MARKET     --quantity 0.001
              python cli.py --symbol BTCUSDT --side SELL --type LIMIT       --quantity 0.001 --price 95000
              python cli.py --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 85000
            """
        ),
    )

    # Credentials (optional — fallback to env vars)
    creds = parser.add_argument_group("credentials (overrides env vars)")
    creds.add_argument("--api-key", metavar="KEY", help="Binance API key")
    creds.add_argument("--api-secret", metavar="SECRET", help="Binance API secret")

    # Order parameters
    order = parser.add_argument_group("order parameters")
    order.add_argument("--symbol",     required=True, metavar="SYMBOL",    help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side",       required=True, metavar="SIDE",      help="BUY or SELL")
    order.add_argument("--type",       required=True, metavar="TYPE",      help="MARKET | LIMIT | STOP_MARKET")
    order.add_argument("--quantity",   required=True, metavar="QTY",       help="Order quantity")
    order.add_argument("--price",                     metavar="PRICE",     help="Limit price (required for LIMIT)")
    order.add_argument("--stop-price",                metavar="STOP_PRICE",help="Stop trigger price (required for STOP_MARKET)")

    # Misc
    parser.add_argument(
        "--log-file", default="logs/trading_bot.log", metavar="PATH",
        help="Path to log file (default: logs/trading_bot.log)"
    )
    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Re-init logger with the log file path the user chose
    log = setup_logger("trading_bot.cli", log_file=args.log_file)

    # ── Resolve credentials ───────────────────────────────────────────────────
    api_key = args.api_key or os.environ.get("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.environ.get("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            _c(
                "\n  ❌  Missing credentials.\n"
                "  Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables\n"
                "  or pass --api-key / --api-secret.\n",
                RED,
            )
        )
        sys.exit(1)

    # ── Validate inputs ───────────────────────────────────────────────────────
    try:
        symbol     = validate_symbol(args.symbol)
        side       = validate_side(args.side)
        order_type = validate_order_type(args.type)
        quantity   = validate_quantity(args.quantity)
        price      = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValidationError as exc:
        log.error("Validation error: %s", exc)
        print(_c(f"\n  ❌  Validation error: {exc}\n", RED))
        sys.exit(1)

    # ── Print summary ─────────────────────────────────────────────────────────
    print_request_summary(symbol, side, order_type, quantity, price, stop_price)

    # ── Build client + service ────────────────────────────────────────────────
    client  = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    service = OrderService(client)

    # ── Connectivity check ────────────────────────────────────────────────────
    log.info("Pinging Binance Testnet …")
    if not client.ping():
        msg = "Cannot reach Binance Testnet. Check your internet connection."
        log.error(msg)
        print(_c(f"\n  ❌  {msg}\n", RED))
        sys.exit(1)
    log.info("Testnet reachable ✓")

    # ── Place order ───────────────────────────────────────────────────────────
    if order_type == "MARKET":
        result = service.place_market_order(symbol, side, quantity)
    elif order_type == "LIMIT":
        result = service.place_limit_order(symbol, side, quantity, price)  # type: ignore[arg-type]
    elif order_type == "STOP_MARKET":
        result = service.place_stop_market_order(symbol, side, quantity, stop_price)  # type: ignore[arg-type]
    else:
        log.error("Unhandled order type: %s", order_type)
        sys.exit(1)

    # ── Display result ────────────────────────────────────────────────────────
    print_order_result(result)

    if not result.success:
        sys.exit(1)


if __name__ == "__main__":
    main()
