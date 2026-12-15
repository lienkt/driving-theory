import type { ReactNode } from "react";
import { I18nextProvider, useTranslation } from "react-i18next";
import {
  isRouteErrorResponse,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
  useParams,
} from "react-router";

import { getI18n } from "~/i18n";
import { DEFAULT_LANGUAGE, isLanguage, type Language } from "~/i18n/languages";
import { TutorChat } from "~/features/tutor/TutorChat";

import type { Route } from "./+types/root";
import "./app.css";

/**
 * The favicon is Vroomie, the mascot (public/favicon.svg, a copy of <Logo />). Both
 * self-hosted fonts are on every page, so fetch them before the CSS asks.
 */
export const links: Route.LinksFunction = () => [
  { rel: "icon", href: "/favicon.svg", type: "image/svg+xml" },
  ...["/fonts/overpass-latin-wght.woff2", "/fonts/inter-latin-wght.woff2"].map((href) => ({
    rel: "preload",
    href,
    as: "font",
    type: "font/woff2",
    crossOrigin: "anonymous" as const,
  })),
];

/**
 * The tutor needs the FastAPI service at runtime. A static host alone cannot answer it, so a
 * production build shows the tutor only when VITE_API_URL names a hosted API
 * (docs/publishing.md). In development the Vite proxy reaches the local API.
 */
const TUTOR_ENABLED = import.meta.env.DEV || Boolean(import.meta.env.VITE_API_URL);

function useLanguage(): Language {
  const { lang } = useParams();
  return isLanguage(lang) ? lang : DEFAULT_LANGUAGE;
}

export function Layout({ children }: { children: ReactNode }) {
  const lang = useLanguage();
  return (
    <html lang={lang}>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <Meta />
        <Links />
      </head>
      <body className="min-h-screen bg-ground font-sans text-ink antialiased">
        <I18nextProvider i18n={getI18n(lang)}>
          {children}
          {TUTOR_ENABLED && <TutorChat lang={lang} />}
        </I18nextProvider>
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export default function App() {
  return <Outlet />;
}

/** Shown by the SPA fallback page until the client router takes over. */
export function HydrateFallback() {
  const { t } = useTranslation();
  return <p className="p-6 text-muted">{t("common.loading")}</p>;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  const { t } = useTranslation();
  const notFound = isRouteErrorResponse(error) && error.status === 404;
  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <h1 className="font-display text-3xl font-extrabold tracking-tight">
        {notFound ? t("errors.notFound") : t("errors.unexpected")}
      </h1>
    </main>
  );
}
