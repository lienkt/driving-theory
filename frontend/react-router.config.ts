import type { Config } from "@react-router/dev/config";

import { LANGUAGES } from "./app/i18n/languages";

export default {
  // Static files only: no Node server in production (ADR-003).
  ssr: false,
  // Phase 0: one placeholder page per language. Later phases build this list from
  // GET /api/v1/pages so every lesson and quiz page is pre-rendered (ADR-003).
  prerender: () => LANGUAGES.map((lang) => `/${lang}`),
} satisfies Config;
