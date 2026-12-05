# QuantForge — Database Schema

PostgreSQL database managed via SQLAlchemy 2 and Alembic (`backend/alembic/versions/`).  
Current head revision: `95c23e8e182d`.

## Tables

### `users`
- `id` (PK, Integer), `username` (String(50), Unique), `email` (String(100), Unique), `hashed_password` (String(255)), `created_at` (DateTime TZ).

### `portfolios`
- `id` (PK, Integer), `name` (String(100)), `user_id` (FK -> `users.id`).

### `transactions`
- `id` (PK, Integer), `asset_name` (String(100)), `transaction_type` (String(10)), `quantity` (Float), `price` (Float), `transaction_date` (DateTime TZ), `portfolio_id` (FK -> `portfolios.id`).

### `instruments` & `historical_prices`
- Legacy/daily equity instrument & price tables (`uq_historical_price_instrument_date`).

### `market_candles`
- Provider-independent multi-interval OHLCV store.
- Columns: `id`, `symbol`, `exchange`, `timestamp` (TZ), `open`, `high`, `low`, `close`, `volume`, `interval`, `provider`, `source_timestamp` (TZ, nullable), `retrieval_timestamp` (TZ).
- Unique constraint: `uq_market_candle_key(symbol, exchange, interval, timestamp, provider)`.

### `watchlists` & `watchlist_items`
- `watchlists`: `id`, `name`, `user_id` (FK -> `users.id` CASCADE), `created_at`.
- `watchlist_items`: `id`, `watchlist_id` (FK -> `watchlists.id` CASCADE), `symbol`, `exchange`, `notes`, `added_at`.
- Unique constraint: `uq_watchlist_item_symbol_exchange(watchlist_id, symbol, exchange)`.

### `oauth_tokens`
- `id`, `user_id` (FK -> `users.id` CASCADE), `provider`, `encrypted_access_token` (Fernet), `expires_at`, `created_at`, `updated_at`.
- Unique constraint: `uq_oauth_token_user_provider(user_id, provider)`.
