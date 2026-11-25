---
name: api-change
description: Use when an API endpoint, query parameter, request or response schema changes (backend/app/api/, backend/app/schemas/), or when the generated frontend client in frontend/app/api/ must be regenerated.
---

# Change the API

The public API contract is protected (SPEC_BOUNDARIES.md §3). Frontend types are generated, never hand-written.

1. **Classify the change.**
   - **Additive:** a new endpoint or a new optional field.
   - **Breaking:** a removed or renamed field or route, a changed type, a new required parameter, or a different status code or error format.
2. **If it's breaking, stop and ask me first.** Explain the change, what breaks in the frontend, and the alternatives. Do nothing until I approve.
3. **Describe even an additive change and get approval**, because the contract is protected.
4. **Write or update the backend tests first** (`backend/tests/`) and see them fail.
5. **Implement** in layer order: `schemas` → `services` → `repositories` → `api`. Every endpoint declares its Pydantic response model and uses the standard error body.
6. **Check the backend:** run `cd backend && uv run pytest`, then `uv run ruff check . && uv run mypy app`.
7. **Regenerate the client** with `make gen-api`. Never edit `frontend/app/api/` by hand.
8. **Fix frontend type errors** shown by `cd frontend && pnpm typecheck`.
9. **Run everything:** `make lint` and `make test`.
10. **Stop and show me** what changed in the OpenAPI schema and the generated client before committing.
