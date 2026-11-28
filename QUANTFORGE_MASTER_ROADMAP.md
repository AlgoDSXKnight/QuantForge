# QuantForge — Master Roadmap

> **Purpose:** The single source of truth for QuantForge's product scope, architecture, engineering standards, progress, and conversation handoffs.
>
> **Repository:** https://github.com/AlgoDSXKnight/QuantForge  
> **Primary branch:** `main`  
> **Local project root:** `C:\Users\tejas\Projects\QuantForge`  
> **Backend directory:** `backend`  
> **Last roadmap update:** 2026-11-28

---

## 1. Product vision

QuantForge is a quantitative research and portfolio analytics platform. It should bring together market data, portfolio management, derivatives analytics, strategy backtesting, data engineering, and machine-learning-assisted research in one coherent application.

The goal is a credible, demonstrable, well-tested portfolio project—not a collection of disconnected technology integrations.

### Target capabilities

1. Secure user accounts and provider authentication.
2. Connect to market-data providers, beginning with Upstox.
3. Store and manage instruments, historical prices, portfolios, and transactions.
4. Analyze options and other derivatives using reliable market data.
5. Build, run, and evaluate repeatable trading-strategy backtests.
6. Engineer features and process larger historical datasets.
7. Use machine learning for research and signal exploration, with honest evaluation.
8. Present research, portfolio, and analytics workflows through a polished web interface.
9. Support useful document/report workflows through SharePoint.
10. Be testable, secure, documented, and deployable.

---

## 2. Architecture principles

Keep the architecture modular. Integrations must serve a real product capability and must not become technology-name checkboxes.

| Layer | Responsibility | Primary technology |
|---|---|---|
| Web application | User workflows, charts, dashboards | React, Vite |
| API/application | Authentication, portfolios, transactions, orchestration | FastAPI |
| Primary persistence | Users, portfolios, transactions, instruments, tokens, application records | PostgreSQL |
| Lightweight persistence | Local development, isolated tests, small experiments where appropriate | SQLite |
| Quantitative core | Pricing, options analytics, indicators, strategies, backtesting | Python |
| Data engineering | Batch processing, historical data preparation, feature engineering at scale | Apache Spark |
| Managed analytics/ML | Managed data and ML workflows when justified | Databricks |
| External market data | Market and options data provider integration | Upstox initially |
| Enterprise documents | Research documents, generated reports, document workflows | SharePoint |
| ML research | Experiments, model evaluation, signal research | Python ML ecosystem |

### Technology boundaries

- **PostgreSQL remains the production application database.** SQLite is not a production replacement.
- **SQLite** should support lightweight local/testing workflows or clearly scoped standalone experiments. Avoid maintaining two competing sources of truth.
- **Spark** is for workloads that benefit from distributed/batch processing. Do not force Spark into small interactive API requests.
- **Databricks** should host or orchestrate meaningful managed analytics/ML workflows. Avoid duplicating local Spark functionality without a reason.
- **SharePoint** is for document and research-report integration, not application database storage.
- **Upstox credentials and tokens** must never be exposed in frontend responses, logs, source control, or handoff reports.

---

## 3. Current project baseline

This section records the latest known state from the development handoff. Verify against the repository before changing files; conversation notes can become stale.

### Environment

