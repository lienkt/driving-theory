import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

// `pnpm check-build` (T7.3): checks build/client after `pnpm build`, against the
// running API (API_URL). Kept out of `pnpm test`, which needs neither.
export default defineConfig({
  resolve: {
    alias: { "~": fileURLToPath(new URL("./app", import.meta.url)) },
  },
  test: {
    environment: "jsdom", // for DOMParser; files and the API are read from Node
    include: ["build-tests/**/*.test.ts"],
  },
});
