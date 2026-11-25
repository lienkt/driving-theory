import { useTranslation } from "react-i18next";
import { data } from "react-router";

import { getI18n } from "~/i18n";
import { isLanguage } from "~/i18n/languages";
import { createApiClient } from "~/lib/api";

import type { Route } from "./+types/lang-home";

// Runs at build time while pre-rendering (ADR-003), so the API must be running.
export async function loader({ params }: Route.LoaderArgs) {
  if (!isLanguage(params.lang)) {
    throw data(null, { status: 404 });
  }
  const { data: health } = await createApiClient().GET("/api/v1/health");
  if (health === undefined) {
    throw new Error("API health check failed while pre-rendering");
  }
  return { lang: params.lang, apiStatus: health.status };
}

export function meta({ loaderData }: Route.MetaArgs) {
  const { t } = getI18n(loaderData.lang);
  return [
    { title: t("home.metaTitle") },
    { name: "description", content: t("home.metaDescription") },
  ];
}

export default function LangHome({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  return (
    <main className="mx-auto max-w-2xl p-6">
      <h1 className="text-2xl font-semibold">{t("app.name")}</h1>
      <p className="mt-4">{t("home.placeholder")}</p>
      <p className="mt-2 text-sm text-gray-600">
        {t("home.apiStatus", { status: loaderData.apiStatus })}
      </p>
    </main>
  );
}
