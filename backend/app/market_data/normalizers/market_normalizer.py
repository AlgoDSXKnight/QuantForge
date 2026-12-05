from datetime import UTC, datetime
from typing import Any

import pandas as pd

from app.market_data.schemas.market import (
    DepthLevel,
    InstrumentInfo,
    MarketDepth,
    MarketQuote,
    OHLCVCandle,
)
from app.market_data.validators.ohlcv_validator import ensure_utc


def _parse_timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        return ensure_utc(value)
    if isinstance(value, (int, float)):
        # Handle epoch seconds vs milliseconds
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=UTC)
    if isinstance(value, str):
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return ensure_utc(dt)
    if hasattr(value, "to_pydatetime"):
        return ensure_utc(value.to_pydatetime())
    raise ValueError(f"Unsupported timestamp format: {value!r}")


def normalize_openalgo_history(
    raw_data: pd.DataFrame | dict[str, Any] | list[dict[str, Any]],
    symbol: str,
    exchange: str,
    interval: str,
) -> list[OHLCVCandle]:
    """Normalize OpenAlgo history response (DataFrame or JSON dict/list) into OHLCVCandle list."""
    now = datetime.now(UTC)
    sym = symbol.strip().upper()
    exch = exchange.strip().upper()

    if isinstance(raw_data, dict):
        records = raw_data.get("data", [])
    elif isinstance(raw_data, pd.DataFrame):
        if raw_data.empty:
            return []
        df = raw_data.copy()
        if df.index.name in {"timestamp", "datetime", "date", "Date", "Datetime"} or isinstance(
            df.index, pd.DatetimeIndex
        ):
            df = df.reset_index()
        records = df.to_dict(orient="records")
    elif isinstance(raw_data, list):
        records = raw_data
    else:
        return []

    candles: list[OHLCVCandle] = []
    for row in records:
        lower = {str(k).lower(): v for k, v in row.items()}
        ts_val = (
            lower.get("timestamp")
            or lower.get("datetime")
            or lower.get("date")
            or lower.get("time")
        )
        if ts_val is None:
            continue
        ts = _parse_timestamp(ts_val)
        candles.append(
            OHLCVCandle(
                symbol=sym,
                exchange=exch,
                timestamp=ts,
                open=float(lower["open"]),
                high=float(lower["high"]),
                low=float(lower["low"]),
                close=float(lower["close"]),
                volume=float(lower.get("volume", 0.0) or 0.0),
                interval=interval,
                provider="openalgo",
                source_timestamp=ts,
                retrieval_timestamp=now,
            )
        )
    return candles


def normalize_openalgo_quote(
    raw_data: dict[str, Any],
    symbol: str,
    exchange: str,
) -> MarketQuote:
    data = raw_data.get("data", raw_data) if isinstance(raw_data, dict) else {}
    ltp = float(data.get("ltp") or data.get("last_price") or data.get("close") or 0.0)
    prev_close = data.get("prev_close")
    change = data.get("change")
    change_pct = data.get("change_percent")
    if change is None and prev_close is not None and float(prev_close) > 0:
        change = ltp - float(prev_close)
        change_pct = (change / float(prev_close)) * 100.0

    ts_raw = data.get("timestamp") or data.get("ltt")
    src_ts = _parse_timestamp(ts_raw) if ts_raw is not None else None

    return MarketQuote(
        symbol=symbol.strip().upper(),
        exchange=exchange.strip().upper(),
        ltp=ltp,
        open=float(data["open"]) if data.get("open") is not None else None,
        high=float(data["high"]) if data.get("high") is not None else None,
        low=float(data["low"]) if data.get("low") is not None else None,
        close=float(data["close"]) if data.get("close") is not None else None,
        prev_close=float(prev_close) if prev_close is not None else None,
        volume=float(data["volume"]) if data.get("volume") is not None else None,
        change=float(change) if change is not None else None,
        change_percent=float(change_pct) if change_pct is not None else None,
        provider="openalgo",
        source_timestamp=src_ts,
    )


def normalize_openalgo_depth(
    raw_data: dict[str, Any],
    symbol: str,
    exchange: str,
) -> MarketDepth:
    data = raw_data.get("data", raw_data) if isinstance(raw_data, dict) else {}
    bids = [
        DepthLevel(
            price=float(b.get("price", 0.0)),
            quantity=int(b.get("quantity", 0)),
            orders=int(b["orders"]) if b.get("orders") is not None else None,
        )
        for b in data.get("bids", [])
    ]
    asks = [
        DepthLevel(
            price=float(a.get("price", 0.0)),
            quantity=int(a.get("quantity", 0)),
            orders=int(a["orders"]) if a.get("orders") is not None else None,
        )
        for a in data.get("asks", [])
    ]
    return MarketDepth(
        symbol=symbol.strip().upper(),
        exchange=exchange.strip().upper(),
        bids=bids,
        asks=asks,
        total_buy_quantity=data.get("totalbuyqty"),
        total_sell_quantity=data.get("totalsellqty"),
        provider="openalgo",
    )


def normalize_openalgo_instruments(
    raw_data: dict[str, Any] | list[dict[str, Any]],
    default_exchange: str = "NSE",
) -> list[InstrumentInfo]:
    rows = raw_data.get("data", []) if isinstance(raw_data, dict) else raw_data
    results: list[InstrumentInfo] = []
    for row in rows or []:
        results.append(
            InstrumentInfo(
                symbol=str(row.get("symbol") or row.get("tradingsymbol") or "").upper(),
                name=str(row.get("name") or row.get("symbol") or ""),
                exchange=str(row.get("exchange") or default_exchange).upper(),
                asset_type=str(row.get("instrumenttype") or row.get("asset_type") or "EQUITY").upper(),
                token=str(row["token"]) if row.get("token") is not None else None,
                lot_size=int(row["lotsize"]) if row.get("lotsize") is not None else None,
                tick_size=float(row["tick_size"]) if row.get("tick_size") is not None else None,
                provider="openalgo",
            )
        )
    return [r for r in results if r.symbol]
