import { fileURLToPath } from "node:url";

import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss(), reactRouter()],
  resolve: {
    alias: { "~": fileURLToPath(new URL("./app", import.meta.url)) },
  },
  // In dev, sign images come straight from the API; `pnpm build` copies them (Phase 8e).
  server: {
    proxy: {
      "/api": { target: process.env.API_URL ?? "http://localhost:8000" },
      "/sign-images": {
        target: process.env.API_URL ?? "http://localhost:8000",
        rewrite: (path) => path.replace(/^\/sign-images/, "/api/v1/sign-images"),
      },
    },
  },
  // Only SITE_URL is exposed to the app (canonical URLs, hreflang, sitemap); see
  // app/lib/site-url.ts. Unset means the D6 placeholder.
  define: {
    ...(process.env.SITE_URL
      ? { "import.meta.env.SITE_URL": JSON.stringify(process.env.SITE_URL) }
      : {}),
    ...(process.env.VITE_API_URL
      ? { "import.meta.env.VITE_API_URL": JSON.stringify(process.env.VITE_API_URL) }
      : {}),
  },
});
