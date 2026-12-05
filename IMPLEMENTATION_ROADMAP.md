# QuantForge — Implementation Roadmap

**Created:** 2026-11-28  
**Scope:** Market Data Access, Quantitative Research, Analytics, Backtesting, ML, and React Frontend (No live broker order execution).

---

## Phase 1: Project Audit & Planning (Current)
- [x] Inspect repository structure, git history, backend, database, tests, and environment.
- [x] Investigate OpenAlgo and Fenix / Fenix-Pro capabilities.
- [x] Produce `PROJECT_AUDIT.md`, `IMPLEMENTATION_ROADMAP.md`, `TECHNICAL_DEBT.md`, and `DEVELOPMENT_PROGRESS.md`.

## Phase 2: Backend Hardening, Auth, Security & Core Infrastructure
- Fix `user.py` authorization/isolation (`GET /users/{id}`, `GET /users/`), duplicate user/email handling (`409 Conflict`), and remove dead `app/api/user.py`.
- Include `health.py` router in `main.py` with DB health check.
- Add centralized exception handling (`QuantForgeException`, `ValueError`, `IntegrityError`, unhandled `500`), structured logging (redacting secrets), and `CORSMiddleware`.
- Add `Watchlist` and `WatchlistItem` models + Alembic migration; verify clean migration path.
- Update `.gitignore` and create safe `.env.example` with placeholders only.
- Add backend unit & API tests for auth, user isolation, health, and watchlists.

## Phase 3: Provider-Independent Market Data Layer (OpenAlgo & Fenix)
- Install/verify `openalgo` and `fenix` compatibility in `backend/.venv` (and update `requirements.txt`).
- Design and implement `backend/app/market_data/`:
  - `schemas/`: Common internal schemas (`OHLCVCandle`, `MarketQuote`, `MarketDepth`, `InstrumentInfo`, `ProviderStatus`, `FundamentalMetrics`).
  - `models/` / DB models: `MarketCandle` (or extended `HistoricalPrice` + `MarketCandle` for multi-interval OHLCV with `symbol`, `exchange`, `timestamp`, `interval`, `provider`, `source_timestamp`, `retrieval_timestamp`), `FundamentalData` (nullable fields).
  - `validators/`: OHLC integrity (high >= max(open, close), low <= min(open, close), non-negative volume), duplicate detection, gap detection, out-of-order sorting, UTC timestamp normalization.
  - `normalizers/`: Provider-agnostic normalization for OpenAlgo and Fenix responses.
  - `providers/openalgo/`: REST client (historical OHLCV, intraday candles, quotes, depth, symbol search, intervals) + WebSocket streaming manager with auto-reconnect.
  - `providers/fenix/`: Broker-abstraction adapter & paper/instrument complementary capabilities (without duplicating OpenAlgo's primary REST/WS feeds unnecessarily).
  - `repositories/`: PostgreSQL persistence with upsert/deduplication.
  - `services/`: Unified `MarketDataService` + `FundamentalService` (honestly documenting OpenAlgo/Fenix fundamental data limitations).
  - `websocket/`: Authenticated FastAPI WebSocket endpoint (`/ws/market-data`) for live quote streaming.
- Add API routes (`/market-data/...`) and comprehensive mock-based unit/integration tests.

## Phase 4: Quantitative & Portfolio Analytics
- **Technical Analysis (`backend/app/analytics/technical.py`)**: SMA, EMA, RSI, MACD, Bollinger Bands, ATR, VWAP, Stochastic Oscillator, ADX, OBV — strictly causal (no look-ahead bias).
- **Fundamental Analysis (`backend/app/analytics/fundamental.py`)**: P/E, P/B, EPS, ROE, ROCE, Debt-to-Equity, Current Ratio, Operating Margins, Revenue Growth, Profit Growth, Free Cash Flow — distinguishing `None` (unavailable) from `0.0`.
- **Portfolio Analytics (`backend/app/analytics/portfolio.py`)**: Portfolio valuation, asset allocation, historical returns, annualized volatility, Sharpe ratio, Sortino ratio, max drawdown, beta, correlation matrix, risk exposure.
- Expose `/analytics/...` API routes and integrate real/cached market prices into portfolio valuation with fallback.
- Write thorough unit and API tests for all formulas and edge cases.

## Phase 5: Backtesting Engine & Machine Learning Pipeline
- **Backtesting (`backend/app/backtesting/`)**:
  - Event/bar-by-bar historical OHLCV strategy simulator (no look-ahead bias: signals computed on bar `t` execute at bar `t+1` open or `t` close consistently).
  - Built-in strategies (e.g., SMA Crossover, RSI Mean Reversion, Bollinger Breakout) + custom rule support.
  - Transaction costs, slippage, position sizing, stop-loss, take-profit, equity curve, performance metrics (CAGR, Sharpe, Sortino, Max Drawdown, Win Rate, Profit Factor), benchmark comparison.
- **Machine Learning (`backend/app/ml/`)**:
  - Chronological data preparation & lagged feature engineering (zero data leakage).
  - Models: Linear Regression, Random Forest, Gradient Boosting (plus Logistic/RF Classification for direction, and XGBoost if compatible with Python 3.13).
  - Chronological validation (`TimeSeriesSplit` / walk-forward), metrics (RMSE, MAE, R2 / Accuracy, F1, ROC-AUC), model persistence & versioning (`joblib` + metadata registry), prediction with confidence intervals & explicit limitation disclaimers.
- Expose `/backtest/...` and `/ml/...` API routes + unit/integration tests.

## Phase 6: React + TypeScript Frontend (`frontend/`)
- Scaffold Vite + React + TypeScript + Tailwind CSS (or clean modular CSS) + Lightweight Charts / Recharts + Lucide icons.
- Implement authenticated API client with JWT storage/refresh handling and error boundaries.
- Build all required views:
  - Login / Register
  - Dashboard (portfolio overview, P&L, recent activity)
  - Portfolios & Holdings & Transactions
  - Watchlists
  - Market Overview & Historical/Intraday Charts with Technical Indicators overlay
  - Fundamental Analysis view (with explicit unavailable-data indicators)
  - Backtesting Interface & Strategy Analytics
  - ML Predictions & Model Evaluation (with confidence & limitations)
  - Risk Analytics (Sharpe, Sortino, Drawdown, Beta, Correlation)
  - Settings & Data Provider Status (OpenAlgo / Fenix / Upstox status)
- Add Vitest + React Testing Library tests for components, interactions, and API integration; verify `npm run build` and `npm test`.

## Phase 7: Integration, Security Audit, Documentation & Final Verification
- Run full backend pytest suite, PostgreSQL integration tests, flake8/linting, frontend tests, and production build.
- Complete all 12+ required documentation files (`README.md`, `ARCHITECTURE.md`, `API_DOCUMENTATION.md`, `DATABASE_SCHEMA.md`, `INSTALLATION.md`, `CONFIGURATION.md`, `TESTING.md`, `MARKET_DATA_INTEGRATION.md`, `CHANGELOG.md`, etc.).
- Perform final security & completion criteria check, clearly categorizing each capability as Verified, Awaiting External Credentials, Partial, or Blocked.