- Windows, PowerShell
- Python 3.13
- Backend virtual environment: `backend\.venv`
- FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, Pydantic Settings
- PostgreSQL on localhost, port 5432
- Backend tests run with:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest -q
  ```

### Known backend structure and functionality

- Existing FastAPI application and routers for users, portfolios, transactions, holdings, dashboard, and summary.
- SQLAlchemy models include users, portfolios, transactions, instruments, historical prices, and OAuth tokens.
- Upstox option-chain client exists.
- Configuration is loaded from `backend\.env`.
- `.env` is ignored by Git and must remain untracked.
- Alembic is configured to use the application database engine rather than hardcoded credentials.
- OAuth token encryption uses Fernet and `UPSTOX_TOKEN_ENCRYPTION_KEY` from environment configuration.
- OAuth token table migration has been applied.

### Recent known checkpoints

- Task 35 checkpoint: `635c26a Fix Alembic configuration and dependency management`
- OAuth token table migration revision: `6e2d19e66e11`
- Alembic was last reported at head: `6e2d19e66e11`
- Pre-OAuth full test suite: 464 passed.
- Token encryption round-trip and plaintext-storage checks: passed.
- Six token-encryption tests were added/in progress; the latest handoff says the user reported they were done, but exact pytest output was not included here. Re-run focused and full tests before relying on that result.

### Current work in progress

**Task 36 — Upstox OAuth 2.0 authentication**

Known completed parts:
- `OAuthToken` model and migration.
- Model registered in `alembic/env.py`.
- Fernet encryption/decryption service.
- Encryption key configuration in application settings.
- `.env` ignore check passed.

Next known action:
- Continue implementing the token storage/retrieval service, following the existing repository conventions.
- First inspect current `app` directory structure and relevant auth/database service patterns.
- Then implement and test one logical layer at a time.

Do not assume every detail above still matches the working tree. Inspect before editing.

---

## 4. Roadmap and work packages

The roadmap is intentionally organized by outcomes rather than fixed task numbers. Break work into small, independently testable tasks. Task numbering can change as scope is refined; the work-package names and acceptance criteria are the stable reference.

Status legend: `NOT STARTED` · `IN PROGRESS` · `BLOCKED` · `DONE` · `DEFERRED`

### WP-01 — Upstox OAuth and secure provider credentials
**Status: IN PROGRESS**

Scope:
- Complete per-user OAuth authorization-code flow.
- Generate and validate cryptographically random OAuth `state`.
- Use secure, short-lived state cookie handling.
- Exchange authorization code server-side.
- Encrypt provider access tokens before persistence.
- Store token ownership per authenticated user and provider.
- Handle token expiry and replacement safely.
- Provide status/disconnect operations without exposing token material.
- Integrate stored credentials with market-data clients.

Acceptance criteria:
- OAuth state mismatch, missing state, expired state, and callback errors are handled safely.
- Tokens are encrypted at rest and never returned to the browser.
- A user cannot read, replace, or disconnect another user's provider token.
- Secrets and tokens are absent from logs and API error responses.
- Tests cover success, failures, expiry, isolation, and encryption.
- OAuth flow is verified against current official Upstox documentation.

### WP-02 — Market-data reliability
**Status: NOT STARTED**

Scope:
- Audit Upstox client and provider response handling.
- Validate request parameters, response schemas, timeouts, retries, and rate-limit behavior.
- Normalize instruments, timestamps, expiry dates, strikes, and market values.
- Persist useful historical/market data with clear provenance.
- Handle missing, stale, malformed, and unavailable data.
- Add provider-independent interfaces where useful.

Acceptance criteria:
- Provider errors are mapped to safe, useful application errors.
- Data normalization is deterministic and tested.
- No fabricated market data is presented as live data.
- API calls have sensible timeouts and bounded retry behavior.
- Integration tests use controlled fixtures; live tests are optional and never required for the normal test suite.

### WP-03 — Quantitative and options analytics
**Status: NOT STARTED**

Scope:
- Audit existing quantitative code before adding new modules.
- Define and test core option analytics (for example, payoff, intrinsic/time value, option-chain summaries, and Greeks where data/model assumptions are explicit).
- Validate units, sign conventions, expiry handling, and edge cases.
- Keep pure mathematical calculations separate from API and database code.
- Add explainable outputs and calculation assumptions.

Acceptance criteria:
- Core calculations have deterministic unit tests and independently checked examples.
- Invalid inputs and missing market data are handled explicitly.
- Model assumptions and limitations are documented.
- Analytics are not presented as financial advice or guaranteed predictions.

### WP-04 — Portfolio and transaction workflows
**Status: NOT STARTED — existing features require audit**

Scope:
- Audit user, portfolio, transaction, holding, dashboard, and summary functionality.
- Verify authorization and ownership checks on every resource.
- Validate transaction arithmetic, fees, quantities, and timestamps.
- Define treatment of corporate actions, cash, and realized/unrealized P&L where in scope.
- Add consistent pagination, filtering, and validation.

Acceptance criteria:
- Users can only access their own records.
- Portfolio calculations reconcile against test fixtures.
- Invalid transactions cannot corrupt balances or holdings.
- API behavior and data definitions are documented.

### WP-05 — Strategy backtesting
**Status: NOT STARTED**

Scope:
- Define a clean strategy interface and historical data contract.
- Implement event/time-aware backtesting with realistic execution assumptions.
- Account for fees, slippage, position sizing, and data availability.
- Prevent look-ahead bias and survivorship/data leakage where applicable.
- Report return, drawdown, volatility, trade statistics, and benchmark comparisons.
- Persist runs and configuration for reproducibility.

Acceptance criteria:
- Backtests are reproducible from recorded inputs/configuration.
- Tests catch look-ahead and timestamp-alignment errors.
- Fees and slippage are applied consistently.
- Metrics are validated against small hand-calculated examples.
- Results clearly state assumptions and limitations.

### WP-06 — SQLite support
**Status: NOT STARTED**

Scope:
- Identify a specific lightweight use case before implementation.
- Configure SQLAlchemy and Alembic/test setup for SQLite only where compatible.
- Handle differences in foreign keys, constraints, types, and migrations.
- Keep PostgreSQL as the primary application database.

Acceptance criteria:
- A documented local/test workflow uses SQLite successfully.
- Relevant tests run against SQLite and PostgreSQL where behavior differs.
- SQLite-specific limitations are documented.
- No accidental production fallback from PostgreSQL to SQLite.

### WP-07 — Data engineering with Apache Spark
**Status: NOT STARTED**

Scope:
- Identify batch workloads that justify Spark (large historical option datasets, feature generation, or research backfills).
- Define input/output contracts and partitioning strategy.
- Build an isolated Spark processing pipeline.
- Validate output against a small trusted Python reference implementation.
- Add repeatable local execution instructions compatible with available hardware.

Acceptance criteria:
- Spark is used for a meaningful batch workload, not a trivial demo.
- Pipeline is deterministic for fixed input/configuration.
- Data quality checks detect duplicates, gaps, invalid values, and schema drift.
- Local resource requirements and execution steps are documented.

### WP-08 — Databricks analytics/ML workflows
**Status: NOT STARTED**

Scope:
- Decide the exact Databricks use case after WP-07 design.
- Define workspace, storage, secrets, job, and environment requirements.
- Integrate a managed notebook/job or ML workflow.
- Keep credentials out of source control.
- Document cost controls and a way to develop/test locally when cloud access is unavailable.

Acceptance criteria:
- At least one meaningful end-to-end managed workflow is demonstrated.
- Inputs/outputs and reproducibility are documented.
- Cloud costs and required account access are made explicit.
- The core app remains usable without a live Databricks workspace.

### WP-09 — SharePoint document integration
**Status: NOT STARTED**

Scope:
- Define document use cases (research notes, generated reports, approved document retrieval).
- Select supported Microsoft authentication and Graph/SharePoint access model.
- Implement least-privilege access and safe credential storage.
- Handle upload/download metadata, permissions, errors, and file size constraints.
- Avoid syncing unnecessary personal or sensitive documents.

Acceptance criteria:
- Integration uses explicit authorization and least privilege.
- Document operations are scoped to configured locations.
- Secrets and document contents are not leaked in logs.
- Integration can be tested with mocks/fixtures and configured independently.

### WP-10 — ML research and evaluation
**Status: NOT STARTED**

Scope:
- Define research questions before selecting models.
- Build leakage-safe time-series datasets and walk-forward evaluation.
- Establish simple baselines before complex models.
- Explore volatility/regime/forecasting or signal research only where data supports it.
- Track features, parameters, data windows, and experiment results.
- Compare models against naive and financial baselines.

Acceptance criteria:
- No random train/test split for time-ordered forecasting without justification.
- Features use only information available at prediction time.
- Results include out-of-sample evaluation and uncertainty/limitations.
- No claim of predictive power based only on in-sample results.
- Model artifacts and experiment metadata are reproducible.

### WP-11 — React application and user experience
**Status: NOT STARTED — existing frontend requires audit**

Scope:
- Inspect current frontend before redesigning.
- Build coherent authentication and provider-connection flows.
- Provide portfolio, instruments, market data, options, analytics, and backtest views.
- Add clear loading, empty, error, and stale-data states.
- Make charts interpretable and responsive.
- Keep API contracts typed/validated where practical.

Acceptance criteria:
- Primary user journeys work end-to-end against the backend.
- No secrets or provider access tokens are stored in unsafe browser locations.
- UI communicates data freshness and calculation assumptions.
- Errors are actionable and do not expose internals.
- Basic accessibility and responsive behavior are checked.

### WP-12 — Security, quality, deployment, and documentation
**Status: NOT STARTED — continuous work**

Scope:
- Review authentication, authorization, CORS, validation, rate limits, and secret handling.
- Add migration and backup/restore guidance.
- Add structured logging without sensitive values.
- Add linting/type checks where practical.
- Establish CI for tests and static checks.
- Document local setup, configuration, architecture, API, data flows, and deployment.
- Prepare a reliable demo workflow and sample/synthetic fixtures.

Acceptance criteria:
- Full test suite and static checks pass in a clean environment.
- No secrets are committed.
- Database migrations can be applied from a clean database.
- Deployment configuration is reproducible and documented.
- README and screenshots/demo instructions reflect actual functionality.

---

## 5. Engineering workflow — mandatory for each task

Use this sequence. Do not skip quality gates to make faster progress.

1. **Orient:** confirm current directory, branch, Git status, and relevant files.
2. **Inspect:** read existing implementation and tests before editing.
3. **Specify:** state the task's purpose, scope, files likely affected, and acceptance criteria.
4. **Implement:** make the smallest coherent change. Avoid unrelated refactors.
5. **Focused tests:** run tests for the changed behavior.
6. **Regression tests:** run the full suite at appropriate milestones and before integration checkpoints.
7. **Review:** inspect `git diff`, check for secrets, unsafe logging, authorization gaps, and unintended files.
8. **Checkpoint:** commit a coherent, tested unit of work. Do not commit failing or unreviewed code.
9. **Record:** update this roadmap with status, commit, tests, and next action.
10. **Handoff:** produce a compact session report before switching conversations.

### PowerShell conventions

Run commands from the directory explicitly stated. If the prompt already shows `...\QuantForge\backend>`, do not `cd backend` again.

Use the virtual environment's executables directly:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\alembic.exe current
git status --short --branch
git diff --check
```

