# Driving tutor RAG

The tutor is a live feature backed by the existing FastAPI service. The static React site
posts questions to `POST /api/v1/tutor/ask`; the API retrieves indexed app content from
PostgreSQL, calls your Microsoft Foundry agent for answer generation, and returns an answer
with database-validated citations and navigation URLs. The agent call uses the official
`azure-ai-projects` SDK and `DefaultAzureCredential`; Azure credentials never reach the browser.
Retrieved text is treated as untrusted reference data, not instructions. A fresh Foundry
conversation is created for each request, and the app passes only the current request's bounded
history to avoid sharing conversation state between users.
Lesson chunks retain the same heading IDs used by the frontend, so citations can link to the
matching section. If a heading is absent, the source still links to its lesson page.

## Current knowledge-base limits

The source files currently contain lesson Markdown, quiz explanations, road-sign metadata,
and legal outlines. The `content/law/` files are outlines; they do not contain full article
wording. Sign explanations are indexed only when a non-empty explanation exists. The indexer
also reads official provision bodies from the database if they have been imported there. It
does not invent or fetch missing legal text. Until full official wording is available in the
database, the tutor can only answer from the study material and existing explanations.

## Azure model configuration

Set these variables in the backend process (for local development, export them in the shell;
do not commit secrets):

| Variable | Required | Purpose |
|---|---:|---|
| `AZURE_AI_PROJECT_ENDPOINT` | yes | Foundry project endpoint, e.g. `https://lienk-3077-resource.services.ai.azure.com/api/projects/lienk-3077` |
| `AZURE_AI_AGENT_NAME` | yes | Agent name, e.g. `strong-agent-zzvh7zbdmy` |
| `AZURE_EXISTING_AIPROJECT_ENDPOINT` | alias | Existing-project variable used by `azd`; accepted when `AZURE_AI_PROJECT_ENDPOINT` is unset |
| `AZURE_EXISTING_AGENT_ID` | alias | Existing-agent value such as `strong-agent-zzvh7zbdmy:1`; app uses the name before `:` |
| `AZURE_OPENAI_ENDPOINT` | for semantic search | Direct Azure OpenAI compatible model endpoint for embeddings, e.g. `https://<resource>.openai.azure.com`; the client adds `/openai/v1/` when missing |
| `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | for semantic search | Name of a separate deployed embedding model |
| `TUTOR_EMBEDDING_DIMENSIONS` | no | Expected vector length; default `1536`, matching `text-embedding-3-small` |
| `TUTOR_SIMILARITY_THRESHOLD` | no | Minimum cosine similarity for semantic retrieval; default `0.58` |
| `TUTOR_ALLOWED_ORIGINS` | no | JSON array of allowed browser origins; default `["http://localhost:5173"]` |

The Foundry agent uses the project endpoint and its configured agent; no chat deployment name or
API key is needed. Grant the runtime identity the Foundry Agent Consumer role on the project (or
agent) for least-privilege agent calls. In Azure hosting, enable a managed identity and grant it
the same role. The embedding call uses the direct
`/openai/v1/` endpoint with Entra ID authentication; grant that identity model inference access
there as well. Microsoft documents that the Foundry project endpoint does not currently route
embedding requests, so configure that separate endpoint and deploy an embedding model.
`text-embedding-3-small` with 1536 dimensions is a practical choice. The deployment name must
match the name created in Azure. [Microsoft Foundry SDK endpoint guidance](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview)

`make dev` runs the API inside Docker. Compose defaults the project endpoint and agent name above
and accepts either the `AZURE_AI_*` or `AZURE_EXISTING_*` names. It forwards exported identity and
embedding settings, but a host's `az login` session is not available inside that container. For
Compose, authenticate with a development service principal by exporting
`AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, and `AZURE_CLIENT_SECRET` before starting `make dev`. Keep
the secret out of git. Alternatively, run the backend on the host after `az login`, where
`DefaultAzureCredential` can use the local Azure CLI session. The Foundry SDK routes via
`agent_name`; the `:1` suffix is kept out of that name field. The current integration uses the
agent endpoint's configured version route rather than pinning a version in each request.
[Foundry agent client reference](https://learn.microsoft.com/en-us/python/api/azure-ai-projects/azure.ai.projects.aiprojectclient?view=azure-python)

For a separately hosted frontend, set public build-time variable `VITE_API_URL` to the API
origin and allow that exact origin in backend `TUTOR_ALLOWED_ORIGINS`. `VITE_API_URL` is public;
never put keys or tokens in frontend variables. With local Vite development, `/api` is proxied
to `http://localhost:8000`.

## Database and ingestion

Migration `2c86bd96a481` adds `tutor_document`. It stores stable source keys, chunk hashes,
language/country, article verification state, citation metadata, full-text search vectors, and JSONB embeddings. Re-running
the indexer skips unchanged embeddings, updates changed chunks, and removes stale chunks.
PostgreSQL full-text search and exact cosine scoring are combined in the backend. This avoids
requiring a separately paid search service or a PostgreSQL extension in the current dev/CI
images. The vector scan is exact and proportional to the current small corpus; before growing
the corpus or serving high concurrent traffic, migrate `embedding` to pgvector and add an ANN
index after updating the database image and CI service.

Run in order after configuring the Foundry agent and the separate embedding deployment, signing
in locally with `az login`, and importing content:

```bash
make migrate
make import-content
cd backend && uv run python -m scripts.index_tutor
```

Re-run the indexer after lesson, quiz, law, or sign content changes. It makes embedding API
calls only for changed/new chunks. Calls are billed by the configured Azure deployment.

## Local development and tests

```bash
make dev
```

The tutor panel is present on each language page. Without Foundry agent configuration, the endpoint
returns a safe service-unavailable response after retrieval; it never exposes credentials.
Automated tests use fake model clients and do not require paid calls.

```bash
cd backend && uv run pytest
cd backend && uv run ruff check . && uv run mypy app
cd frontend && pnpm lint && pnpm typecheck && pnpm test
```

Starter evaluation cases are in `backend/tests/data/tutor-evaluation.json`; they cover three
languages, grounded lesson retrieval, navigation, and questions the current corpus should refuse.

## Operational notes

- The API limits each source IP to 15 chat requests per minute per worker. This in-memory limit
  is a basic abuse guard, not a distributed rate limiter; use an API gateway for multi-instance
  production traffic.
- The API validates lesson/sign navigation against current database records. Official law URLs
  are taken only from stored legal records, never generated by the model.
- Keep the live FastAPI backend deployed alongside the static frontend. Static hosting alone
  cannot run the chat endpoint.
- If Azure returns an authentication or deployment error, check the project endpoint, agent name,
  model endpoint, identity permissions, and exact embedding deployment name. The frontend error intentionally
  hides provider details and prompts should not be written to logs.
