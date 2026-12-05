# Changelog

## [0.2.0] - 2026-12-05
### Added
- Provider-independent `market_data/` layer with OpenAlgo (history, intraday, quotes, depth, search, WebSocket) and Fenix (broker abstraction) adapters.
- `market_candles`, `watchlists`, and `watchlist_items` PostgreSQL tables + Alembic migration `95c23e8e182d`.
- Technical analysis module (`SMA`, `EMA`, `RSI`, `MACD`, `Bollinger Bands`, `ATR`, `VWAP`, `Stochastic`, `ADX`, `OBV`).
- Portfolio risk analytics (`Sharpe`, `Sortino`, `Volatility`, `Max Drawdown`, `Beta`, `Correlation`, `HHI Exposure`).
- Causal OHLCV strategy backtesting engine (`sma_crossover`, `rsi_mean_reversion`, `bollinger_breakout`).
- Chronological ML pipeline (`TimeSeriesSplit`, Ridge, Logistic, Random Forest, Gradient Boosting, versioned `joblib` registry).
- Complete React + TypeScript + Vite frontend with Vitest tests.
- Comprehensive documentation suite and `.env.example`.

### Fixed
- Secured `GET /users/{user_id}` and `GET /users/` against unauthorized access and cross-user data leakage.
- Added `409 Conflict` duplicate user/email handling and centralized exception handlers.
- Registered `/health` router, added `CORSMiddleware`, structured logging with secret redaction, and removed dead `app/api/user.py`.
- Fixed `54884cc31fc3_initial_migration.py` for clean-database Alembic compatibility.
