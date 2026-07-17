# LLM Stocker V3 Documentation

This directory is the build-ready documentation set for LLM Stocker V3.
The original first draft remains in `dev_docs/` as source material and historical context.

## Build Order

1. Read `requirements.md` for the MVP, V1, and V2 boundaries.
2. Read `architecture.md` for the selected stack, service boundaries, and security model.
3. Use `database-schema.md` and `api-design.md` as the first implementation contracts.
4. Use `testing.md`, `operations.md`, `roadmap.md`, and `mvp-qualification.md` to qualify each implementation phase.

## Current Decisions

- First build target: MVP from the first draft's Section 46.
- Deferred until after MVP: backtesting and simulated portfolios.
- Branch flow: `dev -> qual -> main`.
- Backend: FastAPI.
- Frontend: React, Vite, TypeScript.
- Database: MariaDB installed locally on the Raspberry Pi.
- Background work: Redis and Celery in Docker Compose.
- ORM and migrations: SQLAlchemy and Alembic.
- Job progress transport: Server-Sent Events.
- Secrets: placeholders in examples only; no real credentials committed.
- Current build status: MVP Phase 7 implementation is available for local qualification.

## Non-Negotiable Boundary

MVP and V1 are decision-support systems. They may generate research signals, alerts, explanations, and simulated/non-broker results, but they must not place real trades, submit orders, automate broker actions, or imply regulated financial advice.
