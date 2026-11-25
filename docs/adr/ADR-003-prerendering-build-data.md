# ADR-003: Pre-rendering, and where build-time data comes from

- Status: Accepted (2026-11-25)
- Related: CONTEXT.md decision D1, ADR-001, ADR-002

## Context

Lesson and quiz pages must be real HTML so search engines index their content. Production must not need a Node server. The pre-render build needs every page's data. That data could come from the running FastAPI API, which reads the database, or straight from the `content/` files.

## Decision

**The build reads from the API (option A, D1).**
- React Router runs in framework mode with `ssr: false` and a `prerender` list.
- At build time, each route's loader calls FastAPI through the client generated from its OpenAPI schema (`app/lib/api.ts` → `app/api/schema.d.ts`). The URL comes from `API_URL`.
- For each page, React Router writes `<path>/index.html` plus `<path>.data`. The `.data` file is what client-side navigation (including language switching) fetches.
- Paths that aren't pre-rendered get the SPA fallback page. Since `/` is pre-rendered (Phase 4), React Router 8 writes it to `build/client/__spa-fallback.html` (verified 2026-11-25). The static host must serve that file for unknown paths.
- **With `ssr: false`, a route with a `loader` must have at least one pre-rendered page, and so must its parent routes**, or the build fails. So the lesson route (Phase 5) and the quiz route (Phase 6) can only be added once `content/` has at least one lesson and one question.
- The pre-render requests each page as `/<path>/`, with a trailing slash. Links and the active state compare paths without it (`normalizePath` in `app/lib/paths.ts`), so the HTML and the hydrated page agree.
- **Production is static files only:** `frontend/build/client/`, with no API and no database.

**The pre-render list:**
- Phase 0: the static list `/en`, `/fr`, `/nl`.
- Since Phase 4: `react-router.config.ts` asks `GET /api/v1/pages` for every page in every language, plus `/`. The paths are built in `app/lib/paths.ts`, the only place the URL scheme lives. The sitemap (Phase 7) will use the same endpoint.

**How it runs.** The choice is explicit in the Makefile and in CI:

| Where | Steps |
|---|---|
| `make build` (local) | `services-up` (docker compose `db` + `backend`, waits until healthy) → `migrate` → `import-content` → `build-frontend` (`API_URL=http://localhost:8000 pnpm build`) → `check-build` |
| CI job `build` | Postgres service → `make migrate` → `make import-content` → start `uvicorn` and wait for `/api/v1/health` → `make build-frontend` → `make check-build` |

`make check-build` (T7.3, `frontend/build-tests/`) compares the build with the same API. For every page in every language, it checks:
- `<html lang>`, the title and the description;
- the `<h1>`, which must equal the API's title;
- the canonical URL and the hreflang set;
- the fallback notice.

It also checks `/`, the SPA fallback, `sitemap.xml` (exactly the real translations) and `robots.txt`. `SITE_URL` must be the same for the build and the check; it defaults to the D6 placeholder.

**What must be rebuilt:**

| Change | Run |
|---|---|
| Content in `content/` | `make import-content`, then `make build` |
| UI strings (`app/i18n/locales/*.json`) | `make build` |
| API response shape | `make gen-api`, then `make build` |
| Database schema | new migration, then `make migrate`, `make import-content`, `make build` |

The whole site is rebuilt each time, which is fine at this size (a few hundred pages).

## Alternatives considered

- **B: loaders read the content files directly.** The build would need only Node. But the rules (English fallback, law links, region handling) would be written twice, in Python and TypeScript, and the two could drift apart. The generated API types would also go unused. Rejected.
- **Server-side rendering on each request.** Needs a Node server in production. Rejected.
- **Pre-rendering an empty shell and fetching data in the browser.** Not indexable. Rejected.

## Consequences

- Every build needs Postgres and the API running. The Makefile and CI start them.
- Quiz answers and explanations ship inside the page data and are checked in the browser. That's fine for practice. A future exam mode that must hide answers will need a live API, and the same FastAPI app can be deployed for that.
- The API never sees end users in v1, so it needs no rate limiting or auth yet.
