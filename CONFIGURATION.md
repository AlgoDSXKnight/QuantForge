# QuantForge — Configuration Reference

All backend settings are loaded from `backend/.env` via `pydantic-settings` (`backend/app/core/config.py`). See `.env.example` for a safe template.

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_HOST` | Yes | — | PostgreSQL host (`localhost`) |
| `DATABASE_PORT` | Yes | — | PostgreSQL port (`5432`) |
| `DATABASE_NAME` | Yes | — | PostgreSQL database name |
| `DATABASE_USER` | Yes | — | PostgreSQL username |
| `DATABASE_PASSWORD` | Yes | — | PostgreSQL password |
| `API_TITLE` | Yes | — | FastAPI title (`QuantForge API`) |
| `API_VERSION` | Yes | — | API version (`0.2.0`) |
| `SECRET_KEY` | Yes | — | JWT signing secret (32+ random chars) |
| `ALGORITHM` | Yes | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Yes | `60` | JWT expiration in minutes |
| `OPENALGO_API_KEY` | No | `""` | OpenAlgo API key for live/historical feeds |
| `OPENALGO_HOST` | No | `http://127.0.0.1:5000` | OpenAlgo REST server URL |
| `OPENALGO_WS_URL` | No | `ws://127.0.0.1:8765` | OpenAlgo WebSocket URL |
| `FENIX_BROKER` | No | `paper` | Fenix broker mode (`paper` by default) |
| `CORS_ORIGINS` | No | `["http://localhost:5173", ...]` | Allowed browser origins |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity |
| `ML_MODELS_DIR` | No | `backend/models_store` | Directory for persisted ML models |
