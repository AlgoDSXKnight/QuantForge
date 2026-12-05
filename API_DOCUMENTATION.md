# QuantForge — API Documentation

Base URL: `http://127.0.0.1:8000` (Interactive OpenAPI docs at `/docs`).  
All protected endpoints require `Authorization: Bearer <jwt_token>`.

## Health
- `GET /health` — Returns service status, version, and PostgreSQL connectivity.

## Users & Authentication
- `POST /users/` — Register a new user (`username`, `email`, `password` >= 8 chars). Returns `201 Created` or `409 Conflict`.
- `POST /users/login` — OAuth2 password form login (`username`, `password`). Returns `{ access_token, token_type }`.
- `GET /users/me` — Current authenticated user profile.
- `GET /users/` — Returns `[current_user]` (isolated).
- `GET /users/{user_id}` — Get own user profile (`403` for other users).
- `PUT /users/{user_id}` — Update own username/email (`409` on conflict).
- `DELETE /users/{user_id}` — Delete own account.

## Portfolios, Holdings, Transactions & Dashboard
- `POST /portfolios/`, `GET /portfolios/`, `GET /portfolios/{id}`, `PUT /portfolios/{id}`, `DELETE /portfolios/{id}`
- `GET /portfolios/{id}/summary`, `GET /portfolios/{id}/holdings`, `GET /portfolios/{id}/performance`, `GET /portfolios/{id}/allocation`, `GET /portfolios/{id}/history`
- `GET /holdings/{portfolio_id}` — Holdings with average buy price and P&L.
- `POST /transactions/`, `GET /transactions/`, `GET /transactions/{id}`, `PUT /transactions/{id}`, `DELETE /transactions/{id}`
- `GET /dashboard/` — Combined holdings, totals, and 5 recent transactions.
- `GET /dashboard/portfolios` — Per-portfolio performance summary.
- `GET /portfolio-summary/` — Aggregate asset quantities across user portfolios.

## Watchlists
- `POST /watchlists/`, `GET /watchlists/`, `GET /watchlists/{id}`, `DELETE /watchlists/{id}`
- `POST /watchlists/{id}/items` — Add `{ symbol, exchange, notes }` (`409` on duplicate).
- `DELETE /watchlists/{id}/items/{item_id}` — Remove item.

## Market Data (OpenAlgo & Fenix)
- `GET /market-data/providers/status` — OpenAlgo & Fenix configuration/connection status, capabilities, and limitations.
- `GET /market-data/intervals` — Supported candle intervals.
- `GET /market-data/search?query=...&exchange=NSE` — Instrument search.
- `GET /market-data/quotes?symbol=...&exchange=NSE` — Live quote.
- `GET /market-data/depth?symbol=...&exchange=NSE` — Level-2 market depth.
- `POST /market-data/history/ingest` — Fetch from OpenAlgo, validate/clean, and persist to PostgreSQL.
- `GET /market-data/history?symbol=...&exchange=NSE&interval=1d` — Query stored OHLCV candles.
- `GET /market-data/fundamentals?symbol=...&exchange=NSE` — Fundamental metrics (returns `null` for unavailable provider fields).
- `WS /ws/market-data?token=<jwt>` — Authenticated WebSocket stream for live quotes.

## Quantitative Analytics, Backtesting & ML
- `POST /analytics/technical` — Compute SMA, EMA, RSI, MACD, Bollinger Bands, ATR, VWAP, Stochastic, ADX, OBV.
- `POST /analytics/portfolio/metrics` — Compute return, volatility, Sharpe, Sortino, max drawdown, beta, correlation, HHI exposure.
- `GET /analytics/portfolio/{portfolio_id}/risk` — Portfolio risk analytics from stored candles.
- `POST /backtest/run` — Execute causal OHLCV strategy backtest (`sma_crossover`, `rsi_mean_reversion`, `bollinger_breakout`).
- `POST /ml/train` — Train & version ML model with chronological split + `TimeSeriesSplit`.
- `POST /ml/predict` — Generate prediction with confidence & disclaimer.
- `GET /ml/models` — List saved model metadata.
