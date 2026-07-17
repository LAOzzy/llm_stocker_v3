# Architecture

## Stack Decisions

- Backend: FastAPI.
- Frontend: React, Vite, TypeScript.
- Database: MariaDB installed locally on the Raspberry Pi.
- ORM and migrations: SQLAlchemy and Alembic.
- Background jobs: Celery workers with Redis broker in Docker Compose.
- Charts: Apache ECharts.
- Job progress updates: Server-Sent Events.
- Packaging: Docker Compose for backend, frontend, Redis, Celery worker, and Celery beat.

MariaDB is intentionally outside Docker Compose so the Raspberry Pi can manage database storage and backups directly.

## Runtime Components

```text
React frontend
  |
  | REST API, session cookie, SSE for job progress
  v
FastAPI backend
  |
  | SQLAlchemy
  v
Local MariaDB

FastAPI backend
  |
  | Celery task dispatch
  v
Redis broker -> Celery workers

External services:
- Alpaca market data
- OpenAI API
- RSS/free article sources
- SMTP provider after MVP
- SEC EDGAR after MVP
```

## Backend Boundaries

Use service modules for:

- `auth`: local admin login, session lifecycle, password hashing.
- `settings`: setup state, admin configuration, encrypted credential references.
- `market_data`: Alpaca client, price imports, stock validation.
- `ingestion`: RSS/free-source ingestion and article extraction.
- `analysis`: OpenAI calls, structured parsing, article linking, sentiment/impact.
- `recommendations`: scoring, categories, explanations, decision records.
- `alerts`: alert generation and dashboard notification history.
- `jobs`: Celery dispatch, status tracking, progress events.
- `audit`: user actions, LLM actions, job actions, and OpenAI usage.
- `health`: service status, freshness checks, disk/database checks.

Do not add a trading execution module in MVP or V1. Future trading code belongs behind a separate V2 design.

## Frontend Boundaries

Use page-level routes for:

- Setup wizard.
- Login.
- Dashboard.
- Watchlist.
- Articles.
- Recommendations.
- Jobs.
- Settings.
- Health.

MVP UI should be functional and dense enough for repeated use. Avoid marketing-style pages. Use cards only for repeated items, entity summaries, modals, and framed tool surfaces.

## Background Jobs

Durable job state lives in MariaDB. Redis is only the broker/runtime queue.

MVP job types:

- Alpaca daily price import.
- RSS article ingestion.
- OpenAI article analysis.
- Recommendation generation.
- Health checks.

Post-MVP job types:

- SEC filing download and analysis.
- Fundamentals import.
- Claim outcome evaluation.
- Source/author reliability update.
- Backtesting.
- Simulated portfolio updates.
- Email notification delivery.
- Backup and archive/compression.

Each job stores:

- Type.
- Status.
- Progress percentage when known.
- Current step message.
- Related entity references.
- Failure details.
- Created/started/completed timestamps.

## Security Model

The app is local and single-admin, but it still protects sensitive data.

Required baseline:

- Hash admin passwords with a modern password hash.
- Use secure session cookies.
- Configure CORS for explicit local/frontend origins only.
- Use CSRF protection for cookie-authenticated mutating requests.
- Encrypt API keys and SMTP credentials at rest where practical.
- Redact secrets from logs, audit records, error responses, and job details.
- Require confirmation for destructive actions.
- Protect backup files from casual reads.
- Do not commit real `.env` files or credentials.

## Audit Model

Audit logs must cover:

- Login/logout events.
- Settings changes.
- Credential updates without storing secret values.
- Watchlist changes.
- Job creation, completion, and failure.
- OpenAI prompt/response references and usage metrics.
- LLM proposals, confirmations, and rejected proposals.
- Recommendation generation and user decisions.
- Backup/restore/maintenance actions after those features exist.

OpenAI prompt and response storage must support later redaction/retention controls.

## Data Flow: MVP Recommendation

1. User adds symbols manually or imports a watchlist CSV.
2. Price import job retrieves daily Alpaca candles and stores them.
3. Article ingestion job retrieves configured RSS/free-source articles.
4. Article analysis job links articles to symbols and stores sentiment/impact/confidence.
5. Recommendation job combines price context and article analysis for the Balanced profile.
6. OpenAI generates a human-readable explanation from stored structured context.
7. Dashboard displays recommendation, supporting evidence, data freshness, and alerts.

