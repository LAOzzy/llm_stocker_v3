SHELL := /bin/bash
.DEFAULT_GOAL := help

COMPOSE ?= docker compose
PYTHON ?= python3
REDIS_PORT ?= 6380
BACKEND_URL ?= http://localhost:8000
FRONTEND_URL ?= http://localhost:5173

BACKEND_DIR := backend
FRONTEND_DIR := frontend
BACKEND_VENV := $(BACKEND_DIR)/.venv
BACKEND_PY := $(BACKEND_VENV)/bin/python
ALEMBIC := $(BACKEND_VENV)/bin/alembic

.PHONY: help bootstrap backend-install frontend-install start up stop down restart status ps \
		logs logs-once health backend-test frontend-test test frontend-build build audit migrate \
		migrate-test qual-check clean compose-up compose-down

help:
	@printf "LLM Stocker V3 commands\n\n"
	@printf "Setup:\n"
	@printf "  make bootstrap       Install backend and frontend dependencies\n"
	@printf "  make backend-install Create/update backend virtualenv dependencies\n"
	@printf "  make frontend-install Install frontend dependencies with npm ci\n\n"
	@printf "Run:\n"
	@printf "  make start           Build and start Docker Compose services\n"
	@printf "  make stop            Stop Docker Compose services\n"
	@printf "  make restart         Restart Docker Compose services\n"
	@printf "  make status          Show Docker Compose service status\n"
	@printf "  make logs            Follow service logs\n"
	@printf "  make logs-once       Print recent service logs once\n"
	@printf "  make health          Check backend and frontend HTTP health\n\n"
	@printf "Verify:\n"
	@printf "  make test            Run backend and frontend tests\n"
	@printf "  make backend-test    Run backend pytest suite\n"
	@printf "  make frontend-test   Run frontend Vitest suite\n"
	@printf "  make build           Run frontend production build\n"
	@printf "  make audit           Run frontend npm audit\n"
	@printf "  make migrate-test    Verify Alembic wiring with a temp SQLite DB\n"
	@printf "  make qual-check      Run MVP automated qualification gate\n\n"
	@printf "Database:\n"
	@printf "  make migrate         Apply Alembic migrations to configured DB\n\n"
	@printf "Defaults: REDIS_PORT=$(REDIS_PORT), BACKEND_URL=$(BACKEND_URL), FRONTEND_URL=$(FRONTEND_URL)\n"

bootstrap: backend-install frontend-install

$(BACKEND_PY):
	cd $(BACKEND_DIR) && $(PYTHON) -m venv .venv

backend-install: $(BACKEND_PY)
	cd $(BACKEND_DIR) && .venv/bin/python -m pip install --upgrade pip
	cd $(BACKEND_DIR) && .venv/bin/python -m pip install -e ".[dev]"

frontend-install:
	cd $(FRONTEND_DIR) && npm ci

start up compose-up:
	REDIS_PORT=$(REDIS_PORT) $(COMPOSE) up -d --build

stop down compose-down:
	REDIS_PORT=$(REDIS_PORT) $(COMPOSE) down

restart: stop start

status ps:
	REDIS_PORT=$(REDIS_PORT) $(COMPOSE) ps

logs:
	REDIS_PORT=$(REDIS_PORT) $(COMPOSE) logs -f --tail=100

logs-once:
	REDIS_PORT=$(REDIS_PORT) $(COMPOSE) logs --tail=100

health:
	curl -fsS $(BACKEND_URL)/api/health
	@printf "\n"
	curl -fsS $(BACKEND_URL)/api/health/readiness
	@printf "\n"
	curl -fsS $(FRONTEND_URL) >/dev/null
	@printf "frontend ok: $(FRONTEND_URL)\n"

backend-test:
	cd $(BACKEND_DIR) && .venv/bin/python -m pytest

frontend-test:
	cd $(FRONTEND_DIR) && npm test -- --run

test: backend-test frontend-test

frontend-build:
	cd $(FRONTEND_DIR) && npm run build

build: frontend-build

audit:
	cd $(FRONTEND_DIR) && npm audit --audit-level=moderate

migrate:
	cd $(BACKEND_DIR) && .venv/bin/alembic upgrade head

migrate-test:
	rm -f /tmp/llm_stocker_v3_migrate_test.db
	cd $(BACKEND_DIR) && DATABASE_URL=sqlite:////tmp/llm_stocker_v3_migrate_test.db .venv/bin/alembic upgrade head

qual-check: test frontend-build migrate-test audit

clean:
	rm -rf $(FRONTEND_DIR)/dist $(BACKEND_DIR)/.pytest_cache $(FRONTEND_DIR)/coverage
