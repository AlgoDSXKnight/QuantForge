from abc import ABC, abstractmethod
from datetime import date

from app.market_data.schemas.market import (
    InstrumentInfo,
    MarketDepth,
    MarketQuote,
    OHLCVCandle,
    ProviderStatus,
)


class MarketDataProvider(ABC):
    """Abstract provider-independent market data interface (read-only market access)."""

    name: str

    @abstractmethod
    def get_status(self) -> ProviderStatus:
        """Return configuration and connectivity status."""

    @abstractmethod
    def fetch_history(
        self,
        symbol: str,
        exchange: str,
        interval: str,
        start_date: date,
        end_date: date,
    ) -> list[OHLCVCandle]:
        """Fetch historical or intraday OHLCV candles."""

    @abstractmethod
    def fetch_quote(self, symbol: str, exchange: str) -> MarketQuote:
        """Fetch latest market quote."""

    def fetch_depth(self, symbol: str, exchange: str) -> MarketDepth:
        """Fetch Level-2 market depth where supported."""
        raise NotImplementedError(f"{self.name} does not support market depth.")

    def search_instruments(self, query: str, exchange: str = "NSE") -> list[InstrumentInfo]:
        """Search instruments by query string."""
        raise NotImplementedError(f"{self.name} does not support instrument search.")

    def get_intervals(self) -> list[str]:
        """Return supported candle intervals."""
        return ["1d"]
