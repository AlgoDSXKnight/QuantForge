from datetime import date
import logging
from typing import Any, Callable

from app.core.config import settings
from app.market_data.normalizers.market_normalizer import (
    normalize_openalgo_depth,
    normalize_openalgo_history,
    normalize_openalgo_instruments,
    normalize_openalgo_quote,
)
from app.market_data.providers.base import MarketDataProvider
from app.market_data.schemas.market import (
    InstrumentInfo,
    MarketDepth,
    MarketQuote,
    OHLCVCandle,
    ProviderStatus,
)

logger = logging.getLogger(__name__)


class OpenAlgoProviderError(RuntimeError):
    """Raised when OpenAlgo API communication or configuration fails."""


class OpenAlgoProvider(MarketDataProvider):
    """OpenAlgo market data adapter (REST history, quotes, depth, search, and WebSocket)."""

    name = "openalgo"

    def __init__(
        self,
        api_key: str | None = None,
        host: str | None = None,
        ws_url: str | None = None,
        client_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.OPENALGO_API_KEY).strip()
        self.host = (host if host is not None else settings.OPENALGO_HOST).strip()
        self.ws_url = (ws_url if ws_url is not None else settings.OPENALGO_WS_URL).strip()
        self._client_factory = client_factory
        self._client: Any | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.host)

    def _get_client(self) -> Any:
        if not self.is_configured:
            raise OpenAlgoProviderError(
                "OpenAlgo is not configured. Set OPENALGO_API_KEY and OPENALGO_HOST."
            )
        if self._client is None:
            if self._client_factory is not None:
                self._client = self._client_factory(
                    api_key=self.api_key,
                    host=self.host,
                    ws_url=self.ws_url,
                )
            else:
                from openalgo import api as openalgo_api

                self._client = openalgo_api(
                    api_key=self.api_key,
                    host=self.host,
                    ws_url=self.ws_url,
                )
        return self._client

    def get_status(self) -> ProviderStatus:
        capabilities = [
            "historical_ohlcv",
            "intraday_ohlcv",
            "quotes",
            "market_depth",
            "instrument_search",
            "websocket_streaming",
        ]
        limitations = [
            "Does not provide company financial statements or fundamental ratios.",
            "Requires a running OpenAlgo server instance and valid API key.",
        ]
        if not self.is_configured:
            return ProviderStatus(
                provider=self.name,
                configured=False,
                connected=False,
                capabilities=capabilities,
                limitations=limitations,
                message="OPENALGO_API_KEY is not configured.",
            )

        try:
            client = self._get_client()
            resp = client.intervals()
            connected = isinstance(resp, dict) and resp.get("status") != "error"
            return ProviderStatus(
                provider=self.name,
                configured=True,
                connected=connected,
                capabilities=capabilities,
                limitations=limitations,
                message="Connected to OpenAlgo." if connected else "OpenAlgo returned an error.",
            )
        except Exception as exc:
            logger.warning("OpenAlgo status check failed: %s", type(exc).__name__)
            return ProviderStatus(
                provider=self.name,
                configured=True,
                connected=False,
                capabilities=capabilities,
                limitations=limitations,
                message=f"OpenAlgo unreachable: {exc}",
            )

    def fetch_history(
        self,
        symbol: str,
        exchange: str,
        interval: str,
        start_date: date,
        end_date: date,
    ) -> list[OHLCVCandle]:
        client = self._get_client()
        oa_interval = "D" if interval.lower() in {"1d", "d", "day"} else interval
        try:
            raw = client.history(
                symbol=symbol.strip().upper(),
                exchange=exchange.strip().upper(),
                interval=oa_interval,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
            )
        except Exception as exc:
            raise OpenAlgoProviderError(f"OpenAlgo history fetch failed: {exc}") from exc

        if isinstance(raw, dict) and raw.get("status") == "error":
            raise OpenAlgoProviderError(raw.get("message", "OpenAlgo history error"))

        return normalize_openalgo_history(
            raw_data=raw,
            symbol=symbol,
            exchange=exchange,
            interval=interval,
        )

    def fetch_quote(self, symbol: str, exchange: str) -> MarketQuote:
        client = self._get_client()
        try:
            raw = client.quotes(
                symbol=symbol.strip().upper(),
                exchange=exchange.strip().upper(),
            )
        except Exception as exc:
            raise OpenAlgoProviderError(f"OpenAlgo quote fetch failed: {exc}") from exc

        if isinstance(raw, dict) and raw.get("status") == "error":
            raise OpenAlgoProviderError(raw.get("message", "OpenAlgo quote error"))

        return normalize_openalgo_quote(raw, symbol=symbol, exchange=exchange)

    def fetch_depth(self, symbol: str, exchange: str) -> MarketDepth:
        client = self._get_client()
        try:
            raw = client.depth(
                symbol=symbol.strip().upper(),
                exchange=exchange.strip().upper(),
            )
        except Exception as exc:
            raise OpenAlgoProviderError(f"OpenAlgo depth fetch failed: {exc}") from exc

        if isinstance(raw, dict) and raw.get("status") == "error":
            raise OpenAlgoProviderError(raw.get("message", "OpenAlgo depth error"))

        return normalize_openalgo_depth(raw, symbol=symbol, exchange=exchange)

    def search_instruments(self, query: str, exchange: str = "NSE") -> list[InstrumentInfo]:
        client = self._get_client()
        try:
            raw = client.search(
                query=query.strip(),
                exchange=exchange.strip().upper(),
            )
        except Exception as exc:
            raise OpenAlgoProviderError(f"OpenAlgo search failed: {exc}") from exc

        if isinstance(raw, dict) and raw.get("status") == "error":
            raise OpenAlgoProviderError(raw.get("message", "OpenAlgo search error"))

        return normalize_openalgo_instruments(raw, default_exchange=exchange)

    def get_intervals(self) -> list[str]:
        if not self.is_configured:
            return ["1m", "5m", "15m", "30m", "1h", "1d"]
        client = self._get_client()
        resp = client.intervals()
        if isinstance(resp, dict) and "data" in resp:
            data = resp["data"]
            if isinstance(data, dict):
                intervals: list[str] = []
                for group in data.values():
                    if isinstance(group, list):
                        intervals.extend(str(x) for x in group)
                return intervals or ["1m", "5m", "15m", "1h", "1d"]
        return ["1m", "5m", "15m", "30m", "1h", "1d"]

    def subscribe_quotes(
        self,
        instruments: list[dict[str, str]],
        on_data_received: Callable[[dict[str, Any]], None],
    ) -> None:
        """Open WebSocket and subscribe to quote updates (read-only)."""
        client = self._get_client()
        client.connect()
        client.subscribe_quote(instruments, on_data_received=on_data_received)

    def unsubscribe_quotes(self, instruments: list[dict[str, str]]) -> None:
        if self._client is not None:
            self._client.unsubscribe_quote(instruments)
            self._client.disconnect()
