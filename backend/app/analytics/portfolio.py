import math
from typing import Sequence

import numpy as np
import pandas as pd


TRADING_DAYS_PER_YEAR = 252


def compute_returns(prices: Sequence[float]) -> np.ndarray:
    """Compute simple periodic returns from a chronological price series."""
    arr = np.asarray(prices, dtype=float)
    if len(arr) < 2:
        return np.array([], dtype=float)
    if np.any(arr <= 0):
        raise ValueError("Prices must be positive to compute returns.")
    return np.diff(arr) / arr[:-1]


def annualized_return(returns: Sequence[float], periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    arr = np.asarray(returns, dtype=float)
    if len(arr) == 0:
        return 0.0
    compounded = float(np.prod(1.0 + arr))
    if compounded <= 0:
        return -1.0
    return compounded ** (periods_per_year / len(arr)) - 1.0


def annualized_volatility(returns: Sequence[float], periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    arr = np.asarray(returns, dtype=float)
    if len(arr) < 2:
        return 0.0
    return float(np.std(arr, ddof=1) * math.sqrt(periods_per_year))


def sharpe_ratio(
    returns: Sequence[float],
    risk_free_rate: float = 0.06,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
) -> float | None:
    arr = np.asarray(returns, dtype=float)
    if len(arr) < 2:
        return None
    vol = annualized_volatility(arr, periods_per_year)
    if vol <= 0:
        return None
    ann_ret = annualized_return(arr, periods_per_year)
    return float((ann_ret - risk_free_rate) / vol)


def sortino_ratio(
    returns: Sequence[float],
    risk_free_rate: float = 0.06,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
) -> float | None:
    arr = np.asarray(returns, dtype=float)
    if len(arr) < 2:
        return None
    rf_periodic = (1.0 + risk_free_rate) ** (1.0 / periods_per_year) - 1.0
    downside = np.minimum(0.0, arr - rf_periodic)
    downside_dev = float(np.sqrt(np.mean(downside**2)) * math.sqrt(periods_per_year))
    if downside_dev <= 0:
        return None
    ann_ret = annualized_return(arr, periods_per_year)
    return float((ann_ret - risk_free_rate) / downside_dev)


def max_drawdown(equity_or_prices: Sequence[float]) -> tuple[float, float]:
    """Return (max_drawdown_absolute, max_drawdown_percent)."""
    arr = np.asarray(equity_or_prices, dtype=float)
    if len(arr) == 0:
        return 0.0, 0.0
    running_max = np.maximum.accumulate(arr)
    drawdowns = running_max - arr
    max_dd = float(np.max(drawdowns))
    with np.errstate(divide="ignore", invalid="ignore"):
        pct_dd = np.where(running_max > 0, drawdowns / running_max * 100.0, 0.0)
    return max_dd, float(np.max(pct_dd))


def portfolio_beta(
    portfolio_returns: Sequence[float],
    benchmark_returns: Sequence[float],
) -> float | None:
    p = np.asarray(portfolio_returns, dtype=float)
    b = np.asarray(benchmark_returns, dtype=float)
    n = min(len(p), len(b))
    if n < 2:
        return None
    p = p[-n:]
    b = b[-n:]
    var_b = float(np.var(b, ddof=1))
    if var_b <= 0:
        return None
    cov_pb = float(np.cov(p, b, ddof=1)[0, 1])
    return cov_pb / var_b


def correlation_matrix(asset_returns: dict[str, Sequence[float]]) -> dict[str, dict[str, float]]:
    if not asset_returns:
        return {}
    df = pd.DataFrame({k: pd.Series(v, dtype=float) for k, v in asset_returns.items()}).dropna()
    if df.empty or len(df) < 2:
        return {k: {k2: (1.0 if k == k2 else 0.0) for k2 in asset_returns} for k in asset_returns}
    corr = df.corr().fillna(0.0)
    return {
        row: {col: round(float(corr.loc[row, col]), 4) for col in corr.columns}
        for row in corr.index
    }


def risk_exposure_summary(weights: dict[str, float]) -> dict[str, float | str | None]:
    """Compute concentration risk (HHI), max single-asset weight, and top holding."""
    positive = {k: float(v) for k, v in weights.items() if v > 0}
    total = sum(positive.values())
    if total <= 0:
        return {
            "hhi_concentration": 0.0,
            "max_asset_weight_percent": 0.0,
            "top_asset": None,
        }
    norm = {k: v / total for k, v in positive.items()}
    hhi = sum(w**2 for w in norm.values())
    top_asset = max(norm, key=norm.get)  # type: ignore[arg-type]
    return {
        "hhi_concentration": round(hhi, 4),
        "max_asset_weight_percent": round(norm[top_asset] * 100.0, 2),
        "top_asset": top_asset,
    }
