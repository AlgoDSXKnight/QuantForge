from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock

import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.market_data.models.candle import MarketCandle
from app.market_data.normalizers.market_normalizer import (
    normalize_openalgo_depth,
    normalize_openalgo_history,
    normalize_openalgo_instruments,
    normalize_openalgo_quote,
)
from app.market_data.providers.fenix.client import FenixProvider
from app.market_data.providers.openalgo.client import OpenAlgoProvider, OpenAlgoProviderError
from app.market_data.repositories.candle_repository import CandleRepository
from app.market_data.schemas.market import OHLCVCandle
from app.market_data.services.unified_market_service import UnifiedMarketDataService
from app.market_data.validators.ohlcv_validator import validate_and_clean_candles


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine, tables=[MarketCandle.__table__])
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with SessionLocal() as session:
        yield session
    Base.metadata.drop_all(engine, tables=[MarketCandle.__table__])
    engine.dispose()


def test_validator_cleans_duplicates_invalid_and_sorts():
    t0 = datetime(2026, 1, 2, 9, 15, tzinfo=UTC)
    t1 = t0 + timedelta(minutes=5)
    t3 = t0 + timedelta(minutes=15)  # gap at +10m

    candles = [
        OHLCVCandle(
            symbol="reliance",
            exchange="nse",
            timestamp=t3,
            open=100,
            high=105,
            low=99,
            close=102,
            volume=500,
            interval="5m",
            provider="openalgo",
        ),
        OHLCVCandle(
            symbol="RELIANCE",
            exchange="NSE",
            timestamp=t0,
            open=100,
            high=102,
            low=98,
            close=101,
            volume=300,
            interval="5m",
            provider="openalgo",
        ),
        # Duplicate of t0
        OHLCVCandle(
            symbol="RELIANCE",
            exchange="NSE",
            timestamp=t0,
            open=100,
            high=103,
            low=98,
            close=102,
            volume=350,
            interval="5m",
            provider="openalgo",
        ),
        # Invalid OHLC (high < open)
        OHLCVCandle(
            symbol="RELIANCE",
            exchange="NSE",
            timestamp=t1,
            open=105,
            high=101,
            low=99,
            close=100,
            volume=100,
            interval="5m",
            provider="openalgo",
        ),
    ]

    report = validate_and_clean_candles(candles)
    assert len(report.valid_candles) == 2
    assert report.dropped_invalid == 1
    assert report.duplicates_removed == 1
    assert report.gaps_detected == 1
    assert report.reordered is True
    assert report.valid_candles[0].timestamp == t0
    assert report.valid_candles[0].close == 102


def test_openalgo_normalizers():
    df = pd.DataFrame(
        [
            {"timestamp": "2026-01-01T09:15:00Z", "open": 100.0, "high": 105.0, "low": 99.0, "close": 104.0, "volume": 1000}
        ]
    )
    candles = normalize_openalgo_history(df, "INFY", "NSE", "1d")
    assert len(candles) == 1
    assert candles[0].symbol == "INFY"
    assert candles[0].close == 104.0

    quote = normalize_openalgo_quote({"data": {"ltp": 1985.5, "prev_close": 1950.0, "volume": 12000}}, "INFY", "NSE")
    assert quote.ltp == 1985.5
    assert quote.change == pytest.approx(35.5)

    depth = normalize_openalgo_depth(
        {"data": {"bids": [{"price": 1985.0, "quantity": 50, "orders": 2}], "asks": [{"price": 1985.5, "quantity": 40}]}},
        "INFY",
        "NSE",
    )
    assert len(depth.bids) == 1
    assert depth.bids[0].price == 1985.0

    instruments = normalize_openalgo_instruments({"data": [{"symbol": "INFY", "name": "Infosys Ltd", "exchange": "NSE"}]})
    assert len(instruments) == 1
    assert instruments[0].symbol == "INFY"


def test_openalgo_provider_mocked_and_persistence(db_session):
    mock_client = MagicMock()
    mock_client.intervals.return_value = {"status": "success", "data": {"minutes": ["1m", "5m"], "days": ["D"]}}
    mock_client.history.return_value = pd.DataFrame(
        [
            {"timestamp": "2026-01-01T00:00:00Z", "open": 100, "high": 110, "low": 95, "close": 108, "volume": 1000},
            {"timestamp": "2026-01-02T00:00:00Z", "open": 108, "high": 112, "low": 106, "close": 111, "volume": 1200},
        ]
    )
    mock_client.quotes.return_value = {"status": "success", "data": {"ltp": 111.5}}

    provider = OpenAlgoProvider(
        api_key="test_key",
        host="http://127.0.0.1:5000",
        client_factory=lambda **kwargs: mock_client,
    )
    service = UnifiedMarketDataService(
        openalgo_provider=provider,
        fenix_provider=FenixProvider(),
        candle_repo=CandleRepository(),
    )

    summary = service.ingest_history(
        db=db_session,
        symbol="RELIANCE",
        exchange="NSE",
        interval="1d",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
    )
    assert summary["inserted_count"] == 2
    assert summary["valid_count"] == 2

    # Re-ingest same data should not duplicate rows
    summary_again = service.ingest_history(
        db=db_session,
        symbol="RELIANCE",
        exchange="NSE",
        interval="1d",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
    )
    assert summary_again["inserted_count"] == 0

    stored = service.get_stored_history(db=db_session, symbol="RELIANCE", exchange="NSE", interval="1d")
    assert len(stored) == 2
    assert stored[-1].close == 111.0


def test_openalgo_unconfigured_raises():
    provider = OpenAlgoProvider(api_key="", host="http://127.0.0.1:5000")
    status = provider.get_status()
    assert status.configured is False
    assert status.connected is False
    with pytest.raises(OpenAlgoProviderError):
        provider.fetch_quote("INFY", "NSE")


def test_fundamentals_distinguish_unavailable_from_zero():
    service = UnifiedMarketDataService()
    fund = service.get_fundamentals("INFY", "NSE")
    assert fund.data_available is False
    assert fund.pe_ratio is None
    assert fund.roe is None
    assert fund.limitation_note is not None