Do not print `.env` values. To inspect only variable names, use a safe command that never emits values.

---

## 6. Security rules

- Never commit `.env`, credentials, OAuth codes, access/refresh/extended tokens, encryption keys, private keys, or database passwords.
- Never paste secrets into chat or terminal commands that echo them.
- Rotate any credential that has been exposed in source control, logs, screenshots, or conversation.
- Encrypt provider tokens at rest; keep encryption keys separate from the database.
- Never return provider tokens to the frontend.
- Validate OAuth `state` and bind credentials to the authenticated user.
- Enforce object-level authorization on every user-owned resource.
- Use timeouts and bounded retries for external HTTP requests.
- Do not log authorization headers, tokens, passwords, or sensitive request bodies.
- Use least-privilege permissions for external integrations.
- Treat market data and ML outputs as potentially incomplete; communicate freshness and limitations.

---

## 7. Git and conversation continuity

### Git policy

- Keep `main` stable and testable.
- Small, related tasks may be committed directly to `main` in this solo project workflow.
- Use a feature branch for a substantial or risky feature when isolation provides real value—not merely because a new chat was started.
- Never force-push or rewrite history as a routine cleanup.
- Before a commit, inspect staged files and confirm `.env` and local artifacts are excluded.
- Do not push unless explicitly requested.

