import type { Config } from "@react-router/dev/config";

import { clientDirectory, copySignImages } from "./app/build-steps/copy-sign-images";
import { createApiClient } from "./app/lib/api";
import { prerenderPaths } from "./app/lib/paths";

const apiUrl = () => process.env.API_URL ?? "http://localhost:8000";

export default {
  // Static files only: no Node server in production (ADR-003).
  ssr: false,
  // Sign images live in the database (D1): copy them next to the pages (Phase 8e).
  async buildEnd({ reactRouterConfig }) {
    const count = await copySignImages(apiUrl(), clientDirectory(reactRouterConfig.buildDirectory));
    console.log(`Copied ${String(count)} sign images.`);
  },
  // Every page in every language, from GET /api/v1/pages (ADR-003). The API must be
  // running: `make build` and CI start it first.
  async prerender() {
    try {
      const { data, response } = await createApiClient(apiUrl()).GET("/api/v1/pages");
      if (data === undefined) throw new Error(`status ${String(response.status)}`);
      return prerenderPaths(data.pages);
    } catch (error) {
      throw new Error(
        `Cannot build the pre-render list from ${apiUrl()}/api/v1/pages (${String(error)}). ` +
          "Start the API first, for example with `make build`.",
        { cause: error },
      );
    }
  },
} satisfies Config;
