from datetime import UTC, date, datetime
import logging
from typing import Any

from sqlalchemy.orm import Session

from app.market_data.providers.fenix.client import FenixProvider
from app.market_data.providers.openalgo.client import OpenAlgoProvider, OpenAlgoProviderError
from app.market_data.repositories.candle_repository import CandleRepository
from app.market_data.schemas.market import (
    FundamentalMetrics,
    InstrumentInfo,
    MarketDepth,
    MarketQuote,
    OHLCVCandle,
    ProviderStatus,
)
from app.market_data.validators.ohlcv_validator import ValidationReport, validate_and_clean_candles

logger = logging.getLogger(__name__)


class UnifiedMarketDataService:
    """Provider-independent market data service backed by OpenAlgo, Fenix, and PostgreSQL."""

    def __init__(
        self,
        openalgo_provider: OpenAlgoProvider | None = None,
        fenix_provider: FenixProvider | None = None,
        candle_repo: CandleRepository | None = None,
    ) -> None:
        self.openalgo = openalgo_provider or OpenAlgoProvider()
        self.fenix = fenix_provider or FenixProvider()
        self.repo = candle_repo or CandleRepository()

    def get_providers_status(self) -> list[ProviderStatus]:
        return [
            self.openalgo.get_status(),
            self.fenix.get_status(),
        ]

    def get_supported_intervals(self) -> list[str]:
        return self.openalgo.get_intervals()

    def search_instruments(self, query: str, exchange: str = "NSE") -> list[InstrumentInfo]:
        if self.openalgo.is_configured:
            return self.openalgo.search_instruments(query=query, exchange=exchange)
        return self.fenix.search_instruments(query=query, exchange=exchange)

    def get_quote(self, symbol: str, exchange: str = "NSE") -> MarketQuote:
        return self.openalgo.fetch_quote(symbol=symbol, exchange=exchange)

    def get_depth(self, symbol: str, exchange: str = "NSE") -> MarketDepth:
        return self.openalgo.fetch_depth(symbol=symbol, exchange=exchange)

    def ingest_history(
        self,
        db: Session,
        symbol: str,
        exchange: str,
        interval: str,
        start_date: date,
        end_date: date,
    ) -> dict[str, Any]:
        if start_date >= end_date:
            raise ValueError("start_date must be before end_date.")

        raw_candles = self.openalgo.fetch_history(
            symbol=symbol,
            exchange=exchange,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
        )
        report: ValidationReport = validate_and_clean_candles(raw_candles)
        inserted = self.repo.upsert_candles(db, report.valid_candles)

        return {
            "symbol": symbol.strip().upper(),
            "exchange": exchange.strip().upper(),
            "interval": interval,
            "provider": self.openalgo.name,
            "fetched_count": len(raw_candles),
            "valid_count": len(report.valid_candles),
            "inserted_count": inserted,
            "dropped_invalid": report.dropped_invalid,
            "duplicates_removed": report.duplicates_removed,
            "gaps_detected": report.gaps_detected,
            "reordered": report.reordered,
        }

    def get_stored_history(
        self,
        db: Session,
        symbol: str,
        exchange: str = "NSE",
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 1000,
    ) -> list[OHLCVCandle]:
        rows = self.repo.get_candles(
            db=db,
            symbol=symbol,
            exchange=exchange,
            interval=interval,
            start=start,
            end=end,
            limit=limit,
        )
        return [
            OHLCVCandle(
                symbol=r.symbol,
                exchange=r.exchange,
                timestamp=r.timestamp,
                open=r.open,
                high=r.high,
                low=r.low,
                close=r.close,
                volume=r.volume,
                interval=r.interval,
                provider=r.provider,
                source_timestamp=r.source_timestamp,
                retrieval_timestamp=r.retrieval_timestamp,
            )
            for r in rows
        ]

    def get_fundamentals(self, symbol: str, exchange: str = "NSE") -> FundamentalMetrics:
        """
        Return fundamental metrics for a symbol.

        OpenAlgo and Fenix are broker/market-feed APIs and do not provide
        income statements, balance sheets, cash flows, or financial ratios.
        We explicitly mark unavailable fields as None rather than fabricating data.
        """
        return FundamentalMetrics(
            symbol=symbol.strip().upper(),
            exchange=exchange.strip().upper(),
            provider="openalgo/fenix",
            data_available=False,
            limitation_note=(
                "Fundamental statements (income, balance sheet, cash flow, quarterly results) "
                "and financial ratios (P/E, P/B, ROE, ROCE, Debt-to-Equity) are not provided by "
                "OpenAlgo or Fenix. All unavailable metrics are returned as null."
            ),
            retrieved_at=datetime.now(UTC),
        )
