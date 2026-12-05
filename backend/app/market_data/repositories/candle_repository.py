from datetime import UTC, datetime
from typing import Sequence

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.market_data.models.candle import MarketCandle
from app.market_data.schemas.market import OHLCVCandle
from app.market_data.validators.ohlcv_validator import ensure_utc


class CandleRepository:
    """PostgreSQL repository for provider-independent OHLCV candles."""

    def upsert_candles(self, db: Session, candles: Sequence[OHLCVCandle]) -> int:
        """Insert new candles and skip/update duplicates by unique key."""
        if not candles:
            return 0

        inserted = 0
        for c in candles:
            ts = ensure_utc(c.timestamp)
            existing = db.scalar(
                select(MarketCandle).where(
                    and_(
                        MarketCandle.symbol == c.symbol,
                        MarketCandle.exchange == c.exchange,
                        MarketCandle.interval == c.interval,
                        MarketCandle.timestamp == ts,
                        MarketCandle.provider == c.provider,
                    )
                )
            )
            if existing is None:
                db.add(
                    MarketCandle(
                        symbol=c.symbol,
                        exchange=c.exchange,
                        timestamp=ts,
                        open=c.open,
                        high=c.high,
                        low=c.low,
                        close=c.close,
                        volume=c.volume,
                        interval=c.interval,
                        provider=c.provider,
                        source_timestamp=ensure_utc(c.source_timestamp) if c.source_timestamp else None,
                        retrieval_timestamp=ensure_utc(c.retrieval_timestamp),
                    )
                )
                inserted += 1
            else:
                existing.open = c.open
                existing.high = c.high
                existing.low = c.low
                existing.close = c.close
                existing.volume = c.volume
                existing.retrieval_timestamp = datetime.now(UTC)

        db.commit()
        return inserted

    def get_candles(
        self,
        db: Session,
        symbol: str,
        exchange: str = "NSE",
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 1000,
    ) -> list[MarketCandle]:
        stmt = select(MarketCandle).where(
            MarketCandle.symbol == symbol.strip().upper(),
            MarketCandle.exchange == exchange.strip().upper(),
            MarketCandle.interval == interval,
        )
        if start is not None:
            stmt = stmt.where(MarketCandle.timestamp >= ensure_utc(start))
        if end is not None:
            stmt = stmt.where(MarketCandle.timestamp <= ensure_utc(end))
        stmt = stmt.order_by(MarketCandle.timestamp.asc()).limit(limit)
        return list(db.scalars(stmt).all())

    def get_latest_close(self, db: Session, symbol: str, exchange: str = "NSE") -> float | None:
        stmt = (
            select(MarketCandle.close)
            .where(
                MarketCandle.symbol == symbol.strip().upper(),
                MarketCandle.exchange == exchange.strip().upper(),
            )
            .order_by(MarketCandle.timestamp.desc())
            .limit(1)
        )
        return db.scalar(stmt)
