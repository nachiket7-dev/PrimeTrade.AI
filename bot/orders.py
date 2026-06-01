"""
Order placement logic for Bybit Futures (USDT Perpetual) Testnet — V5 API.
"""

from __future__ import annotations
from decimal import Decimal
from typing import Any, Dict, Optional
from bot.client import BybitClient, BybitAPIError
from bot.logging_config import get_logger

logger = get_logger(__name__)
ORDER_ENDPOINT = "/v5/order/create"

def _parse_response(raw):
    result = raw.get("result", {})
    return {
        "orderId":       result.get("orderId"),
        "symbol":        result.get("symbol"),
        "side":          result.get("side"),
        "type":          result.get("orderType"),
        "status":        result.get("orderStatus", "SUBMITTED"),
        "origQty":       result.get("qty"),
        "executedQty":   result.get("cumExecQty", "0"),
        "avgPrice":      result.get("avgPrice", "0"),
        "price":         result.get("price", "0"),
        "stopPrice":     result.get("triggerPrice", "0"),
        "timeInForce":   result.get("timeInForce"),
        "updateTime":    result.get("updatedTime"),
        "clientOrderId": result.get("orderLinkId"),
    }

def place_market_order(client, symbol, side, quantity):
    params = {
        "category": "linear", "symbol": symbol,
        "side": side.capitalize(), "orderType": "Market",
        "qty": str(quantity), "timeInForce": "IOC",
    }
    logger.info("Placing MARKET order | symbol=%s side=%s quantity=%s", symbol, side, quantity)
    try:
        raw = client.post(ORDER_ENDPOINT, params)
    except BybitAPIError as exc:
        logger.error("MARKET order failed | %s", exc); raise
    result = _parse_response(raw)
    logger.info("MARKET order placed | orderId=%s status=%s", result["orderId"], result["status"])
    return result

def place_limit_order(client, symbol, side, quantity, price, time_in_force="GTC"):
    tif_map = {"GTC": "GTC", "IOC": "IOC", "FOK": "FOK"}
    params = {
        "category": "linear", "symbol": symbol,
        "side": side.capitalize(), "orderType": "Limit",
        "qty": str(quantity), "price": str(price),
        "timeInForce": tif_map.get(time_in_force.upper(), "GTC"),
    }
    logger.info("Placing LIMIT order | symbol=%s side=%s quantity=%s price=%s", symbol, side, quantity, price)
    try:
        raw = client.post(ORDER_ENDPOINT, params)
    except BybitAPIError as exc:
        logger.error("LIMIT order failed | %s", exc); raise
    result = _parse_response(raw)
    logger.info("LIMIT order placed | orderId=%s status=%s", result["orderId"], result["status"])
    return result

def place_stop_market_order(client, symbol, side, quantity, stop_price):
    params = {
        "category": "linear", "symbol": symbol,
        "side": side.capitalize(), "orderType": "Market",
        "qty": str(quantity), "triggerPrice": str(stop_price),
        "triggerBy": "LastPrice", "timeInForce": "IOC",
    }
    logger.info("Placing STOP_MARKET order | symbol=%s side=%s quantity=%s stopPrice=%s", symbol, side, quantity, stop_price)
    try:
        raw = client.post(ORDER_ENDPOINT, params)
    except BybitAPIError as exc:
        logger.error("STOP_MARKET order failed | %s", exc); raise
    result = _parse_response(raw)
    logger.info("STOP_MARKET order placed | orderId=%s status=%s", result["orderId"], result["status"])
    return result

def place_order(client, symbol, side, order_type, quantity, price=None, stop_price=None, time_in_force="GTC"):
    order_type = order_type.upper()
    if order_type == "MARKET":
        return place_market_order(client, symbol, side, quantity)
    elif order_type == "LIMIT":
        if price is None:
            raise ValueError("price is required for LIMIT orders.")
        return place_limit_order(client, symbol, side, quantity, price, time_in_force)
    elif order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("stop_price is required for STOP_MARKET orders.")
        return place_stop_market_order(client, symbol, side, quantity, stop_price)
    else:
        raise ValueError(f"Unsupported order type: {order_type}")

def format_order_summary(symbol, side, order_type, quantity, price, stop_price):
    lines = ["─"*50, "  ORDER REQUEST SUMMARY", "─"*50,
             f"  Symbol     : {symbol}", f"  Side       : {side}",
             f"  Type       : {order_type}", f"  Quantity   : {quantity}"]
    if price is not None: lines.append(f"  Price      : {price}")
    if stop_price is not None: lines.append(f"  Stop Price : {stop_price}")
    lines.append("─"*50)
    return "\n".join(lines)

def format_order_response(result):
    lines = ["─"*50, "  ORDER RESPONSE DETAILS", "─"*50,
             f"  Order ID      : {result.get('orderId')}",
             f"  Client OID    : {result.get('clientOrderId')}",
             f"  Symbol        : {result.get('symbol')}",
             f"  Side          : {result.get('side')}",
             f"  Type          : {result.get('type')}",
             f"  Status        : {result.get('status')}",
             f"  Orig Qty      : {result.get('origQty')}",
             f"  Executed Qty  : {result.get('executedQty')}",
             f"  Avg Price     : {result.get('avgPrice')}",
             f"  Limit Price   : {result.get('price')}",
             f"  Stop Price    : {result.get('stopPrice')}",
             f"  Time-in-Force : {result.get('timeInForce')}",
             "─"*50]
    return "\n".join(lines)
