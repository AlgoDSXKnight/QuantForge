from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any
import uuid

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.analytics.technical import rsi
from app.core.config import settings

FEATURE_COLUMNS = [
    "return_1d",
    "return_5d",
    "return_10d",
    "volatility_10d",
    "sma_ratio_10_20",
    "rsi_14",
    "volume_change_1d",
    "hl_range_pct",
]

DISCLAIMER = (
    "Machine learning predictions are probabilistic estimates based on historical patterns "
    "and do not guarantee future returns."
)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer strictly lagged/causal features from OHLCV bars to prevent data leakage.
    """
    data = df.copy().reset_index(drop=True)
    close = data["close"].astype(float)
    high = data["high"].astype(float)
    low = data["low"].astype(float)
    volume = data["volume"].astype(float)

    data["return_1d"] = close.pct_change(1)
    data["return_5d"] = close.pct_change(5)
    data["return_10d"] = close.pct_change(10)
    data["volatility_10d"] = data["return_1d"].rolling(10).std()
    sma_10 = close.rolling(10).mean()
    sma_20 = close.rolling(20).mean()
    data["sma_ratio_10_20"] = (sma_10 / sma_20) - 1.0
    data["rsi_14"] = rsi(close, 14) / 100.0
    data["volume_change_1d"] = volume.pct_change(1).replace([np.inf, -np.inf], 0.0).fillna(0.0)
    data["hl_range_pct"] = (high - low) / close.replace(0.0, np.nan)

    # Target: next-bar return (shifted -1 so features at t predict return from t to t+1)
    data["target_return"] = close.shift(-1) / close - 1.0
    data["target_direction"] = (data["target_return"] > 0).astype(int)
    return data


def _create_estimator(model_type: str, task_type: str):
    if task_type == "regression":
        if model_type == "linear_regression":
            return Ridge(alpha=1.0)
        if model_type == "random_forest":
            return RandomForestRegressor(n_estimators=100, max_depth=6, random_state=42)
        if model_type == "gradient_boosting":
            return GradientBoostingRegressor(n_estimators=100, max_depth=3, random_state=42)
    elif task_type == "classification":
        if model_type == "logistic_regression":
            return LogisticRegression(max_iter=500, random_state=42)
        if model_type == "random_forest":
            return RandomForestClassifier(n_estimators=100, max_depth=6, random_state=42)
        if model_type == "gradient_boosting":
            return GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=42)
    raise ValueError(f"Unsupported model_type={model_type!r} for task_type={task_type!r}.")


def train_and_evaluate(
    df: pd.DataFrame,
    symbol: str,
    model_type: str = "random_forest",
    task_type: str = "regression",
    train_ratio: float = 0.8,
    models_dir: str | None = None,
) -> dict[str, Any]:
    """
    Train an ML model using chronological split and TimeSeriesSplit CV.
    Persist model artifact and versioned metadata.
    """
    if not (0.5 <= train_ratio <= 0.9):
        raise ValueError("train_ratio must be between 0.5 and 0.9.")

    featured = build_features(df)
    supervised = featured.dropna(subset=FEATURE_COLUMNS + ["target_return"]).reset_index(drop=True)
    if len(supervised) < 30:
        raise ValueError("At least 30 clean feature rows (approx 50+ raw bars) are required for ML training.")

    X = supervised[FEATURE_COLUMNS].values
    y = (
        supervised["target_return"].values
        if task_type == "regression"
        else supervised["target_direction"].values
    )

    split_idx = int(len(supervised) * train_ratio)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    estimator = _create_estimator(model_type, task_type)
    pipeline = Pipeline([("scaler", StandardScaler()), ("model", estimator)])

    # Chronological cross-validation on training set only
    if task_type == "classification" and len(np.unique(y_train)) < 2:
        raise ValueError("Training data contains only one target class; cannot train classifier.")

    n_splits = min(3, max(2, len(X_train) // 15))
    tscv = TimeSeriesSplit(n_splits=n_splits)
    cv_scores: list[float] = []
    for tr_idx, val_idx in tscv.split(X_train):
        if task_type == "classification" and len(np.unique(y_train[tr_idx])) < 2:
            continue
        fold_pipe = Pipeline([("scaler", StandardScaler()), ("model", _create_estimator(model_type, task_type))])
        fold_pipe.fit(X_train[tr_idx], y_train[tr_idx])
        preds = fold_pipe.predict(X_train[val_idx])
        if task_type == "regression":
            cv_scores.append(float(root_mean_squared_error(y_train[val_idx], preds)))
        else:
            cv_scores.append(float(accuracy_score(y_train[val_idx], preds)))

    pipeline.fit(X_train, y_train)
    test_preds = pipeline.predict(X_test)

    if task_type == "regression":
        metrics = {
            "rmse": round(float(root_mean_squared_error(y_test, test_preds)), 6),
            "mae": round(float(mean_absolute_error(y_test, test_preds)), 6),
            "r2": round(float(r2_score(y_test, test_preds)), 4),
            "cv_mean_rmse": round(float(np.mean(cv_scores)), 6) if cv_scores else None,
        }
    else:
        metrics = {
            "accuracy": round(float(accuracy_score(y_test, test_preds)), 4),
            "f1_score": round(float(f1_score(y_test, test_preds, zero_division=0)), 4),
            "cv_mean_accuracy": round(float(np.mean(cv_scores)), 4) if cv_scores else None,
        }

    store_dir = Path(models_dir or settings.ML_MODELS_DIR)
    store_dir.mkdir(parents=True, exist_ok=True)
    model_id = f"{symbol.upper()}_{model_type}_{uuid.uuid4().hex[:8]}"
    version = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    artifact_path = store_dir / f"{model_id}.joblib"
    meta_path = store_dir / f"{model_id}.json"

    joblib.dump(pipeline, artifact_path)

    metadata = {
        "model_id": model_id,
        "version": version,
        "symbol": symbol.upper(),
        "model_type": model_type,
        "task_type": task_type,
        "feature_columns": FEATURE_COLUMNS,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "metrics": metrics,
        "trained_at": datetime.now(UTC).isoformat(),
        "disclaimer": DISCLAIMER,
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def predict_latest(
    df: pd.DataFrame,
    model_id: str,
    models_dir: str | None = None,
) -> dict[str, Any]:
    store_dir = Path(models_dir or settings.ML_MODELS_DIR)
    artifact_path = store_dir / f"{model_id}.joblib"
    meta_path = store_dir / f"{model_id}.json"
    if not artifact_path.exists() or not meta_path.exists():
        raise FileNotFoundError(f"Model {model_id!r} not found.")

    pipeline = joblib.load(artifact_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))

    featured = build_features(df)
    latest_rows = featured.dropna(subset=FEATURE_COLUMNS)
    if latest_rows.empty:
        raise ValueError("Insufficient recent bars to compute prediction features.")

    X_latest = latest_rows[FEATURE_COLUMNS].iloc[[-1]].values
    pred = pipeline.predict(X_latest)[0]

    confidence: float | None = None
    if metadata["task_type"] == "classification" and hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba(X_latest)[0]
        confidence = round(float(np.max(probs)), 4)

    return {
        "model_id": model_id,
        "version": metadata["version"],
        "symbol": metadata["symbol"],
        "task_type": metadata["task_type"],
        "prediction": float(pred) if metadata["task_type"] == "regression" else int(pred),
        "predicted_direction": (
            "UP" if (pred > 0 if metadata["task_type"] == "regression" else pred == 1) else "DOWN"
        ),
        "confidence": confidence,
        "test_metrics": metadata["metrics"],
        "disclaimer": DISCLAIMER,
    }


def list_models(models_dir: str | None = None) -> list[dict[str, Any]]:
    store_dir = Path(models_dir or settings.ML_MODELS_DIR)
    if not store_dir.exists():
        return []
    models = []
    for meta_file in sorted(store_dir.glob("*.json"), reverse=True):
        try:
            models.append(json.loads(meta_file.read_text(encoding="utf-8")))
        except Exception:
            continue
    return models
