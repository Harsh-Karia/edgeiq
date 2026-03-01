"""Kalshi REST API wrapper using RSA-PSS key authentication."""

import base64
import datetime
import logging

import httpx
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from config import get_settings

settings = get_settings()
BASE = settings.kalshi_api_base
logger = logging.getLogger(__name__)


class KalshiClient:
    """Async wrapper around the Kalshi v2 REST API with RSA-PSS signing."""

    def __init__(self):
        self._http = httpx.AsyncClient(timeout=30)
        self._private_key = None
        self._key_id = settings.kalshi_key_id

    # ── RSA Auth ────────────────────────────────────────────────────

    def _load_key(self):
        """Load the RSA private key from the PEM string in settings."""
        if self._private_key is not None:
            return
        pem = settings.kalshi_private_key_pem
        if not pem:
            raise RuntimeError("KALSHI_PRIVATE_KEY_PEM is not configured")
        self._private_key = serialization.load_pem_private_key(
            pem.encode("utf-8"), password=None, backend=default_backend()
        )

    def _sign(self, timestamp_ms: str, method: str, path: str) -> str:
        """Create an RSA-PSS SHA256 signature for the request."""
        self._load_key()
        # Strip query params from path before signing
        path_no_query = path.split("?")[0]
        message = f"{timestamp_ms}{method}{path_no_query}".encode("utf-8")
        signature = self._private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.DIGEST_LENGTH,
            ),
            hashes.SHA256(),
        )
        return base64.b64encode(signature).decode("utf-8")

    def _auth_headers(self, method: str, path: str) -> dict:
        """Build the three Kalshi auth headers for a request."""
        ts = str(int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000))
        sig = self._sign(ts, method, path)
        return {
            "KALSHI-ACCESS-KEY": self._key_id,
            "KALSHI-ACCESS-TIMESTAMP": ts,
            "KALSHI-ACCESS-SIGNATURE": sig,
            "Content-Type": "application/json",
        }

    # ── Helpers ─────────────────────────────────────────────────────

    def _path(self, endpoint: str) -> str:
        """Return the full path portion (used for signing)."""
        # BASE is like https://api.elections.kalshi.com/trade-api/v2
        # We need just /trade-api/v2/... for signing
        from urllib.parse import urlparse
        parsed = urlparse(BASE)
        return f"{parsed.path}/{endpoint.lstrip('/')}"

    def _url(self, endpoint: str) -> str:
        return f"{BASE}/{endpoint.lstrip('/')}"

    async def _get(self, endpoint: str, params: dict | None = None) -> httpx.Response:
        path = self._path(endpoint)
        if params:
            qs = "&".join(f"{k}={v}" for k, v in params.items() if v is not None)
            if qs:
                path = f"{path}?{qs}"
        headers = self._auth_headers("GET", path)
        resp = await self._http.get(self._url(endpoint), params=params, headers=headers)
        resp.raise_for_status()
        return resp

    async def _post(self, endpoint: str, body: dict) -> httpx.Response:
        path = self._path(endpoint)
        headers = self._auth_headers("POST", path)
        resp = await self._http.post(self._url(endpoint), json=body, headers=headers)
        resp.raise_for_status()
        return resp

    # ── Init (validate key loads) ──────────────────────────────────

    def init(self):
        """Eagerly load the private key to fail fast on startup."""
        self._load_key()
        logger.info("Kalshi RSA key loaded (key_id=%s...)", self._key_id[:8] if self._key_id else "MISSING")

    # ── Markets ─────────────────────────────────────────────────────

    async def get_events(
        self,
        status: str = "open",
        series_ticker: str | None = None,
        limit: int = 100,
        cursor: str | None = None,
        with_nested_markets: bool = False,
    ) -> dict:
        """Fetch events (each event can contain multiple markets)."""
        params: dict = {"status": status, "limit": limit}
        if series_ticker:
            params["series_ticker"] = series_ticker
        if with_nested_markets:
            params["with_nested_markets"] = "true"
        if cursor:
            params["cursor"] = cursor
        resp = await self._get("events", params)
        return resp.json()

    async def get_markets(
        self,
        event_ticker: str | None = None,
        status: str = "open",
        limit: int = 200,
        cursor: str | None = None,
    ) -> dict:
        """Fetch markets. Optionally filter by event ticker."""
        params: dict = {"status": status, "limit": limit}
        if event_ticker:
            params["event_ticker"] = event_ticker
        if cursor:
            params["cursor"] = cursor
        resp = await self._get("markets", params)
        return resp.json()

    async def get_market(self, ticker: str) -> dict:
        """Get a single market by its ticker."""
        resp = await self._get(f"markets/{ticker}")
        return resp.json()["market"]

    # Known sports event series tickers on Kalshi
    SPORTS_SERIES = [
        "KXNBAGAME", "KXNBASPREAD", "KXNBATOTAL",
        "KXNFLGAME", "KXNFLSPREAD", "KXNFLTOTAL",
        "KXMLBGAME", "KXMLBSPREAD", "KXMLBTOTAL",
        "KXNHLGAME", "KXNHLSPREAD", "KXNHLTOTAL",
        "KXNCAABGAME", "KXNCAABSPREAD", "KXNCAABTOTAL",
    ]

    async def get_sports_events(self, status: str = "open") -> list[dict]:
        """Fetch all sports events with nested markets across all sports."""
        all_events: list[dict] = []
        for series in self.SPORTS_SERIES:
            try:
                cursor = None
                for _ in range(5):
                    data = await self.get_events(
                        status=status, series_ticker=series, limit=100, cursor=cursor,
                    )
                    events = data.get("events", [])
                    all_events.extend(events)
                    cursor = data.get("cursor")
                    if not cursor:
                        break
            except httpx.HTTPStatusError:
                continue
        return all_events

    async def get_sports_markets(self, status: str = "open") -> list[dict]:
        """Fetch individual sports markets from known series tickers."""
        all_markets: list[dict] = []
        for series in self.SPORTS_SERIES:
            try:
                cursor = None
                sport = self._series_to_sport(series)
                for _ in range(5):
                    params: dict = {"status": status, "limit": 200, "series_ticker": series}
                    if cursor:
                        params["cursor"] = cursor
                    resp = await self._get("markets", params)
                    data = resp.json()
                    markets = data.get("markets", [])
                    for m in markets:
                        m["_series"] = series
                        m["_sport"] = sport
                    all_markets.extend(markets)
                    cursor = data.get("cursor")
                    if not cursor:
                        break
            except httpx.HTTPStatusError:
                continue
        return all_markets

    @staticmethod
    def _series_to_sport(series: str) -> str:
        """Map a series ticker prefix to a sport name."""
        if series.startswith("KXNBA"):
            return "NBA"
        if series.startswith("KXNFL"):
            return "NFL"
        if series.startswith("KXMLB"):
            return "MLB"
        if series.startswith("KXNHL"):
            return "NHL"
        if series.startswith("KXNCAAB"):
            return "NCAAB"
        return "Unknown"

    async def get_resolved_markets(self, limit: int = 100) -> list[dict]:
        """Fetch recently resolved markets for backtesting."""
        data = await self.get_markets(status="settled", limit=limit)
        return data.get("markets", [])

    # ── Positions ───────────────────────────────────────────────────

    async def get_positions(self) -> list[dict]:
        resp = await self._get("portfolio/positions")
        return resp.json().get("market_positions", [])

    # ── Trading ─────────────────────────────────────────────────────

    async def place_order(
        self,
        ticker: str,
        side: str,
        count: int,
        price_cents: int,
        order_type: str = "limit",
        **_,
    ) -> dict:
        """Place an order on Kalshi.

        side: 'yes' or 'no'
        """
        body = {
            "ticker": ticker,
            "action": "buy",
            "side": side.lower(),
            "count": count,
            "type": order_type,
        }
        if side.lower() == "yes":
            body["yes_price"] = price_cents
        else:
            body["no_price"] = price_cents

        resp = await self._post("portfolio/orders", body)
        return resp.json()["order"]

    async def sell_position(
        self,
        ticker: str,
        side: str,
        count: int,
        price_cents: int,
        **_,
    ) -> dict:
        """Sell (close) a position by placing a sell order."""
        body = {
            "ticker": ticker,
            "action": "sell",
            "side": side.lower(),
            "count": count,
            "type": "limit",
        }
        if side.lower() == "yes":
            body["yes_price"] = price_cents
        else:
            body["no_price"] = price_cents

        resp = await self._post("portfolio/orders", body)
        return resp.json()["order"]

    async def get_balance(self) -> dict:
        """Get account balance (useful to verify auth works)."""
        resp = await self._get("portfolio/balance")
        return resp.json()


# Singleton
kalshi_client = KalshiClient()
