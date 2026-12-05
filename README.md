# QuantForge

QuantForge is a quantitative research, portfolio analytics, derivatives pricing, strategy backtesting, and machine learning analysis platform built with **FastAPI**, **SQLAlchemy 2**, **PostgreSQL**, **Alembic**, and **React + TypeScript**.

> **Scope Notice:** QuantForge is strictly a **market data access and quantitative research** platform. Live broker order execution, order placement, modification, and cancellation are intentionally outside scope.

## Core Capabilities

- **Authentication & User Isolation:** JWT-based authentication, bcrypt password hashing, per-user portfolio/watchlist isolation, Fernet-encrypted OAuth token storage.
- **Portfolio & Transaction Engine:** Cost-basis tracking on BUY/SELL, oversell prevention, holdings valuation, asset allocation, and dashboard summaries.
- **Provider-Independent Market Data Layer:** Built exclusively around **OpenAlgo** (historical/intraday OHLCV, quotes, Level-2 market depth, instrument search, WebSocket streaming) and **Fenix** (broker abstraction & metadata), with OHLCV validation, deduplication, gap detection, and PostgreSQL persistence.
- **Quantitative Analytics:**
  - **Technical Analysis:** SMA, EMA, RSI, MACD, Bollinger Bands, ATR, VWAP, Stochastic Oscillator, ADX, OBV (strictly causal, zero look-ahead bias).
  - **Fundamental Analysis:** Schema & endpoints explicitly distinguishing unavailable (`null`) data from `0`.
  - **Portfolio Risk:** Annualized return & volatility, Sharpe ratio, Sortino ratio, max drawdown, beta, correlation matrix, HHI concentration.
  - **Options & Derivatives (`backend/app/pricing/`):** Black-Scholes, Binomial Tree, Monte Carlo, Greeks, IV, Volatility Surface, Options MTM & Backtesting.
- **Backtesting & ML:** Causal bar-by-bar strategy simulator (commission, slippage, stop-loss, take-profit, benchmark comparison) and chronological ML pipeline (`TimeSeriesSplit`, Ridge/Logistic/Random Forest/Gradient Boosting, versioned `joblib` persistence).
- **React + TypeScript Frontend:** Responsive dark-mode research terminal covering Dashboard, Portfolios, Watchlists, Market & Charts, Fundamentals, Risk Analytics, Backtesting, ML Research, and Provider Settings.

## Quick Start (PowerShell)

See [INSTALLATION.md](./INSTALLATION.md) and [CONFIGURATION.md](./CONFIGURATION.md) for full details.

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm run dev
```
