from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

from app.analytics.portfolio import (
    annualized_return,
    compute_returns,
    max_drawdown,
    sharpe_ratio,
    sortino_ratio,
)
from app.analytics.technical import bollinger_bands, rsi, sma


@dataclass(frozen=True)
class BacktestConfig:
    strategy: str = "sma_crossover"
    initial_capital: float = 100_000.0
    position_size_pct: float = 1.0
    commission_pct: float = 0.001
    slippage_pct: float = 0.0005
    stop_loss_pct: float | None = None
    take_profit_pct: float | None = None
    fast_period: int = 10
    slow_period: int = 20
    rsi_period: int = 14
    rsi_oversold: float = 30.0
    rsi_overbought: float = 70.0
    bb_period: int = 20
    bb_std: float = 2.0


@dataclass(frozen=True)
class TradeRecord:
    entry_timestamp: str
    exit_timestamp: str
    entry_price: float
    exit_price: float
    quantity: float
    gross_pnl: float
    net_pnl: float
    return_percent: float
    exit_reason: str


def _generate_signals(df: pd.DataFrame, cfg: BacktestConfig) -> pd.Series:
    """
    Generate causal signals (+1 = enter/hold long, -1 = exit, 0 = hold).
    Signals are computed strictly from data up to bar t.
    """
    close = df["close"]
    signals = pd.Series(0, index=df.index, dtype=int)

    if cfg.strategy == "sma_crossover":
        if cfg.fast_period >= cfg.slow_period:
            raise ValueError("fast_period must be less than slow_period.")
        fast = sma(close, cfg.fast_period)
        slow = sma(close, cfg.slow_period)
        bullish = (fast > slow) & (fast.shift(1) <= slow.shift(1))
        bearish = (fast < slow) & (fast.shift(1) >= slow.shift(1))
        signals = signals.where(~bullish, 1).where(~bearish, -1)

    elif cfg.strategy == "rsi_mean_reversion":
        r = rsi(close, cfg.rsi_period)
        buy = (r < cfg.rsi_oversold) & (r.shift(1) >= cfg.rsi_oversold)
        sell = (r > cfg.rsi_overbought) & (r.shift(1) <= cfg.rsi_overbought)
        signals = signals.where(~buy, 1).where(~sell, -1)

    elif cfg.strategy == "bollinger_breakout":
        bb = bollinger_bands(close, cfg.bb_period, cfg.bb_std)
        buy = (close > bb["bb_upper"]) & (close.shift(1) <= bb["bb_upper"].shift(1))
        sell = (close < bb["bb_middle"]) & (close.shift(1) >= bb["bb_middle"].shift(1))
        signals = signals.where(~buy, 1).where(~sell, -1)

    else:
        raise ValueError(f"Unsupported strategy: {cfg.strategy}")

    return signals


