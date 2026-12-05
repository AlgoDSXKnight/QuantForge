from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.backtesting.engine import BacktestConfig, run_backtest
from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.market_data.repositories.candle_repository import CandleRepository
from app.models.user import User

router = APIRouter(prefix="/backtest", tags=["Backtesting"])
_candle_repo = CandleRepository()


class BarInput(BaseModel):
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class BacktestRequest(BaseModel):
    symbol: str | None = None
    exchange: str = "NSE"
    interval: str = "1d"
    bars: list[BarInput] | None = None
    strategy: str = Field(default="sma_crossover")
    initial_capital: float = Field(default=100_000.0, gt=0)
    position_size_pct: float = Field(default=1.0, gt=0, le=1.0)
    commission_pct: float = Field(default=0.001, ge=0, le=0.1)
    slippage_pct: float = Field(default=0.0005, ge=0, le=0.1)
    stop_loss_pct: float | None = Field(default=None, gt=0, lt=1.0)
    take_profit_pct: float | None = Field(default=None, gt=0)
    fast_period: int = Field(default=10, ge=2)
    slow_period: int = Field(default=20, ge=3)
    rsi_period: int = Field(default=14, ge=2)
    rsi_oversold: float = Field(default=30.0, gt=0, lt=100)
    rsi_overbought: float = Field(default=70.0, gt=0, lt=100)
    bb_period: int = Field(default=20, ge=2)
    bb_std: float = Field(default=2.0, gt=0)


@router.post("/run")
def execute_backtest(
    payload: BacktestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    if payload.bars:
        df = pd.DataFrame([b.model_dump() for b in payload.bars])
    elif payload.symbol:
        candles = _candle_repo.get_candles(
            db=db,
            symbol=payload.symbol,
            exchange=payload.exchange,
            interval=payload.interval,
            limit=2000,
        )
        if not candles:
            raise HTTPException(
                status_code=404,
                detail=f"No stored candles found for {payload.symbol.upper()} ({payload.interval}).",
            )
        df = pd.DataFrame(
            [
                {
                    "timestamp": c.timestamp.isoformat(),
                    "open": c.open,
                    "high": c.high,
                    "low": c.low,
                    "close": c.close,
                    "volume": c.volume,
                }
                for c in candles
            ]
        )
    else:
        raise HTTPException(status_code=400, detail="Provide either 'bars' or 'symbol'.")

    cfg = BacktestConfig(
        strategy=payload.strategy,
        initial_capital=payload.initial_capital,
        position_size_pct=payload.position_size_pct,
        commission_pct=payload.commission_pct,
        slippage_pct=payload.slippage_pct,
        stop_loss_pct=payload.stop_loss_pct,
        take_profit_pct=payload.take_profit_pct,
        fast_period=payload.fast_period,
        slow_period=payload.slow_period,
        rsi_period=payload.rsi_period,
        rsi_oversold=payload.rsi_oversold,
        rsi_overbought=payload.rsi_overbought,
        bb_period=payload.bb_period,
        bb_std=payload.bb_std,
    )
    return run_backtest(df, cfg)
