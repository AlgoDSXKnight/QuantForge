from datetime import date, datetime, UTC
import logging
from typing import Any

from app.core.config import settings
from app.market_data.providers.base import MarketDataProvider
from app.market_data.schemas.market import (
    InstrumentInfo,
    MarketQuote,
    OHLCVCandle,
    ProviderStatus,
)

logger = logging.getLogger(__name__)


class FenixProviderError(RuntimeError):
    """Raised when Fenix broker abstraction encounters an error."""


class FenixProvider(MarketDataProvider):
    """
    Fenix adapter for complementary broker abstraction and instrument metadata.

    NOTE: QuantForge scope is strictly market data access & research.
    Order execution methods on Fenix are intentionally NOT exposed.
    """

    name = "fenix"

    def __init__(self, broker_name: str | None = None) -> None:
        self.broker_name = (broker_name or settings.FENIX_BROKER or "paper").strip().lower()
        self._fenix_available = self._check_fenix_installed()

    @staticmethod
    def _check_fenix_installed() -> bool:
        try:
            import fenix  # noqa: F401
            return True
        except ImportError:
            return False

    def get_status(self) -> ProviderStatus:
        capabilities = [
            "broker_abstraction",
            "instrument_metadata",
            "paper_simulation_vocab",
        ]
        limitations = [
            "Fenix does not provide multi-year historical OHLCV candles or fundamental statements.",
            "Fenix-Pro WebSocket streaming requires external broker credentials and Fenix-Pro package.",
            "Order execution is disabled in QuantForge (research-only scope).",
        ]
        configured = self._fenix_available and bool(self.broker_name)
        return ProviderStatus(
            provider=self.name,
            configured=configured,
            connected=self._fenix_available and self.broker_name == "paper",
            capabilities=capabilities,
            limitations=limitations,
            message=(
                f"Fenix library available (mode={self.broker_name}; read-only)."
                if self._fenix_available
                else "Fenix package is not installed."
            ),
        )

    def fetch_history(
        self,
        symbol: str,
        exchange: str,
        interval: str,
        start_date: date,
        end_date: date,
    ) -> list[OHLCVCandle]:
        raise NotImplementedError(
            "Fenix does not provide historical OHLCV candles; use OpenAlgoProvider for historical data."
        )

    def fetch_quote(self, symbol: str, exchange: str) -> MarketQuote:
        if not self._fenix_available:
            raise FenixProviderError("Fenix package is not installed.")
        if self.broker_name == "paper":
            raise FenixProviderError(
                "Fenix paper mode requires a connected broker or OpenAlgo feed for live quotes."
            )
        raise FenixProviderError(
            f"Live quote via Fenix broker '{self.broker_name}' requires authenticated session credentials."
        )

    def search_instruments(self, query: str, exchange: str = "NSE") -> list[InstrumentInfo]:
        if not self._fenix_available:
            return []
        try:
            from fenix import Exchange as FenixExchange
            exch_upper = exchange.strip().upper()
            valid_exchanges = {
                getattr(FenixExchange, attr)
                for attr in dir(FenixExchange)
                if not attr.startswith("_")
            }
            if exch_upper not in valid_exchanges:
                return []
        except Exception as exc:
            logger.debug("Fenix exchange check skipped: %s", exc)
        return []
