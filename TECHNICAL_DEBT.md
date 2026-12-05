# QuantForge — Technical Debt Register

**Last Updated:** 2026-11-28

| ID | Severity | Area | Description | Resolution Plan |
|---|---|---|---|---|
| TD-01 | Critical | Security / Auth | `GET /users/{user_id}` in `backend/app/api/routes/user.py` lacks authentication; `GET /users/` exposes all users. | Require `get_current_user` on `GET /users/{user_id}` with `current_user.id == user_id` check; restrict `GET /users/` to current user or remove list-all exposure. |
| TD-02 | High | Error Handling | `POST /users/` and `PUT /users/{user_id}` do not check for duplicate username/email, causing unhandled `IntegrityError` (500). | Validate uniqueness and return HTTP 409 Conflict; add global `IntegrityError` handler. |
| TD-03 | High | Dead Code | `backend/app/api/user.py` is an unused stub router duplicating `routes/user.py`. | Remove `backend/app/api/user.py`. |
| TD-04 | Medium | Observability | `health.py` router is not registered in `main.py`; `upstox.py` uses `print()` instead of structured logging. | Register `health_router` in `main.py`; configure structured Python `logging` across all modules. |
| TD-05 | Medium | Configuration | Root `.env.example` is empty; `backend/requirements.txt` is missing runtime/test dependencies (`numpy`, `pandas`, `passlib`, `bcrypt`, etc.). | Populate `.env.example` with safe placeholders; sync `backend/requirements.txt`. |
| TD-06 | High | Market Data | `market_service.py` uses hardcoded mock prices; `market_data_service.py` uses `yfinance` without abstraction or multi-interval support. | Replace with provider-independent `market_data/` layer supporting OpenAlgo and Fenix, with DB-backed price lookup and fallback. |
| TD-07 | Medium | Migrations | `54884cc31fc3_initial_migration.py` is empty; `0454bdebe272` alters `users` assuming it exists (created earlier via `create_all`). | Verify/repair migration chain so `alembic upgrade head` works on a completely clean PostgreSQL database. |
| TD-08 | Medium | CORS | `CORSMiddleware` is missing from `main.py`, preventing browser frontend API calls. | Configure `CORSMiddleware` with configurable `CORS_ORIGINS` setting. |
| TD-09 | Low | Performance | `dashboard_service.py` and `portfolio_service.py` look up prices per asset in loops. | Introduce batch price lookup in market data repository/service. |
| TD-10 | Low | Code Quality | `backend/test_db.py`, `test_security.py`, `create_tables.py` are ad-hoc root scripts; `historical_price.py` has `# pyrefly: ignore` comments. | Document or organize scripts cleanly; keep existing working code intact. |