def run_backtest(df: pd.DataFrame, cfg: BacktestConfig) -> dict[str, Any]:
    """
    Execute a causal bar-by-bar backtest without look-ahead bias.
    Signal generated on bar t close is executed at bar t+1 open.
    """
    if cfg.initial_capital <= 0:
        raise ValueError("initial_capital must be positive.")
    if not (0 < cfg.position_size_pct <= 1.0):
        raise ValueError("position_size_pct must be in (0, 1].")
    if len(df) < 5:
        raise ValueError("At least 5 bars are required to run a backtest.")

    data = df.reset_index(drop=True).copy()
    signals = _generate_signals(data, cfg)

    cash = cfg.initial_capital
    shares = 0.0
    entry_price = 0.0
    entry_ts = ""
    entry_fee = 0.0
    pending_action = 0  # +1 buy next open, -1 sell next open

    trades: list[TradeRecord] = []
    equity_curve: list[dict[str, Any]] = []

    for i in range(len(data)):
        row = data.iloc[i]
        ts = str(row.get("timestamp", i))
        open_p = float(row["open"])
        high_p = float(row["high"])
        low_p = float(row["low"])
        close_p = float(row["close"])

        # 1. Execute pending signal at current bar's OPEN (prevents look-ahead bias)
        if pending_action == 1 and shares == 0.0:
            exec_price = open_p * (1.0 + cfg.slippage_pct)
            budget = cash * cfg.position_size_pct
            qty = budget / (exec_price * (1.0 + cfg.commission_pct))
            if qty > 0:
                cost = qty * exec_price
                fee = cost * cfg.commission_pct
                cash -= cost + fee
                shares = qty
                entry_price = exec_price
                entry_ts = ts
                entry_fee = fee
        elif pending_action == -1 and shares > 0.0:
            exec_price = open_p * (1.0 - cfg.slippage_pct)
            proceeds = shares * exec_price
            exit_fee = proceeds * cfg.commission_pct
            gross_pnl = (exec_price - entry_price) * shares
            net_pnl = gross_pnl - entry_fee - exit_fee
            ret_pct = ((exec_price - entry_price) / entry_price) * 100.0
            cash += proceeds - exit_fee
            trades.append(
                TradeRecord(
                    entry_timestamp=entry_ts,
                    exit_timestamp=ts,
                    entry_price=round(entry_price, 4),
                    exit_price=round(exec_price, 4),
                    quantity=round(shares, 6),
                    gross_pnl=round(gross_pnl, 2),
                    net_pnl=round(net_pnl, 2),
                    return_percent=round(ret_pct, 2),
                    exit_reason="signal",
                )
            )
            shares = 0.0
            entry_price = 0.0
            entry_fee = 0.0

        pending_action = 0

        # 2. Check intrabar stop-loss / take-profit if holding a position
        if shares > 0.0:
            exit_reason = None
            raw_exit = None
            if cfg.stop_loss_pct is not None:
                sl_level = entry_price * (1.0 - cfg.stop_loss_pct)
                if low_p <= sl_level:
                    raw_exit = min(open_p, sl_level)
                    exit_reason = "stop_loss"
            if exit_reason is None and cfg.take_profit_pct is not None:
                tp_level = entry_price * (1.0 + cfg.take_profit_pct)
                if high_p >= tp_level:
                    raw_exit = max(open_p, tp_level)
                    exit_reason = "take_profit"

            if exit_reason is not None and raw_exit is not None:
                exec_price = raw_exit * (1.0 - cfg.slippage_pct)
                proceeds = shares * exec_price
                exit_fee = proceeds * cfg.commission_pct
                gross_pnl = (exec_price - entry_price) * shares
                net_pnl = gross_pnl - entry_fee - exit_fee
                ret_pct = ((exec_price - entry_price) / entry_price) * 100.0
                cash += proceeds - exit_fee
                trades.append(
                    TradeRecord(
                        entry_timestamp=entry_ts,
                        exit_timestamp=ts,
                        entry_price=round(entry_price, 4),
                        exit_price=round(exec_price, 4),
                        quantity=round(shares, 6),
                        gross_pnl=round(gross_pnl, 2),
                        net_pnl=round(net_pnl, 2),
                        return_percent=round(ret_pct, 2),
                        exit_reason=exit_reason,
                    )
                )
                shares = 0.0
                entry_price = 0.0
                entry_fee = 0.0

        # 3. Record end-of-bar equity
        equity = cash + shares * close_p
        equity_curve.append({"timestamp": ts, "equity": round(equity, 2)})

        # 4. Schedule signal from bar t close for bar t+1 open
        sig = int(signals.iloc[i])
        if sig == 1 and shares == 0.0:
            pending_action = 1
        elif sig == -1 and shares > 0.0:
            pending_action = -1

    equity_values = [pt["equity"] for pt in equity_curve]
    final_capital = equity_values[-1]
    total_return_pct = ((final_capital - cfg.initial_capital) / cfg.initial_capital) * 100.0

    eq_returns = compute_returns(equity_values)
    ann_ret = annualized_return(eq_returns) * 100.0 if len(eq_returns) > 0 else 0.0
    sr = sharpe_ratio(eq_returns)
    sor = sortino_ratio(eq_returns)
    _, dd_pct = max_drawdown(equity_values)

    wins = [t for t in trades if t.net_pnl > 0]
    losses = [t for t in trades if t.net_pnl <= 0]
    win_rate = (len(wins) / len(trades) * 100.0) if trades else 0.0
    gross_wins = sum(t.net_pnl for t in wins)
    gross_losses = abs(sum(t.net_pnl for t in losses))
    profit_factor = (gross_wins / gross_losses) if gross_losses > 0 else (None if not wins else 999.0)

    first_close = float(data["close"].iloc[0])
    last_close = float(data["close"].iloc[-1])
    bench_return_pct = ((last_close - first_close) / first_close) * 100.0 if first_close > 0 else 0.0

    return {
        "strategy": cfg.strategy,
        "initial_capital": cfg.initial_capital,
        "final_capital": round(final_capital, 2),
        "total_return_percent": round(total_return_pct, 2),
        "annualized_return_percent": round(ann_ret, 2),
        "sharpe_ratio": round(sr, 4) if sr is not None else None,
        "sortino_ratio": round(sor, 4) if sor is not None else None,
        "max_drawdown_percent": round(dd_pct, 2),
        "total_trades": len(trades),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "win_rate_percent": round(win_rate, 2),
        "profit_factor": round(profit_factor, 2) if profit_factor is not None else None,
        "benchmark_return_percent": round(bench_return_pct, 2),
        "alpha_vs_benchmark_percent": round(total_return_pct - bench_return_pct, 2),
        "trades": [asdict(t) for t in trades],
        "equity_curve": equity_curve,
    }
