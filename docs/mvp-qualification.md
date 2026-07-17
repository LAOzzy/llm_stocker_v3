# MVP Qualification

Run this checklist before promoting `dev` to `qual`.

## Automated Gates

```bash
make qual-check
```

## Fresh Stack Smoke

```bash
DATABASE_URL=sqlite:////data/llm_stocker_v3_mvp_smoke.db \
APP_SECRET_KEY=change-this-local-secret \
REDIS_PORT=6380 \
make start
```

Then apply migrations:

```bash
REDIS_PORT=6380 docker compose exec -T backend alembic upgrade head
```

Open:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/api/health`
- Readiness: `http://localhost:8000/api/health/readiness`

## Manual Flow

1. Complete first-run setup.
2. Log in as the local admin.
3. Add one watchlist symbol.
4. Import a CSV with at least one valid and one invalid symbol.
5. Start daily price import when Alpaca credentials are real.
6. Ingest RSS articles from a configured source.
7. Analyze an article when OpenAI credentials are real.
8. Generate Balanced recommendations.
9. Confirm a dashboard alert appears when the signal crosses the configured threshold.
10. Record accepted, rejected, or ignored on a recommendation.
11. Acknowledge a dashboard alert.
12. Confirm MVP health shows the expected warnings or OK checks.
13. Confirm no UI, API, or job exposes trade placement or broker order actions.

Automated tests mock Alpaca, RSS, and OpenAI by default. Live credential checks are manual-only and must not commit secrets or captured secret-bearing responses.
