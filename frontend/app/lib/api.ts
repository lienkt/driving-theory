import createClient from "openapi-fetch";

import type { paths } from "~/api/schema";

/**
 * API client built on the generated types in app/api/ (never hand-written).
 * Route loaders use it during pre-rendering; the tutor also uses it in the browser.
 * API_URL points at FastAPI during the build, while VITE_API_URL is the public runtime
 * API origin for separately hosted static frontend files.
 */
export function createApiClient(
  baseUrl: string = import.meta.env.VITE_API_URL ??
    (typeof window === "undefined" ? (process.env.API_URL ?? "http://localhost:8000") : ""),
) {
  return createClient<paths>({ baseUrl });
}
