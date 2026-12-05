from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import math
from typing import Sequence

from app.market_data.schemas.market import OHLCVCandle

INTERVAL_DELTAS: dict[str, timedelta] = {
    "1m": timedelta(minutes=1),
    "3m": timedelta(minutes=3),
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "30m": timedelta(minutes=30),
    "1h": timedelta(hours=1),
    "1d": timedelta(days=1),
    "D": timedelta(days=1),
}


@dataclass(frozen=True)
class ValidationReport:
    valid_candles: list[OHLCVCandle]
    dropped_invalid: int
    duplicates_removed: int
    gaps_detected: int
    reordered: bool


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive or offset datetimes to UTC."""
    if dt.tzinfo is None or dt.utcoffset() is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def is_valid_ohlcv(candle: OHLCVCandle) -> bool:
    """Verify finite values, positive prices, valid OHLC bounds, and non-negative volume."""
    values = (candle.open, candle.high, candle.low, candle.close, candle.volume)
    if any(not math.isfinite(v) for v in values):
        return False
    if min(candle.open, candle.high, candle.low, candle.close) <= 0:
        return False
    if candle.volume < 0:
        return False
    if candle.high < max(candle.open, candle.close):
        return False
    if candle.low > min(candle.open, candle.close):
        return False
    if candle.high < candle.low:
        return False
    return True


def validate_and_clean_candles(candles: Sequence[OHLCVCandle]) -> ValidationReport:
    """
    Validate OHLCV candles:
    - Drop invalid OHLCV rows
    - Normalize timestamps to UTC
    - Deduplicate by (symbol, exchange, interval, timestamp, provider) keeping latest
    - Sort chronologically
    - Detect gaps for intraday/daily intervals
    """
    dropped_invalid = 0
    deduped: dict[tuple[str, str, str, datetime, str], OHLCVCandle] = {}
    duplicates_removed = 0

    raw_timestamps: list[datetime] = []

    for c in candles:
        utc_ts = ensure_utc(c.timestamp)
        src_ts = ensure_utc(c.source_timestamp) if c.source_timestamp else None
        ret_ts = ensure_utc(c.retrieval_timestamp)
        normalized = c.model_copy(
            update={
                "symbol": c.symbol.strip().upper(),
                "exchange": c.exchange.strip().upper(),
                "timestamp": utc_ts,
                "source_timestamp": src_ts,
                "retrieval_timestamp": ret_ts,
            }
        )

        if not is_valid_ohlcv(normalized):
            dropped_invalid += 1
            continue

        key = (
            normalized.symbol,
            normalized.exchange,
            normalized.interval,
            normalized.timestamp,
            normalized.provider,
        )
        if key in deduped:
            duplicates_removed += 1
        else:
            raw_timestamps.append(normalized.timestamp)
        deduped[key] = normalized

    sorted_candles = sorted(deduped.values(), key=lambda x: x.timestamp)
    reordered = raw_timestamps != [c.timestamp for c in sorted_candles]

    gaps_detected = 0
    if len(sorted_candles) > 1:
        expected_delta = INTERVAL_DELTAS.get(sorted_candles[0].interval)
        if expected_delta is not None and expected_delta < timedelta(days=1):
            for prev, curr in zip(sorted_candles, sorted_candles[1:]):
                diff = curr.timestamp - prev.timestamp
                # Flag gaps within same trading day (diff > expected_delta and < 6 hours)
                if expected_delta < diff < timedelta(hours=6):
                    gaps_detected += 1

    return ValidationReport(
        valid_candles=sorted_candles,
        dropped_invalid=dropped_invalid,
        duplicates_removed=duplicates_removed,
        gaps_detected=gaps_detected,
        reordered=reordered,
    )
