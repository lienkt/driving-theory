# Makefile: whole-repo commands (also run by .githooks/pre-push).
# Each backend/frontend step is skipped with a note until that part is scaffolded
# and installed, so the hooks keep working before the code exists.
# Other targets (dev, gen-api, import-content, migrate, build, validate-content)
# are added when the project is scaffolded.

SHELL := /bin/bash

# Ready = scaffolded (backend) / dependencies installed (frontend)
BACKEND_READY  := $(wildcard backend/pyproject.toml)
FRONTEND_PKG   := $(wildcard frontend/package.json)
FRONTEND_READY := $(wildcard frontend/node_modules/.bin)

.PHONY: lint format test \
        lint-backend lint-frontend format-backend format-frontend test-backend test-frontend

lint: lint-backend lint-frontend
format: format-backend format-frontend
test: test-backend test-frontend

# --- Backend (uv) ----------------------------------------------------------------
lint-backend:
ifeq ($(BACKEND_READY),)
	@echo "make: skipped backend lint (backend/pyproject.toml not found; backend not scaffolded yet)"
else
	cd backend && uv run ruff check . && uv run mypy app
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
	cd backend && uv run pytest
endif

# --- Frontend (pnpm) -------------------------------------------------------------
lint-frontend:
ifeq ($(FRONTEND_PKG),)
	@echo "make: skipped frontend lint (frontend/package.json not found)"
else ifeq ($(FRONTEND_READY),)
	@echo "make: skipped frontend lint (dependencies not installed; run: cd frontend && pnpm install)"
else
	cd frontend && pnpm lint && pnpm typecheck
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
	cd frontend && pnpm test
endif
