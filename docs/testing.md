# Testing

## Test Commands

Final commands may change once the app is scaffolded. The intended defaults are:

```bash
make test
```

Individual suites:

```bash
make backend-test
make frontend-test
make frontend-build
make audit
make migrate-test
```

## Backend Test Scope

MVP backend tests must cover:

- Setup status and setup completion.
- Admin password hashing and login/logout.
- Auth-required API behavior.
- Settings validation without leaking secrets.
- Watchlist add/remove/import validation.
- Alpaca client behavior with mocks.
- Daily price import job behavior with mocks.
- RSS/article ingestion with fixture content.
- OpenAI client behavior with mocks.
- Article analysis structured-output validation.
- Balanced recommendation scoring.
- Dashboard alert generation.
- Job status transitions and failure recording.
- Audit log creation for sensitive actions.
- Test/demo data exclusion defaults.

## Frontend Test Scope

MVP frontend tests must cover:

- Setup wizard rendering and validation.
- Login form behavior.
- Dashboard empty, loading, success, and error states.
- Watchlist add/remove/import UI states.
- Article list/detail rendering.
- Recommendation list/detail rendering.
- Alert acknowledgement.
- Job progress display.
- Settings forms with masked secret values.

## Manual MVP Smoke Tests

Run these before promoting `dev` to `qual`:

- Fresh environment starts with setup wizard blocking normal use.
- Setup wizard creates the admin account and validates MariaDB, Alpaca, and OpenAI settings.
- Admin can log in, log out, and return to the dashboard.
- Watchlist symbol can be added manually.
- Watchlist CSV import accepts valid rows and rejects invalid rows.
- Price import job starts, progresses, and stores daily candles.
- Article ingestion job stores articles from configured source fixtures or a configured live RSS source.
- Article analysis job creates article-stock links and OpenAI audit records.
- Balanced recommendation generation creates a recommendation and dashboard alert.
- Health dashboard shows MVP readiness, data freshness, OpenAI audit presence, recommendation/alert counts, test-data isolation, and the non-trading boundary check.
- No UI, API, job, or chat path can place trades.

For the full smoke checklist, use `mvp-qualification.md`.

## Qual to Main Checks

Before promoting from `qual` to `main`:

- Backend tests pass.
- Frontend tests pass.
- Migrations apply to a fresh database.
- Docker Compose stack starts.
- Setup wizard works in a fresh environment.
- Manual MVP smoke tests pass.
- No real credentials are committed.
- Logs and API responses do not expose configured secret values.
- Test/demo data is excluded from production scans, recommendations, alerts, and exports by default.
- Documentation reflects the implemented behavior.

## External Service Testing

Automated tests must mock Alpaca, OpenAI, SMTP, and RSS/network calls by default.

Manual tests may use real credentials only through local environment/configuration. Do not commit credentials or captured responses containing secrets.

## Acceptance Mapping

Every MVP requirement in `requirements.md` must map to:

- At least one backend or frontend automated test, or
- A named manual smoke test when automation is not practical yet.

Post-MVP features must add tests in the same phase that introduces the feature.
