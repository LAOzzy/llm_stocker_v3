# LLM Stocker V3

Local stock research and alerting application. MVP and V1 are decision-support only: they do not place trades, submit orders, or automate broker actions.

## Current MVP Stack

- Backend: FastAPI.
- Frontend: React, Vite, TypeScript.
- Database: MariaDB configured as an external/local service.
- ORM and migrations: SQLAlchemy and Alembic.
- Background services: Redis, Celery worker, and Celery beat through Docker Compose.

## Quick Start

Create local environment configuration:

```bash
cp .env.example .env
```

Install local test dependencies:

```bash
make bootstrap
```

Start the scaffold:

```bash
make start
```

Open:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/api/health`
- MVP health dashboard: `http://localhost:8000/api/health/dashboard` after login

## Tests

```bash
make test
make frontend-build
make migrate-test
make audit
```

Useful commands:

```bash
make help
make status
make health
make logs
make stop
```

See `docs/` for the build-ready project documentation.
