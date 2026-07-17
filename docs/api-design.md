# API Design

## API Conventions

- Base path: `/api`.
- Format: JSON request and response bodies.
- Authentication: session cookie after login.
- Mutating endpoints require CSRF protection.
- Long-running work returns a job record.
- Job progress streams over Server-Sent Events.
- Error responses use a consistent shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Human-readable summary",
    "details": {}
  }
}
```

## MVP Endpoint Groups

### Auth and Setup

```text
GET  /api/setup/status
POST /api/setup/complete
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

`/api/setup/status` returns whether the first-run wizard must block normal app use.

`/api/setup/complete` creates the local admin account and stores initial required settings.

### Settings

```text
GET   /api/settings
PATCH /api/settings
POST  /api/settings/test-mariadb
POST  /api/settings/test-alpaca
POST  /api/settings/test-openai
GET   /api/settings/openai/models
```

Settings responses must never include decrypted secret values.

`PATCH /api/settings` accepts `{ "settings": { "<key>": <value> } }`. Blank values for secret keys preserve the existing stored secret; nonblank secret values replace the encrypted stored value. Supported MVP admin-page keys are:

- `mariadb.host`
- `mariadb.port`
- `mariadb.database`
- `mariadb.user`
- `mariadb.password`
- `alpaca.api_key`
- `alpaca.secret_key`
- `alpaca.data_base_url`
- `openai.api_key`
- `openai.default_model`
- `openai.base_url`
- `alerts.basic_threshold`

### Stocks and Watchlists

```text
GET    /api/stocks
GET    /api/stocks/{symbol}
GET    /api/watchlist
POST   /api/watchlist/symbols
DELETE /api/watchlist/symbols/{symbol}
POST   /api/watchlist/import-csv
```

MVP uses a single watchlist. Multiple watchlists can be added after MVP if needed.

### Prices

```text
POST /api/prices/import
GET  /api/prices/{symbol}/daily
GET  /api/prices/freshness
```

`POST /api/prices/import` starts a Celery job and returns the job summary.

### Articles

```text
GET  /api/articles
GET  /api/articles/{id}
POST /api/articles/ingest
POST /api/articles/{id}/analyze
```

Article analysis is a background job. Article responses include linked symbols, summary, sentiment, impact, confidence, and audit references when available.

### Recommendations

```text
GET  /api/recommendations
GET  /api/recommendations/{id}
POST /api/recommendations/generate
POST /api/recommendations/{id}/decision
```

MVP supports the Balanced profile only.

Manual decision values:

- `accepted`
- `rejected`
- `ignored`

### Alerts

```text
GET  /api/alerts
POST /api/alerts/{id}/acknowledge
```

MVP alerts are dashboard-only.

### Jobs

```text
GET /api/jobs
GET /api/jobs/{id}
GET /api/jobs/{id}/events
```

`/api/jobs/{id}/events` is an SSE endpoint for progress updates.

### Health

```text
GET /api/health
GET /api/health/readiness
GET /api/health/dashboard
```

`/api/health/dashboard` requires admin authentication and reports MVP readiness checks, data freshness, OpenAI audit presence, recommendation/alert counts, test-data isolation counts, and the non-trading boundary check.

### Audit

```text
GET /api/audit
GET /api/openai-audit
```

Audit endpoints require admin authentication. MVP supports recent-row listing; richer filtering by entity type, action type, date range, and job id can be added after MVP if needed.

## MVP Response Sketches

### Job Summary

```json
{
  "id": 123,
  "type": "price_import",
  "status": "queued",
  "progress_percent": 0,
  "message": "Queued",
  "created_at": "2026-07-01T12:00:00Z"
}
```

### Recommendation Summary

```json
{
  "id": 456,
  "symbol": "DEMO",
  "profile": "balanced",
  "category": "Watch",
  "confidence": 42,
  "score": 18,
  "explanation": "Short explanation for the dashboard.",
  "generated_at": "2026-07-01T12:00:00Z",
  "is_test_data": false
}
```

## Deferred Endpoint Groups

Post-MVP V1 can add endpoint groups for:

- Portfolio positions.
- Email notifications.
- Source and author reliability.
- SEC filings.
- Fundamentals.
- Backtests.
- Simulated portfolios.
- Backup and restore.
- Maintenance mode.
- Chat agent.
- CSV/PDF exports.

Do not implement deferred endpoints until the related data model and acceptance criteria are defined.
