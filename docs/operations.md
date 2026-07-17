# Operations

## Branch Flow

Use:

```text
dev -> qual -> main
```

- `dev`: active development and unit testing.
- `qual`: qualification testing.
- `main`: stable deployment branch.

Do not document any other stable branch name unless the repository branch model is intentionally changed.

## Local Environment

Create `.env.example` with placeholders only:

```text
APP_ENV=development
APP_BASE_URL=http://localhost:8000
FRONTEND_BASE_URL=http://localhost:5173

MARIADB_HOST=host.docker.internal
MARIADB_PORT=3306
MARIADB_DATABASE=llm_stocker_v3
MARIADB_USER=llm_stocker
MARIADB_PASSWORD=change_me

REDIS_URL=redis://redis:6379/0

ALPACA_API_KEY=
ALPACA_SECRET_KEY=
ALPACA_BASE_URL=

OPENAI_API_KEY=
OPENAI_DEFAULT_MODEL=

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true

DEFAULT_TIMEZONE=America/New_York
```

Real `.env` files must remain untracked.

## Admin Settings

After first-run setup, use the authenticated dashboard's Admin settings page to update local runtime settings and stored credentials.

- Secret fields are intentionally blank in the form.
- Leaving a secret field blank preserves the existing stored value.
- Entering a new secret replaces the stored encrypted value.
- Settings responses and UI lists must continue to show masked secret values only.
- Alpaca market data requests use `alpaca.data_base_url`; do not use the paper-trading broker URL for price import jobs.

## Local Development Commands

Implemented local commands:

```bash
cp .env.example .env
```

```bash
make bootstrap
```

```bash
make start
```

The Makefile defaults `REDIS_PORT` to `6380` because local developer machines often already have Redis on `6379`. Override it when needed:

```bash
REDIS_PORT=6379 make start
```

```bash
make migrate
make test
```

```bash
make health
make status
make logs
make stop
```

MVP qualification checklist:

```bash
make test
make frontend-build
make migrate-test
make audit
```

Then execute `docs/mvp-qualification.md` for the manual smoke flow.

## Raspberry Pi Deployment

Deployment target:

- Raspberry Pi 5 with 16 GB RAM.
- Docker and Docker Compose plugin installed.
- MariaDB installed directly on the Pi.
- App services running through Docker Compose.

Deployment steps:

1. Install Docker and Docker Compose plugin.
2. Install MariaDB locally.
3. Create database and app user.
4. Clone the repo.
5. Checkout `main` for stable deployment.
6. Create local `.env` or complete first-run setup.
7. Start Docker Compose stack.
8. Apply migrations.
9. Confirm health endpoint and health dashboard.
10. Configure backup target after backup feature exists.

## Promotion Checklists

### Dev to Qual

- Backend tests pass.
- Frontend tests pass.
- Migrations apply to a fresh development database.
- Seed/test data loads with `data_classification = TEST`.
- Docker Compose stack starts.
- First-run wizard works in a fresh environment.
- No real API keys, secrets, or local-only settings are committed.
- Affected-feature manual smoke tests pass.
- Documentation is updated.

### Qual to Main

- Full MVP or release-specific qualification checklist passes.
- Health dashboard shows expected status.
- Alpaca configured-credential fetch test passes when credentials are available.
- OpenAI model list/test call passes when credentials are available.
- Recommendation generation test passes.
- Backup/restore test passes once those features exist.
- No test/demo data appears in production scans, recommendations, alerts, or exports unless explicitly enabled.
- User-facing documentation is current.

## Backup Baseline

MVP does not require a full backup/restore wizard.

Post-MVP backup features must cover:

- MariaDB dump.
- Article content/archive storage.
- SEC filing archive storage after SEC ingestion exists.
- Configuration/settings without exposing plaintext secrets.
- Relevant logs with secret redaction.
- Restore point validation before execution.
- Confirmation before restore.

## Maintenance Mode

Maintenance mode is post-MVP.

When implemented, it must pause scans, nonessential background jobs, alerts, notifications, and scheduled backups unless explicitly configured otherwise. Admin access and health visibility must remain available.
