# QuantForge — System Architecture

## High-Level Layers

| Layer | Technology | Location | Responsibility |
|---|---|---|---|
| **Frontend UI** | React 18, TypeScript, Vite | `frontend/src/` | SPA views, JWT auth context, SVG charting, forms |
| **API Gateway** | FastAPI, Pydantic v2 | `backend/app/api/routes/` | REST & WebSocket endpoints, validation, auth guards |
| **Core Security** | python-jose, passlib/bcrypt, cryptography | `backend/app/core/` | JWT, password hashing, Fernet encryption, redacting logs |
| **Market Data** | OpenAlgo SDK, Fenix, SQLAlchemy 2 | `backend/app/market_data/` | Provider adapters, normalizers, validators, PostgreSQL repo |
| **Quant & Pricing** | NumPy, Pandas | `backend/app/analytics/`, `pricing/` | Technical indicators, risk metrics, options pricing & vol surface |
| **Backtesting & ML** | Pandas, scikit-learn, joblib | `backend/app/backtesting/`, `ml/` | Causal OHLCV simulation, chronological ML training & registry |
| **Persistence** | PostgreSQL, Alembic | `backend/app/models/`, `alembic/` | Relational storage and schema migrations |

## Key Architectural Guarantees

1. **No Look-Ahead Bias:** Technical indicators, ML features, and backtesting signals at bar `t` use only data `<= t`; backtest orders execute at bar `t+1` open.
2. **Provider Independence:** External provider payloads (OpenAlgo/Fenix) are normalized into `OHLCVCandle`, `MarketQuote`, `MarketDepth`, and `InstrumentInfo` before persistence or analytics.
3. **Strict User Isolation:** All portfolio, transaction, holding, dashboard, watchlist, and OAuth token queries filter by `current_user.id`.
4. **Honest Unavailable Data:** Missing fundamental metrics are returned as `null` (`None`), never fabricated or coerced to `0`.
