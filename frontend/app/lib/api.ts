import createClient from "openapi-fetch";

import type { paths } from "~/api/schema";

/**
 * API client built on the generated types in app/api/ (never hand-written).
 * Only route loaders use it, and loaders run during the pre-render build, not in
 * the browser (ADR-003). API_URL points at the running FastAPI app.
 */
export function createApiClient(baseUrl: string = process.env.API_URL ?? "http://localhost:8000") {
  return createClient<paths>({ baseUrl });
}
