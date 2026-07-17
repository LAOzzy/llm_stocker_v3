# AGENTS.md

Guidance for Codex and other coding agents working in this repository.

## Source of Truth

- Use `docs/` as the build-ready documentation source.
- Keep `dev_docs/LLM_Stocker_V3_Project_Documentation_First_Draft.md` as historical source material.
- If docs conflict, prefer the more specific MVP contract in `docs/`.

## Current Project Decisions

- First target is the MVP described in `docs/requirements.md`.
- Backtesting and simulated portfolios are deferred until after MVP.
- Branch flow is `dev -> qual -> main`.
- Backend is FastAPI.
- Frontend is React, Vite, and TypeScript.
- Database is MariaDB local to the Raspberry Pi.
- Background jobs use Celery and Redis in Docker Compose.
- ORM and migrations use SQLAlchemy and Alembic.
- Charts use Apache ECharts.
- Job progress uses Server-Sent Events.

## Hard Boundaries

- Do not implement real trade placement in MVP or V1.
- Do not add automated broker/order execution in MVP or V1.
- Do not hard-code credentials.
- Do not commit real `.env` files.
- Do not log API keys, SMTP passwords, session tokens, or decrypted secrets.
- Do not mix test/demo data with production scans, recommendations, alerts, or exports.

## Work Style

- Keep changes scoped to the active phase in `docs/roadmap.md`.
- Update documentation when behavior, commands, environment variables, API shape, or schema changes.
- Add or update tests for new behavior.
- Prefer mocks for Alpaca, OpenAI, SMTP, and external sources in automated tests.
- Use proposal-and-confirmation for destructive operations and LLM-managed configuration changes.

## Verification

Before summarizing implementation work, report:

- Files changed.
- Tests run.
- Any tests not run and why.
- Known issues or deferred items.

For MVP work, verify that no UI, API, job, or chat path can place trades.

