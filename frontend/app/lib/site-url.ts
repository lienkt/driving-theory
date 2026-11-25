/**
 * Where the site is served, for canonical URLs, hreflang and the sitemap. Set with the
 * SITE_URL environment variable at build time (vite.config.ts). The default is the
 * placeholder from D6 until hosting is chosen (CONTEXT.md open question 10).
 */
export const DEFAULT_SITE_URL = "http://localhost:5173";

export const SITE_URL = (import.meta.env.SITE_URL ?? DEFAULT_SITE_URL).replace(/\/+$/, "");
