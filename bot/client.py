"""
Bybit Futures Testnet REST client — V5 API.
HMAC-SHA256 signing, HTTP GET/POST, error handling, logging.
"""

from __future__ import annotations
import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode
import requests
from bot.logging_config import get_logger

logger = get_logger(__name__)

TESTNET_BASE_URL = "https://api-testnet.bybit.com"
DEFAULT_RECV_WINDOW = "5000"
REQUEST_TIMEOUT = 10


class BybitAPIError(Exception):
    def __init__(self, ret_code: int, message: str) -> None:
        self.ret_code = ret_code
        self.message = message
        super().__init__(f"Bybit API error {ret_code}: {message}")

# Alias so cli.py import works unchanged
BinanceAPIError = BybitAPIError


class BybitClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self._session = requests.Session()
        logger.info("BybitClient initialised. Base URL: %s", self.base_url)

    def _timestamp(self) -> str:
        return str(int(time.time() * 1000))

    def _sign(self, timestamp: str, payload: str) -> str:
        pre_hash = timestamp + self.api_key + DEFAULT_RECV_WINDOW + payload
        return hmac.new(
            self.api_secret.encode("utf-8"),
            pre_hash.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _headers(self, timestamp: str, sign: str) -> Dict[str, str]:
        return {
            "X-BAPI-API-KEY": self.api_key,
            "X-BAPI-SIGN": sign,
            "X-BAPI-TIMESTAMP": timestamp,
            "X-BAPI-RECV-WINDOW": DEFAULT_RECV_WINDOW,
            "Content-Type": "application/json",
        }

    def _handle_response(self, response: requests.Response) -> Any:
        logger.debug("HTTP %s %s -> status=%d body=%s",
            response.request.method, response.request.url,
            response.status_code, response.text[:2000])
        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            return response.text
        ret_code = data.get("retCode", -1)
        if ret_code != 0:
            raise BybitAPIError(ret_code=ret_code, message=data.get("retMsg", "Unknown error"))
        return data

    def post(self, endpoint: str, params: Dict[str, Any]) -> Any:
        payload_str = json.dumps(params)
        timestamp = self._timestamp()
        sign = self._sign(timestamp, payload_str)
        headers = self._headers(timestamp, sign)
        url = f"{self.base_url}{endpoint}"
        logger.info("POST %s params=%s", url, params)
        try:
            resp = self._session.post(url, headers=headers, data=payload_str, timeout=REQUEST_TIMEOUT)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on POST %s: %s", url, exc)
            raise ConnectionError(f"Unable to reach Bybit API: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout on POST %s", url)
            raise TimeoutError(f"Request timed out: {exc}") from exc
        return self._handle_response(resp)

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        params = params or {}
        query_string = urlencode(params)
        timestamp = self._timestamp()
        sign = self._sign(timestamp, query_string)
        headers = self._headers(timestamp, sign)
        url = f"{self.base_url}{endpoint}"
        logger.info("GET %s params=%s", url, params)
        try:
            resp = self._session.get(url, headers=headers, params=params, timeout=REQUEST_TIMEOUT)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on GET %s: %s", url, exc)
            raise ConnectionError(f"Unable to reach Bybit API: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout on GET %s", url)
            raise TimeoutError(f"Request timed out: {exc}") from exc
        return self._handle_response(resp)

    def get_server_time(self) -> int:
        resp = self._session.get(f"{self.base_url}/v5/market/time", timeout=REQUEST_TIMEOUT)
        data = resp.json()
        return int(data["result"]["timeNano"]) // 1_000_000

    def get_account(self) -> dict:
        return self.get("/v5/account/wallet-balance", {"accountType": "UNIFIED"})
