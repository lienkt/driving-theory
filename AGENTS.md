# AGENTS.md

## What this app is
Free, responsive website for the Belgian category B driving theory exam in en/fr/nl/vi: lessons and per-chapter quizzes, each linked to the official law text. Pages are pre-rendered static HTML (React Router), built from a read-only FastAPI + PostgreSQL API that runs at build time only. The database is the single source of truth; content is authored in `content/` and imported.

## Commands
Run from the repo root. Needs Node 26 LTS, pnpm 12, uv (Python 3.14), Docker.
- Install: `cd backend && uv sync` · `cd frontend && pnpm install`
- Dev: `make dev` (docker compose: postgres :5432, API :8000, frontend :5173)
- Lint: `cd backend && uv run ruff check . && uv run mypy app` · `cd frontend && pnpm lint && pnpm typecheck`
- Format: `cd backend && uv run ruff format .` · `cd frontend && pnpm format`
- Test: `cd backend && uv run pytest` · `cd frontend && pnpm test`
- Whole repo: `make lint` · `make format` · `make test`
- Generate API client: `make gen-api` (after every API change) · Import content: `make import-content`
- Migrate database: `make migrate` · Build static site: `make build` (starts db + API, pre-renders from it)
- Status page: `make status` → open `status/index.html` (reloads itself every 30 s). Test targets, `check-build` and the post-commit hook rebuild it; update `status/phases.yaml` and `status/open-items.yaml` by hand when a phase or an open item changes.

## Conventions
- Python snake_case, TypeScript camelCase; mypy strict and TypeScript strict.
- Backend layers: api → services → repositories → models; only repositories use SQLAlchemy.
- Frontend API types come from `make gen-api`, never written by hand.
- No hardcoded UI text: i18n keys in en, fr, nl and vi.
- Schema changes only through new Alembic migrations.
- Content is written from the official law text only; never copy or paraphrase other driving-theory sites or apps. Road signs: own SVGs or Wikimedia Commons with source and license recorded.
- Law article numbers stay "TODO: verify" (`verified: false`) until the owner confirms them.

## Do not change without approval
`backend/alembic/versions/` (never edit existing migrations) · `backend/app/models/` · public API contract (`backend/app/api/`, generated `frontend/app/api/`) · URL scheme `/{lang}/...` · dependencies · `.env*` and secrets · `.claude/`, `.codex/`, `.githooks/`, `.github/workflows/`, `docker-compose.yml`, Makefile · deleting files. Full list: SPEC_BOUNDARIES.md.

## Unknowns
Ask before guessing. Mark missing information instead of inventing it.

## More detail
- [CONTEXT.md](CONTEXT.md): problem, scope, decisions, architecture, schema, open questions
- [SPEC_BOUNDARIES.md](SPEC_BOUNDARIES.md): conventions and what needs approval
- [docs/adr/](docs/adr/): architecture decisions (i18n + URLs, content as files, pre-rendering)
- [.claude/skills/](.claude/skills/): db-migration, add-content, api-change playbooks
- Safety harness: `.claude/settings.json` + `.claude/hooks/` (Claude Code), `.codex/rules/default.rules` (Codex, project must be trusted), `.githooks/pre-push` (enable once: `git config core.hooksPath .githooks`); self-test: `scripts/test-harness.sh`
