import numpy as np
import pandas as pd


def _validate_ohlcv_df(df: pd.DataFrame) -> pd.DataFrame:
    required = {"open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing OHLCV columns: {sorted(missing)}")
    if df.empty:
        raise ValueError("OHLCV DataFrame cannot be empty.")
    return df.copy()


def sma(series: pd.Series, period: int = 20) -> pd.Series:
    if period <= 0:
        raise ValueError("Period must be positive.")
    return series.rolling(window=period, min_periods=period).mean()


def ema(series: pd.Series, period: int = 20) -> pd.Series:
    if period <= 0:
        raise ValueError("Period must be positive.")
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI (causal, no look-ahead bias)."""
    if period <= 0:
        raise ValueError("Period must be positive.")
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    result = 100.0 - (100.0 / (1.0 + rs))
    # When avg_loss is 0 and avg_gain > 0, RSI = 100
    result = result.where(avg_loss != 0.0, np.where(avg_gain > 0.0, 100.0, 50.0))
    result.iloc[:period] = np.nan
    return result


def macd(
    series: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    if fast <= 0 or slow <= 0 or signal <= 0 or fast >= slow:
        raise ValueError("Invalid MACD periods.")
    ema_fast = ema(series, fast)
    ema_slow = ema(series, slow)
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame(
        {
            "macd": macd_line,
            "macd_signal": signal_line,
            "macd_hist": histogram,
        },
        index=series.index,
    )


def bollinger_bands(
    series: pd.Series,
    period: int = 20,
    std_dev: float = 2.0,
) -> pd.DataFrame:
    if period <= 0 or std_dev <= 0:
        raise ValueError("Period and std_dev must be positive.")
    middle = sma(series, period)
    std = series.rolling(window=period, min_periods=period).std(ddof=0)
    upper = middle + std_dev * std
    lower = middle - std_dev * std
    return pd.DataFrame(
        {
            "bb_upper": upper,
            "bb_middle": middle,
            "bb_lower": lower,
        },
        index=series.index,
    )


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Wilder's Average True Range."""
    if period <= 0:
        raise ValueError("Period must be positive.")
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()


def vwap(df: pd.DataFrame) -> pd.Series:
    """Cumulative Volume-Weighted Average Price."""
    typical_price = (df["high"] + df["low"] + df["close"]) / 3.0
    cum_vol = df["volume"].cumsum().replace(0.0, np.nan)
    return (typical_price * df["volume"]).cumsum() / cum_vol


def stochastic_oscillator(
    df: pd.DataFrame,
    k_period: int = 14,
    d_period: int = 3,
) -> pd.DataFrame:
    if k_period <= 0 or d_period <= 0:
        raise ValueError("Stochastic periods must be positive.")
    lowest_low = df["low"].rolling(window=k_period, min_periods=k_period).min()
    highest_high = df["high"].rolling(window=k_period, min_periods=k_period).max()
    denom = (highest_high - lowest_low).replace(0.0, np.nan)
    percent_k = 100.0 * (df["close"] - lowest_low) / denom
    percent_d = percent_k.rolling(window=d_period, min_periods=d_period).mean()
    return pd.DataFrame(
        {"stoch_k": percent_k, "stoch_d": percent_d},
        index=df.index,
    )


def adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Average Directional Index (ADX), +DI, and -DI."""
    if period <= 0:
        raise ValueError("Period must be positive.")
    up_move = df["high"].diff()
    down_move = -df["low"].diff()

    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0),
        index=df.index,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0),
        index=df.index,
    )

    atr_series = atr(df, period=period).replace(0.0, np.nan)
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / atr_series
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean() / atr_series

    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)
    adx_series = dx.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()

    return pd.DataFrame(
        {"adx": adx_series, "plus_di": plus_di, "minus_di": minus_di},
        index=df.index,
    )


def obv(df: pd.DataFrame) -> pd.Series:
    """On-Balance Volume."""
    direction = np.sign(df["close"].diff()).fillna(0.0)
    return (direction * df["volume"]).cumsum()


def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all 10 technical indicators without look-ahead bias."""
    data = _validate_ohlcv_df(df)
    data["sma_20"] = sma(data["close"], 20)
    data["ema_20"] = ema(data["close"], 20)
    data["rsi_14"] = rsi(data["close"], 14)

    macd_df = macd(data["close"])
    data["macd"] = macd_df["macd"]
    data["macd_signal"] = macd_df["macd_signal"]
    data["macd_hist"] = macd_df["macd_hist"]

    bb_df = bollinger_bands(data["close"])
    data["bb_upper"] = bb_df["bb_upper"]
    data["bb_middle"] = bb_df["bb_middle"]
    data["bb_lower"] = bb_df["bb_lower"]

    data["atr_14"] = atr(data, 14)
    data["vwap"] = vwap(data)

    stoch_df = stochastic_oscillator(data)
    data["stoch_k"] = stoch_df["stoch_k"]
    data["stoch_d"] = stoch_df["stoch_d"]

    adx_df = adx(data, 14)
    data["adx_14"] = adx_df["adx"]
    data["plus_di"] = adx_df["plus_di"]
    data["minus_di"] = adx_df["minus_di"]

    data["obv"] = obv(data)
    return data
