import type { Config } from "@react-router/dev/config";

import { createApiClient } from "./app/lib/api";
import { prerenderPaths } from "./app/lib/paths";

export default {
  // Static files only: no Node server in production (ADR-003).
  ssr: false,
  // Every page in every language, from GET /api/v1/pages (ADR-003). The API must be
  // running: `make build` and CI start it first.
  async prerender() {
    const apiUrl = process.env.API_URL ?? "http://localhost:8000";
    try {
      const { data, response } = await createApiClient(apiUrl).GET("/api/v1/pages");
      if (data === undefined) throw new Error(`status ${String(response.status)}`);
      return prerenderPaths(data.pages);
    } catch (error) {
      throw new Error(
        `Cannot build the pre-render list from ${apiUrl}/api/v1/pages (${String(error)}). ` +
          "Start the API first, for example with `make build`.",
        { cause: error },
      );
    }
  },
} satisfies Config;
