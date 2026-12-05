import numpy as np
import pandas as pd
import pytest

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
from app.analytics.technical import (
    adx,
    atr,
    bollinger_bands,
    compute_all_indicators,
    ema,
    macd,
    obv,
    rsi,
    sma,
    stochastic_oscillator,
    vwap,
)


def _sample_ohlcv(n: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    closes = 100.0 + np.cumsum(rng.normal(0.2, 1.5, size=n))
    opens = closes - rng.normal(0.0, 0.5, size=n)
    highs = np.maximum(opens, closes) + np.abs(rng.normal(0.8, 0.3, size=n))
    lows = np.minimum(opens, closes) - np.abs(rng.normal(0.8, 0.3, size=n))
    volumes = rng.integers(1000, 10000, size=n).astype(float)
    return pd.DataFrame(
        {
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


def test_technical_indicators_no_lookahead_and_shapes():
    df = _sample_ohlcv(60)
    full = compute_all_indicators(df)
    expected_cols = {
        "sma_20",
        "ema_20",
        "rsi_14",
        "macd",
        "macd_signal",
        "macd_hist",
        "bb_upper",
        "bb_middle",
        "bb_lower",
        "atr_14",
        "vwap",
        "stoch_k",
        "stoch_d",
        "adx_14",
        "plus_di",
        "minus_di",
        "obv",
    }
    assert expected_cols.issubset(set(full.columns))

    # No look-ahead bias: truncating future rows must not change past indicator values
    prefix = compute_all_indicators(df.iloc[:40])
    for col in expected_cols:
        v1 = full[col].iloc[39]
        v2 = prefix[col].iloc[39]
        if pd.isna(v1) and pd.isna(v2):
            continue
        assert v1 == pytest.approx(v2, rel=1e-9)


def test_rsi_bounds_and_bollinger_ordering():
    df = _sample_ohlcv(50)
    r = rsi(df["close"], 14).dropna()
    assert ((r >= 0.0) & (r <= 100.0)).all()

    bb = bollinger_bands(df["close"], 20, 2.0).dropna()
    assert (bb["bb_upper"] >= bb["bb_middle"]).all()
    assert (bb["bb_middle"] >= bb["bb_lower"]).all()


def test_portfolio_risk_metrics():
    prices = [100.0, 102.0, 101.0, 105.0, 103.0, 108.0]
    bench = [100.0, 101.0, 100.5, 103.0, 102.0, 105.0]
    rets = compute_returns(prices)
    bench_rets = compute_returns(bench)

    assert len(rets) == 5
    assert annualized_return(rets) > 0
    assert annualized_volatility(rets) > 0
    assert sharpe_ratio(rets, risk_free_rate=0.05) is not None
    assert sortino_ratio(rets, risk_free_rate=0.05) is not None

    dd_abs, dd_pct = max_drawdown([100.0, 120.0, 90.0, 110.0])
    assert dd_abs == pytest.approx(30.0)
    assert dd_pct == pytest.approx(25.0)

    beta = portfolio_beta(rets, bench_rets)
    assert beta is not None and beta > 0

    corr = correlation_matrix({"A": rets.tolist(), "B": bench_rets.tolist()})
    assert corr["A"]["A"] == pytest.approx(1.0)
    assert -1.0 <= corr["A"]["B"] <= 1.0

    exp = risk_exposure_summary({"INFY": 60000, "TCS": 40000})
    assert exp["top_asset"] == "INFY"
    assert exp["max_asset_weight_percent"] == pytest.approx(60.0)
    assert exp["hhi_concentration"] == pytest.approx(0.52)
