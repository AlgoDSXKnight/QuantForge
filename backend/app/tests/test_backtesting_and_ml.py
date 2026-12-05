from datetime import datetime, timedelta, UTC

import numpy as np
import pandas as pd
import pytest

from app.backtesting.engine import BacktestConfig, run_backtest
from app.ml.pipeline import build_features, list_models, predict_latest, train_and_evaluate


def _make_trending_bars(n: int = 80) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    base = datetime(2026, 1, 1, tzinfo=UTC)
    rows = []
    price = 100.0
    for i in range(n):
        # Sine wave + upward drift so SMA crossover & RSI both trigger
        step = 0.25 + 2.5 * np.sin(i / 6.0) + rng.normal(0.0, 0.3)
        open_p = price
        close_p = max(10.0, price + step)
        high_p = max(open_p, close_p) + 0.8
        low_p = min(open_p, close_p) - 0.8
        rows.append(
            {
                "timestamp": (base + timedelta(days=i)).isoformat(),
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
                "volume": float(1000 + i * 25),
            }
        )
        price = close_p
    return pd.DataFrame(rows)


def test_backtest_sma_crossover_and_no_lookahead():
    df = _make_trending_bars(80)
    cfg = BacktestConfig(
        strategy="sma_crossover",
        initial_capital=100_000.0,
        commission_pct=0.001,
        slippage_pct=0.0005,
        fast_period=5,
        slow_period=15,
    )
    res = run_backtest(df, cfg)
    assert res["initial_capital"] == 100_000.0
    assert len(res["equity_curve"]) == 80
    assert res["total_trades"] >= 1
    assert "benchmark_return_percent" in res
    assert "max_drawdown_percent" in res

    # No look-ahead bias: truncating future bars after bar 40 must yield identical equity up to bar 40
    res_prefix = run_backtest(df.iloc[:40], cfg)
    assert res_prefix["equity_curve"] == res["equity_curve"][:40]


def test_backtest_stop_loss_and_rsi_strategy():
    df = _make_trending_bars(80)
    cfg = BacktestConfig(
        strategy="rsi_mean_reversion",
        stop_loss_pct=0.03,
        take_profit_pct=0.08,
        rsi_period=10,
        rsi_oversold=40.0,
        rsi_overbought=65.0,
    )
    res = run_backtest(df, cfg)
    assert len(res["equity_curve"]) == 80
    assert res["strategy"] == "rsi_mean_reversion"


def test_ml_pipeline_chronological_training_and_prediction(tmp_path):
    df = _make_trending_bars(100)

    # Verify build_features does not leak future rows into row t features
    full_feat = build_features(df)
    prefix_feat = build_features(df.iloc[:60])
    assert full_feat["return_1d"].iloc[59] == pytest.approx(prefix_feat["return_1d"].iloc[59])
    assert full_feat["sma_ratio_10_20"].iloc[59] == pytest.approx(prefix_feat["sma_ratio_10_20"].iloc[59])

    meta = train_and_evaluate(
        df=df,
        symbol="INFY",
        model_type="random_forest",
        task_type="regression",
        models_dir=str(tmp_path),
    )
    assert meta["symbol"] == "INFY"
    assert "rmse" in meta["metrics"]
    assert "disclaimer" in meta

    models = list_models(models_dir=str(tmp_path))
    assert len(models) == 1

    pred = predict_latest(df=df, model_id=meta["model_id"], models_dir=str(tmp_path))
    assert pred["model_id"] == meta["model_id"]
    assert pred["predicted_direction"] in {"UP", "DOWN"}
    assert "do not guarantee" in pred["disclaimer"].lower()


def test_ml_classification_confidence(tmp_path):
    df = _make_trending_bars(100)
    meta = train_and_evaluate(
        df=df,
        symbol="TCS",
        model_type="logistic_regression",
        task_type="classification",
        models_dir=str(tmp_path),
    )
    assert "accuracy" in meta["metrics"]
    pred = predict_latest(df=df, model_id=meta["model_id"], models_dir=str(tmp_path))
    assert pred["confidence"] is not None
    assert 0.0 <= pred["confidence"] <= 1.0
