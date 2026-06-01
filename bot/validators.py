"""
Input validation for the Binance Futures Trading Bot.
All validation raises ValueError with a human-readable message on failure.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}

# Minimum notional / quantity sanity guards (testnet tolerates very small orders,
# but we still validate basic logical constraints).
MIN_QUANTITY = Decimal("0.000001")
MIN_PRICE = Decimal("0.000001")


def validate_symbol(symbol: str) -> str:
    """Return the symbol in upper-case after basic sanity checks."""
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must not be empty (e.g. BTCUSDT).")
    cleaned = symbol.strip().upper()
    if len(cleaned) < 3:
        raise ValueError(f"Symbol '{cleaned}' looks too short to be valid.")
    # Only allow alphanumeric symbols
    if not cleaned.isalnum():
        raise ValueError(
            f"Symbol '{cleaned}' must be alphanumeric (e.g. BTCUSDT, ETHUSDT)."
        )
    return cleaned


def validate_side(side: str) -> str:
    """Return the side in upper-case or raise ValueError."""
    cleaned = side.strip().upper()
    if cleaned not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is invalid. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return cleaned


def validate_order_type(order_type: str) -> str:
    """Return the order type in upper-case or raise ValueError."""
    cleaned = order_type.strip().upper()
    if cleaned not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is invalid. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return cleaned


def validate_quantity(quantity: str | float | Decimal) -> Decimal:
    """Parse and validate quantity; returns a Decimal."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(
            f"Quantity {qty} is below the minimum allowed value of {MIN_QUANTITY}."
        )
    return qty


def validate_price(price: str | float | Decimal | None) -> Optional[Decimal]:
    """Parse and validate price; returns a Decimal or None."""
    if price is None:
        return None
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    if p < MIN_PRICE:
        raise ValueError(
            f"Price {p} is below the minimum allowed value of {MIN_PRICE}."
        )
    return p


def validate_stop_price(stop_price: str | float | Decimal | None) -> Optional[Decimal]:
    """Parse and validate stop price for STOP_MARKET orders."""
    if stop_price is None:
        return None
    return validate_price(stop_price)


def validate_order_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float | Decimal,
    price: str | float | Decimal | None = None,
    stop_price: str | float | Decimal | None = None,
) -> dict:
    """
    Run all validations and return a clean dict of typed values.
    Raises ValueError on the first problem found.
    """
    validated_symbol = validate_symbol(symbol)
    validated_side = validate_side(side)
    validated_type = validate_order_type(order_type)
    validated_qty = validate_quantity(quantity)
    validated_price = validate_price(price)
    validated_stop = validate_stop_price(stop_price)

    # Cross-field rules
    if validated_type == "LIMIT" and validated_price is None:
        raise ValueError("A price is required for LIMIT orders.")

    if validated_type == "STOP_MARKET" and validated_stop is None:
        raise ValueError("A stop price (--stop-price) is required for STOP_MARKET orders.")

    if validated_type == "MARKET" and validated_price is not None:
        raise ValueError("Price must not be provided for MARKET orders.")

    return {
        "symbol": validated_symbol,
        "side": validated_side,
        "order_type": validated_type,
        "quantity": validated_qty,
        "price": validated_price,
        "stop_price": validated_stop,
    }
