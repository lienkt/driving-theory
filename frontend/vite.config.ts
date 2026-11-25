import { fileURLToPath } from "node:url";

import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss(), reactRouter()],
  resolve: {
    alias: { "~": fileURLToPath(new URL("./app", import.meta.url)) },
  },
  // Only SITE_URL is exposed to the app (canonical URLs, hreflang, sitemap); see
  // app/lib/site-url.ts. Unset means the D6 placeholder.
  define: process.env.SITE_URL
    ? { "import.meta.env.SITE_URL": JSON.stringify(process.env.SITE_URL) }
    : {},
});
