from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.market_data.providers.openalgo.client import OpenAlgoProviderError
from app.market_data.schemas.market import (
    FundamentalMetrics,
    InstrumentInfo,
    MarketDepth,
    MarketQuote,
    OHLCVCandle,
    ProviderStatus,
)
from app.market_data.services.unified_market_service import UnifiedMarketDataService
from app.models.user import User

router = APIRouter(prefix="/market-data", tags=["Market Data"])
_service = UnifiedMarketDataService()


class HistoryIngestRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=40)
    exchange: str = Field(default="NSE", min_length=1, max_length=20)
    interval: str = Field(default="1d", min_length=1, max_length=10)
    start_date: date
    end_date: date


@router.get("/providers/status", response_model=list[ProviderStatus])
def providers_status(current_user: User = Depends(get_current_user)):
    return _service.get_providers_status()


@router.get("/intervals", response_model=list[str])
def supported_intervals(current_user: User = Depends(get_current_user)):
    return _service.get_supported_intervals()


@router.get("/search", response_model=list[InstrumentInfo])
def search_instruments(
    query: str = Query(min_length=1),
    exchange: str = Query(default="NSE"),
    current_user: User = Depends(get_current_user),
):
    try:
        return _service.search_instruments(query=query, exchange=exchange)
    except OpenAlgoProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/quotes", response_model=MarketQuote)
def get_quote(
    symbol: str = Query(min_length=1),
    exchange: str = Query(default="NSE"),
    current_user: User = Depends(get_current_user),
):
    try:
        return _service.get_quote(symbol=symbol, exchange=exchange)
    except OpenAlgoProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/depth", response_model=MarketDepth)
def get_depth(
    symbol: str = Query(min_length=1),
    exchange: str = Query(default="NSE"),
    current_user: User = Depends(get_current_user),
):
    try:
        return _service.get_depth(symbol=symbol, exchange=exchange)
    except OpenAlgoProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/history/ingest")
def ingest_history(
    payload: HistoryIngestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return _service.ingest_history(
            db=db,
            symbol=payload.symbol,
            exchange=payload.exchange,
            interval=payload.interval,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
    except OpenAlgoProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/history", response_model=list[OHLCVCandle])
def get_stored_history(
    symbol: str = Query(min_length=1),
    exchange: str = Query(default="NSE"),
    interval: str = Query(default="1d"),
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    limit: int = Query(default=1000, ge=1, le=5000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _service.get_stored_history(
        db=db,
        symbol=symbol,
        exchange=exchange,
        interval=interval,
        start=start,
        end=end,
        limit=limit,
    )


@router.get("/fundamentals", response_model=FundamentalMetrics)
def get_fundamentals(
    symbol: str = Query(min_length=1),
    exchange: str = Query(default="NSE"),
    current_user: User = Depends(get_current_user),
):
    return _service.get_fundamentals(symbol=symbol, exchange=exchange)
