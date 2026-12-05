# QuantForge — Market Data Integration (OpenAlgo & Fenix)

QuantForge uses a provider-independent data layer (`backend/app/market_data/`) supporting **OpenAlgo** and **Fenix** exclusively for market data access and research (no live order execution).

## Architecture
- `schemas/market.py`: Common `OHLCVCandle`, `MarketQuote`, `MarketDepth`, `InstrumentInfo`, `ProviderStatus`, `FundamentalMetrics`.
- `validators/ohlcv_validator.py`: Drops invalid OHLCV rows, normalizes timestamps to UTC, deduplicates by `(symbol, exchange, interval, timestamp, provider)`, sorts chronologically, and detects intraday gaps.
- `normalizers/market_normalizer.py`: Converts OpenAlgo DataFrames/JSON into common schemas.
- `providers/openalgo/client.py`: Wraps `openalgo.api` for historical OHLCV, intraday candles (`1m`, `5m`, `15m`, `30m`, `1h`, `D`), quotes, Level-2 market depth, instrument search, intervals, and WebSocket streaming.
- `providers/fenix/client.py`: Wraps `fenix` for broker abstraction metadata and exchange/instrument constants (order placement intentionally disabled).
- `repositories/candle_repository.py`: PostgreSQL persistence in `market_candles` with upsert deduplication.
- `websocket/stream_router.py`: JWT-authenticated `/ws/market-data` endpoint.

## Known Limitations
1. **Fundamental Data:** OpenAlgo and Fenix are broker/market-feed APIs and do not provide income statements, balance sheets, cash flows, or financial ratios (`P/E`, `P/B`, `ROE`, `ROCE`, etc.). `GET /market-data/fundamentals` returns `data_available: false` with `null` fields and an explicit limitation note.
2. **Live Connectivity:** Requires a running OpenAlgo server and `OPENALGO_API_KEY` in `backend/.env`. Fenix-Pro WebSocket streaming requires external broker credentials and the Fenix-Pro package.
