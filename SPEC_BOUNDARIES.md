# SPEC_BOUNDARIES.md

What coding tools and contributors may change, and how. Background: [CONTEXT.md](CONTEXT.md).

## 1. API & coding conventions

### API

- REST over JSON. Read-only `GET` endpoints under `/api/v1`. Resources are plural nouns, and path slugs are kebab-case.
- Language comes from the `lang` query parameter (`en`, `fr`, `nl`). Responses state the language actually served (`contentLang`).
- **JSON field case:** camelCase, produced by Pydantic alias generators. This is proposed; see CONTEXT.md §4, open question 3.
- **Status codes:**

  | Code | When |
  |---|---|
  | `200` | OK |
  | `404` | unknown chapter, lesson or quiz |
  | `422` | invalid parameter, such as an unknown `lang` |
  | `500` | unexpected error |

  Future write endpoints will add `201`, `204`, `401`, `403` and `409`.
- **Error body,** the same for every error:
  ```json
  {"error": {"code": "not_found", "message": "Lesson not found", "details": null}}
  ```
  - `code` is a stable snake_case string.
  - `message` is English, for developers.
  - `details` is optional.
- Every endpoint declares a Pydantic response model, so the OpenAPI schema is complete.

### Code

- **Python:** snake_case and full type hints. mypy strict and ruff (lint + format) must pass.
- **TypeScript:** camelCase, with PascalCase for components and types. `strict: true` and no `any`. ESLint and Prettier must pass.
- **Small modules by layer:**
  - Backend: `api` (routers) → `services` → `repositories` → `models`. Only repositories use SQLAlchemy sessions.
  - Frontend: route modules stay thin, and logic lives in `features/*`. The quiz logic is pure TypeScript.
- The frontend calls the API only through the generated client in `frontend/app/api/`.
- UI text comes only from i18n keys present in `en`, `fr` and `nl`.
- **Tests:** pytest for services, the importer and the API; Vitest + Testing Library for frontend logic and components. A bug fix comes with a test.

## 2. Allowed without approval

- New React components, internal parts of existing routes, and shadcn components added through the CLI (the CLI run itself still asks)
- New or updated tests
- New content files in `content/`, provided they follow the content rule. New law references get `verified: false` and article "TODO: verify". New road signs record source and license.
- New i18n keys, with all four languages (en, fr, nl, vi) filled in or marked `TODO: translate`
- Bug fixes and refactors inside one module that don't change its public interface
- Typo and clarity fixes in docs, except AGENTS.md and CLAUDE.md

## 3. Needs my approval

- Database schema changes and any new Alembic migration
- `backend/app/models/`
- The public API contract: `backend/app/api/`, endpoints, fields, status codes, error format, and the generated `frontend/app/api/`
- The URL scheme `/{lang}/...` and any new public page URL (`frontend/app/routes.ts`, `react-router.config.ts`)
- Adding, removing or upgrading dependencies
- Config, env and secrets layout (`.env*`), CI (`.github/workflows/`), `docker-compose.yml`, Dockerfiles, Makefile
- Harness files: AGENTS.md, CLAUDE.md, `.claude/`, `.codex/`, `.githooks/`
- Changes that span several modules or layers
- Marking a law reference `verified: true`
- Deleting files

## 4. Never

- Copy or paraphrase content (text, questions, images, road signs) from other driving-theory websites or apps
- Invent law article numbers or present them as verified
- Edit or delete an existing migration (write a new one instead)
- Hand-write or hand-edit API types or the generated client
- Hardcode UI strings
- Read, print, commit or change secrets (`.env`, keys, credentials)
