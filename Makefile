# Makefile: whole-repo commands (lint and test are also run by .githooks/pre-push).
# Backend/frontend steps are skipped with a note until that part is installed.
#
# Build-time data (ADR-003): the frontend build reads every page's data from the
# running FastAPI API (API_URL). `make build` starts db + backend with docker compose;
# CI starts Postgres and uvicorn itself and then runs `make build-frontend`.

SHELL := /bin/bash

API_URL      ?= http://localhost:8000
DATABASE_URL ?= postgresql+psycopg://driving_theory:driving_theory@localhost:5432/driving_theory
# Absolute site URL for canonical, hreflang and the sitemap (D6: placeholder until hosting).
SITE_URL     ?= http://localhost:5173
export DATABASE_URL SITE_URL

# Ready = scaffolded (backend) / dependencies installed (frontend)
BACKEND_READY  := $(wildcard backend/pyproject.toml)
FRONTEND_PKG   := $(wildcard frontend/package.json)
FRONTEND_READY := $(wildcard frontend/node_modules/.bin)

# Test results for the status page (make status); status/.data/ is git-ignored.
# STATUS_BUILD is called directly, not through $(MAKE): make runs $(MAKE) lines even
# under -n/-q, and the pre-push hook probes targets with make -q.
STATUS_DATA  := $(CURDIR)/status/.data
STATUS_BUILD := (cd $(CURDIR)/backend && uv run --quiet python -m scripts.build_status) \
                || echo "make: status page not rebuilt (see above)"

.PHONY: dev lint format test gen-api migrate import-content validate-content build build-frontend check-build services-up \
        lint-backend lint-frontend format-backend format-frontend test-backend test-frontend status

# --- Everyday ---------------------------------------------------------------------
dev: ## Start postgres, backend (reload) and the frontend dev server
	docker compose up --build

lint: lint-backend lint-frontend
format: format-backend format-frontend
test: test-backend test-frontend

# --- API client (never hand-written) ----------------------------------------------
gen-api: ## Export the OpenAPI schema (no server needed) and regenerate frontend types
	cd backend && uv run python -m scripts.export_openapi ../frontend/app/api/openapi.json
	cd frontend && pnpm gen-api

# --- Database and content ---------------------------------------------------------
migrate: ## Apply Alembic migrations to DATABASE_URL
	cd backend && uv run alembic upgrade head

import-content: ## Validate content/, then upsert it into DATABASE_URL (ADR-002)
	cd backend && uv run python -m scripts.import_content

validate-content: ## Validate content/ only; writes nothing, needs no database
	cd backend && uv run python -m scripts.import_content --check

# --- Build (pre-render every page from the API) -----------------------------------
build: services-up migrate import-content build-frontend check-build

services-up: ## Start db + backend and wait until both are healthy
	docker compose up --build --detach --wait db backend

build-frontend: ## Pre-render the static site; needs the API at API_URL
	cd frontend && API_URL=$(API_URL) pnpm build

check-build: ## Check every pre-rendered page, sitemap.xml and robots.txt against the API (T7.3)
	@mkdir -p $(STATUS_DATA)
	cd frontend && API_URL=$(API_URL) pnpm check-build --reporter=default --reporter=json \
		--outputFile.json=$(STATUS_DATA)/check-build.json; rc=$$?; $(STATUS_BUILD); exit $$rc

# --- Status page (status/index.html) ----------------------------------------------
status: ## Rebuild status/index.html from git, the last test results and status/*.yaml (never fails the caller)
ifeq ($(BACKEND_READY),)
	@echo "make: skipped status page (backend not scaffolded yet)"
else
	@$(STATUS_BUILD)
endif

# --- Backend (uv) -----------------------------------------------------------------
lint-backend:
ifeq ($(BACKEND_READY),)
	@echo "make: skipped backend lint (backend/pyproject.toml not found; backend not scaffolded yet)"
else
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app
endif

format-backend:
ifeq ($(BACKEND_READY),)
	@echo "make: skipped backend format (backend not scaffolded yet)"
else
	cd backend && uv run ruff format .
endif

test-backend:
ifeq ($(BACKEND_READY),)
	@echo "make: skipped backend tests (backend not scaffolded yet)"
else
	cd backend && uv run pytest --junitxml=$(STATUS_DATA)/pytest.xml; rc=$$?; $(STATUS_BUILD); exit $$rc
endif

# --- Frontend (pnpm) --------------------------------------------------------------
lint-frontend:
ifeq ($(FRONTEND_PKG),)
	@echo "make: skipped frontend lint (frontend/package.json not found)"
else ifeq ($(FRONTEND_READY),)
	@echo "make: skipped frontend lint (dependencies not installed; run: cd frontend && pnpm install)"
else
	cd frontend && pnpm lint && pnpm typecheck && pnpm exec prettier --check .
endif

format-frontend:
ifeq ($(FRONTEND_PKG),)
	@echo "make: skipped frontend format (frontend/package.json not found)"
else ifeq ($(FRONTEND_READY),)
	@echo "make: skipped frontend format (dependencies not installed; run: cd frontend && pnpm install)"
else
	cd frontend && pnpm format
endif

test-frontend:
ifeq ($(FRONTEND_PKG),)
	@echo "make: skipped frontend tests (frontend/package.json not found)"
else ifeq ($(FRONTEND_READY),)
	@echo "make: skipped frontend tests (dependencies not installed; run: cd frontend && pnpm install)"
else
	@mkdir -p $(STATUS_DATA)
	cd frontend && pnpm test --reporter=default --reporter=json --outputFile.json=$(STATUS_DATA)/vitest.json; \
		rc=$$?; $(STATUS_BUILD); exit $$rc
endif
