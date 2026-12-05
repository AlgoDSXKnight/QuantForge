from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.market_data.repositories.candle_repository import CandleRepository
from app.ml.pipeline import list_models, predict_latest, train_and_evaluate
from app.models.user import User

router = APIRouter(prefix="/ml", tags=["Machine Learning"])
_candle_repo = CandleRepository()


class MLBarInput(BaseModel):
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class MLTrainRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=40)
    exchange: str = "NSE"
    interval: str = "1d"
    model_type: str = "random_forest"
    task_type: str = "regression"
    train_ratio: float = Field(default=0.8, ge=0.5, le=0.9)
    bars: list[MLBarInput] | None = None


class MLPredictRequest(BaseModel):
    model_id: str
    symbol: str | None = None
    exchange: str = "NSE"
    interval: str = "1d"
    bars: list[MLBarInput] | None = None


def _load_df(
    db: Session,
    symbol: str | None,
    exchange: str,
    interval: str,
    bars: list[MLBarInput] | None,
) -> pd.DataFrame:
    if bars:
        return pd.DataFrame([b.model_dump() for b in bars])
    if symbol:
        candles = _candle_repo.get_candles(
            db=db,
            symbol=symbol,
            exchange=exchange,
            interval=interval,
            limit=2000,
        )
        if not candles:
            raise HTTPException(
                status_code=404,
                detail=f"No stored candles found for {symbol.upper()} ({interval}).",
            )
        return pd.DataFrame(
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
    raise HTTPException(status_code=400, detail="Provide either 'bars' or 'symbol'.")


@router.post("/train")
def train_model(
    payload: MLTrainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    df = _load_df(db, payload.symbol, payload.exchange, payload.interval, payload.bars)
    return train_and_evaluate(
        df=df,
        symbol=payload.symbol,
        model_type=payload.model_type,
        task_type=payload.task_type,
        train_ratio=payload.train_ratio,
    )


@router.post("/predict")
def predict_model(
    payload: MLPredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    df = _load_df(db, payload.symbol, payload.exchange, payload.interval, payload.bars)
    try:
        return predict_latest(df=df, model_id=payload.model_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/models")
def get_models(current_user: User = Depends(get_current_user)) -> list[dict[str, Any]]:
    return list_models()
