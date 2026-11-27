import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { SignCode } from "~/features/signs/SignParts";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { signCategoryPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/signs";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const catalogue = unwrap(
    await createApiClient().GET("/api/v1/signs", { params: { query: { lang } } }),
    "GET /api/v1/signs",
  );
  return { lang, catalogue };
}

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, catalogue } = loaderData;
  const { t } = getI18n(lang);
  return [
    { title: pageTitle(lang, t("nav.signs")) },
    { name: "description", content: t("signs.metaDescription") },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: catalogue.availableLangs,
      pathFor: (l) => signsPath(l),
    }),
  ];
}

/** /{lang}/signs: the sign categories (Phase 8d). */
export default function SignsPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, catalogue } = loaderData;

  return (
    <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={catalogue.contentLang} />
      <header className="flex flex-col gap-3">
        <h1 className="font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {t("nav.signs")}
        </h1>
        <p className="max-w-[40em] text-lg text-ink-soft">{t("signs.intro")}</p>
      </header>
      <ol className="grid gap-3 sm:grid-cols-[repeat(auto-fill,minmax(17rem,1fr))]">
        {catalogue.categories.map((category) => (
          <li key={category.slug}>
            <Link
              to={signCategoryPath(lang, category.slug)}
              className="flex h-full min-h-11 items-center gap-4 rounded-xl border border-line bg-white px-4 py-3.5 text-ink no-underline transition-colors hover:border-sign-blue"
            >
              <SignCode code={category.code} large />
              <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                <span className="font-display text-lg leading-tight font-bold">
                  {category.name}
                </span>
                <span className="text-sm text-muted">
                  {t("signs.signCount", { count: category.signCount })}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </article>
  );
}
