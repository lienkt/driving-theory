/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Absolute site URL, injected at build time by vite.config.ts (D6). */
  readonly SITE_URL?: string;
}