### Session handoff template

At the end of every development session, create a report in this format and update the project roadmap when appropriate:

```text
QUANTFORGE HANDOFF

Date:
Repository:
Current branch:
Working directory:

Current work package:
Current task:
Task status:

Completed in this session:
- ...

Files created/modified:
- ...

Tests run:
- Command:
- Result:

Database/migration state:
- ...

Git:
- Latest commit:
- Working tree:
- Uncommitted changes:

Known issues / blockers:
- ...

Next exact action:
1. ...

Important constraints:
- Do not repeat completed work.
- Inspect current files before modifying.
- Do not expose secrets.
```

A new conversation should start by receiving this roadmap and the latest handoff report. The roadmap is the durable project record; the handoff report describes the exact current working state.

---

## 8. Progress tracker

Update this table as work is verified. Do not mark a work package done based only on code being written.

| Work package | Status | Verified checkpoint / notes |
|---|---|---|
| WP-01 Upstox OAuth | IN PROGRESS | OAuth token model/migration and encryption service known to exist; token persistence/service and remaining flow still to verify |
| WP-02 Market-data reliability | NOT STARTED | Existing Upstox option-chain client; audit pending |
| WP-03 Quantitative/options analytics | NOT STARTED | Audit existing code pending |
| WP-04 Portfolio workflows | NOT STARTED | Existing backend routers/models; audit and tests pending |
| WP-05 Backtesting | NOT STARTED | Scope and implementation audit pending |
| WP-06 SQLite | NOT STARTED | Use case and compatibility plan pending |
| WP-07 Apache Spark | NOT STARTED | Batch workload selection pending |
| WP-08 Databricks | NOT STARTED | Use case and workspace plan pending |
| WP-09 SharePoint | NOT STARTED | Document use case and permissions plan pending |
| WP-10 ML research | NOT STARTED | Research question and data audit pending |
| WP-11 React frontend | NOT STARTED | Existing frontend audit pending |
| WP-12 Security/deployment/docs | NOT STARTED | Continuous; final hardening pending |

