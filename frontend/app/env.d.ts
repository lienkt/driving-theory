/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Absolute site URL, injected at build time by vite.config.ts (D6). */
  readonly SITE_URL?: string;
  /** Public live API origin for the browser chat; never place credentials here. */
  readonly VITE_API_URL?: string;
}
