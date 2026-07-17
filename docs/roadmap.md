# Roadmap

## Phase 0 - Documentation and Contracts

Done when:

- Build-ready docs exist in `docs/`.
- MVP, post-MVP V1, and V2 boundaries are clear.
- Branch flow is `dev -> qual -> main`.
- API and schema contracts define only the MVP surface plus clearly deferred areas.

## Phase 1 - Project Skeleton

Build:

- FastAPI backend skeleton.
- React/Vite/TypeScript frontend skeleton.
- Docker Compose for backend, frontend, Redis, Celery worker, and Celery beat.
- MariaDB connection configuration.
- SQLAlchemy and Alembic setup.
- Basic health endpoint.
- Pytest and Vitest setup.

Done when:

- Docker Compose starts.
- Backend health endpoint returns success.
- Frontend renders a basic app shell.
- Backend and frontend baseline tests pass.
- First migration applies to a fresh database.

## Phase 2 - Auth, Setup, and Settings

Build:

- First-run setup wizard.
- Single-admin account creation.
- Hashed password storage.
- Session auth and logout.
- Settings storage.
- Admin settings page for post-setup credential and runtime configuration updates.
- Secret masking and redaction.
- MariaDB, Alpaca, and OpenAI validation endpoints.

Done when:

- Fresh app blocks normal use until setup is complete.
- Admin can log in and log out.
- Secret settings are never returned in plaintext.
- Auth and settings tests pass.

## Phase 3 - Job Infrastructure

Build:

- Celery/Redis integration.
- Durable `jobs` and `job_events` tables.
- Job status/progress API.
- SSE job progress endpoint.
- Job detail UI.

Done when:

- A sample job can be queued, progress, complete, and fail with durable status.
- UI shows job progress.
- Job tests pass.

## Phase 4 - Stocks, Watchlist, and Prices

Build:

- Stock and watchlist tables.
- Manual watchlist UI.
- CSV import.
- Alpaca daily historical price client.
- Daily price import job.
- Price freshness status.

Done when:

- User can add/remove symbols and import CSV.
- Price import job stores daily candles for watchlisted symbols.
- Tests cover validation, mocked Alpaca calls, and job behavior.

## Phase 5 - Articles and OpenAI Audit

Status: implemented for MVP qualification.

Build:

- Source and article tables.
- RSS/free-source ingestion job.
- Article content storage.
- OpenAI service wrapper.
- OpenAI audit/cost tracking.
- Article summary, article-to-stock linking, sentiment, impact, and confidence.

Done when:

- Configured source ingestion stores articles.
- Analysis creates structured article-stock links.
- Prompt/response references and usage metrics are stored.
- OpenAI is mocked in automated tests.

## Phase 6 - Recommendations and Dashboard Alerts

Status: implemented for MVP qualification.

Build:

- Balanced scoring profile.
- Basic recommendation generation.
- Recommendation detail view.
- Dashboard recommendation summary.
- Dashboard-only alert generation and acknowledgement.
- Manual recommendation decision: accepted/rejected/ignored.

Done when:

- User can generate and review a Balanced-profile recommendation.
- Recommendation links to supporting article/price evidence.
- Dashboard alert appears for generated signals.
- No trading action is possible.

## Phase 7 - MVP Qualification

Status: implemented; run `docs/mvp-qualification.md` before branch promotion.

Build:

- Health dashboard.
- Data freshness checks.
- Test/demo data isolation checks.
- Documentation updates for actual commands.
- Manual smoke checklist execution.

Done when:

- MVP acceptance criteria in `requirements.md` pass.
- `dev` can be promoted to `qual`.
- `qual` can be promoted to `main` after manual qualification.

## Post-MVP V1 Phases

Add these only after MVP is qualified:

- Email and email-to-SMS notifications.
- Portfolio position entry and portfolio risk alerts.
- SEC EDGAR ingestion and analysis.
- Free fundamentals ingestion.
- Source/author reliability and claim outcome evaluation.
- Daily reports.
- Backup/restore and maintenance mode.
- CSV/PDF exports.
- Chat agent with proposal-and-confirmation workflows.
- Backtesting.
- Simulated portfolios.

Backtesting and simulated portfolios remain non-broker, non-trading features.

## V2 Direction

V2 may explore Alpaca trading, paper trading, or automated trading only after a separate trading safety design is written and approved. V2 trading work must not reuse MVP/V1 research actions as implicit order authority.
