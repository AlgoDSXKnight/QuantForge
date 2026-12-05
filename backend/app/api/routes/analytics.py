from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.analytics.portfolio import (
    annualized_return,
    annualized_volatility,
    compute_returns,
    correlation_matrix,
    max_drawdown,
    portfolio_beta,
    risk_exposure_summary,
    sharpe_ratio,
    sortino_ratio,
)
from app.analytics.technical import compute_all_indicators
from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.market_data.repositories.candle_repository import CandleRepository
from app.models.portfolio import Portfolio
from app.models.transaction import Transaction
from app.models.user import User
from app.services.portfolio_calculation_service import calculate_holdings

router = APIRouter(prefix="/analytics", tags=["Quantitative Analytics"])
_candle_repo = CandleRepository()


class OHLCVBarInput(BaseModel):
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class TechnicalAnalysisRequest(BaseModel):
    symbol: str | None = None
    exchange: str = "NSE"
    interval: str = "1d"
    bars: list[OHLCVBarInput] | None = None


class PortfolioMetricsRequest(BaseModel):
    portfolio_prices: list[float] = Field(min_length=2)
    benchmark_prices: list[float] | None = None
    asset_returns: dict[str, list[float]] = Field(default_factory=dict)
    weights: dict[str, float] = Field(default_factory=dict)
    risk_free_rate: float = 0.06
    periods_per_year: int = 252


@router.post("/technical")
def compute_technical_indicators(
    payload: TechnicalAnalysisRequest,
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
            limit=1000,
        )
        if not candles:
            raise HTTPException(
                status_code=404,
                detail=f"No stored market candles found for {payload.symbol.upper()} ({payload.interval}).",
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

    enriched = compute_all_indicators(df)
    # Replace NaN with None for clean JSON serialization
    records = enriched.where(pd.notna(enriched), None).to_dict(orient="records")
    return {
        "symbol": payload.symbol.upper() if payload.symbol else "CUSTOM",
        "interval": payload.interval,
        "count": len(records),
        "latest": records[-1] if records else None,
        "series": records,
    }


@router.post("/portfolio/metrics")
def compute_portfolio_metrics(
    payload: PortfolioMetricsRequest,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    returns = compute_returns(payload.portfolio_prices)
    ann_ret = annualized_return(returns, payload.periods_per_year)
    ann_vol = annualized_volatility(returns, payload.periods_per_year)
    sharpe = sharpe_ratio(returns, payload.risk_free_rate, payload.periods_per_year)
    sortino = sortino_ratio(returns, payload.risk_free_rate, payload.periods_per_year)
    dd_abs, dd_pct = max_drawdown(payload.portfolio_prices)

    beta = None
    if payload.benchmark_prices and len(payload.benchmark_prices) >= 2:
        bench_returns = compute_returns(payload.benchmark_prices)
        beta = portfolio_beta(returns, bench_returns)

    corr = correlation_matrix(payload.asset_returns)
    exposure = risk_exposure_summary(payload.weights)

    return {
        "annualized_return_percent": round(ann_ret * 100.0, 2),
        "annualized_volatility_percent": round(ann_vol * 100.0, 2),
        "sharpe_ratio": round(sharpe, 4) if sharpe is not None else None,
        "sortino_ratio": round(sortino, 4) if sortino is not None else None,
        "max_drawdown_absolute": round(dd_abs, 4),
        "max_drawdown_percent": round(dd_pct, 2),
        "beta": round(beta, 4) if beta is not None else None,
        "correlation_matrix": corr,
        "risk_exposure": exposure,
    }


@router.get("/portfolio/{portfolio_id}/risk")
def get_portfolio_risk_analytics(
    portfolio_id: int,
    exchange: str = Query(default="NSE"),
    risk_free_rate: float = Query(default=0.06),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    portfolio = db.get(Portfolio, portfolio_id)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    if portfolio.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    transactions = (
        db.query(Transaction)
        .filter(Transaction.portfolio_id == portfolio_id)
        .order_by(Transaction.transaction_date, Transaction.id)
        .all()
    )
    holdings = calculate_holdings(transactions)
    if not holdings:
        return {
            "portfolio_id": portfolio_id,
            "portfolio_name": portfolio.name,
            "data_available": False,
            "message": "No active holdings in this portfolio.",
        }

    weights = {asset: data["invested"] for asset, data in holdings.items()}
    exposure = risk_exposure_summary(weights)

    asset_returns: dict[str, list[float]] = {}
    price_frames: dict[str, pd.Series] = {}
    for asset, data in holdings.items():
        candles = _candle_repo.get_candles(db=db, symbol=asset, exchange=exchange, interval="1d", limit=500)
        if len(candles) >= 2:
            series = pd.Series(
                [c.close for c in candles],
                index=[c.timestamp.date() for c in candles],
            )
            price_frames[asset] = series * data["quantity"]
            asset_returns[asset] = compute_returns([c.close for c in candles]).tolist()

    if not price_frames:
        return {
            "portfolio_id": portfolio_id,
            "portfolio_name": portfolio.name,
            "data_available": False,
            "risk_exposure": exposure,
            "message": "Ingest historical daily candles for portfolio holdings to compute volatility, Sharpe, Sortino, and correlation.",
        }

    combined = pd.DataFrame(price_frames).ffill().dropna()
    if len(combined) < 2:
        return {
            "portfolio_id": portfolio_id,
            "portfolio_name": portfolio.name,
            "data_available": False,
            "risk_exposure": exposure,
            "message": "Insufficient overlapping historical candles across holdings.",
        }

    equity_series = combined.sum(axis=1).tolist()
    returns = compute_returns(equity_series)
    ann_ret = annualized_return(returns)
    ann_vol = annualized_volatility(returns)
    sharpe = sharpe_ratio(returns, risk_free_rate)
    sortino = sortino_ratio(returns, risk_free_rate)
    dd_abs, dd_pct = max_drawdown(equity_series)

    return {
        "portfolio_id": portfolio_id,
        "portfolio_name": portfolio.name,
        "data_available": True,
        "observations": len(equity_series),
        "annualized_return_percent": round(ann_ret * 100.0, 2),
        "annualized_volatility_percent": round(ann_vol * 100.0, 2),
        "sharpe_ratio": round(sharpe, 4) if sharpe is not None else None,
        "sortino_ratio": round(sortino, 4) if sortino is not None else None,
        "max_drawdown_absolute": round(dd_abs, 2),
        "max_drawdown_percent": round(dd_pct, 2),
        "correlation_matrix": correlation_matrix(asset_returns),
        "risk_exposure": exposure,
    }