---

## 9. Immediate next steps

1. Resume **WP-01 / Task 36**; do not restart the OAuth model, migration, or encryption work without evidence of a defect.
2. Inspect the current backend directory structure and existing authentication/service patterns.
3. Implement the per-user OAuth token storage/retrieval service.
4. Add focused tests for persistence, encryption boundaries, ownership, and failure behavior.
5. Continue through OAuth state, authorization URL, callback/token exchange, expiry handling, and market-data client integration.
6. Re-run the full test suite, inspect the diff, and create a stable Git checkpoint.
7. Update this roadmap and handoff report before moving to WP-02.

**Current next command (from `backend`):**

```powershell
Get-ChildItem app -Directory | Select-Object -ExpandProperty Name
```

---

## 10. Definition of project completion

QuantForge is complete when:

- The documented primary user journeys work end-to-end.
- Core quantitative calculations and backtests are validated and reproducible.
- Provider authentication and user data isolation meet the security requirements.
- PostgreSQL is the reliable primary application store; SQLite has a defined and tested secondary role.
- Spark, Databricks, and SharePoint each deliver a real, demonstrated capability—or are explicitly removed from scope with a documented reason.
- ML claims are based on leakage-safe out-of-sample evaluation.
- Frontend states, API errors, and data freshness are understandable.
- Migrations, tests, setup, configuration, and deployment are documented.
- The repository contains no secrets and the full quality checks pass from a clean checkout.

**Quality takes priority over a target task count or deadline.**
