import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { FloatingSign } from "~/components/HomeIllustration";
import { KIND_STYLE, SignCategoryEmblem } from "~/components/SignCategoryEmblem";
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

/**
 * /{lang}/signs: the sign categories (Phase 8d). A blue banner with the total, then one
 * card per category with a drawing of what its signs look like and its own colour.
 */
export default function SignsPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, catalogue } = loaderData;
  const total = catalogue.categories.reduce((sum, category) => sum + category.signCount, 0);

  return (
    <div className="flex flex-col gap-6">
      <FallbackNotice lang={lang} contentLang={catalogue.contentLang} />
      <header className="relative overflow-hidden rounded-[1.5rem] bg-gradient-to-br from-[#3459e6] to-sign-blue-dark px-6 py-9 text-white shadow-[0_20px_44px_-24px_rgb(37_70_212/0.9)] sm:px-10 sm:py-12">
        <div aria-hidden="true">
          <FloatingSign kind="warning" className="top-[14%] right-[8%] w-14 opacity-95 sm:w-16" />
          <FloatingSign
            kind="no-entry"
            className="right-[24%] bottom-[14%] hidden w-11 opacity-95 [animation-delay:-1.4s] sm:block"
          />
        </div>
        <div className="relative flex max-w-[34rem] flex-col items-start gap-3">
          <span className="rounded-full bg-white/15 px-3 py-1 font-display text-sm font-extrabold tracking-wide">
            {t("signs.signCount", { count: total })}
          </span>
          <h1 className="font-display text-4xl leading-tight font-black tracking-tight sm:text-5xl">
            {t("nav.signs")}
          </h1>
          <p className="text-lg text-white/85">{t("signs.intro")}</p>
        </div>
      </header>

      <ol className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {catalogue.categories.map((category) => {
          const style = KIND_STYLE[category.kind];
          return (
            <li key={category.slug}>
              <Link
                to={signCategoryPath(lang, category.slug)}
                className={`tile group flex h-full min-h-11 items-center gap-4 overflow-hidden border-t-4 p-4 text-ink no-underline sm:flex-col sm:items-stretch sm:p-5 ${style.edge}`}
              >
                <span className="flex items-start justify-between gap-3">
                  <span
                    className={`flex size-14 flex-none items-center justify-center rounded-2xl p-2 sm:size-[4.5rem] sm:p-2.5 transition-transform group-hover:-rotate-3 group-hover:scale-105 ${style.tint}`}
                  >
                    <SignCategoryEmblem kind={category.kind} code={category.code} />
                  </span>
                  <span className="hidden rounded-lg bg-chip px-2.5 py-1 font-display text-sm font-black text-ink-soft sm:inline">
                    {category.code}
                  </span>
                </span>
                <span className="flex flex-1 flex-col gap-1">
                  <span className="font-display text-lg leading-tight font-extrabold">
                    {category.name}
                  </span>
                  <span className="text-sm text-muted">
                    {t("signs.signCount", { count: category.signCount })}
                  </span>
                </span>
                <span
                  aria-hidden="true"
                  className="hidden items-center gap-1.5 font-display text-sm font-extrabold text-sign-blue sm:flex"
                >
                  <span className="h-1 w-8 rounded-full bg-sign-blue-line transition-all group-hover:w-12 group-hover:bg-accent" />
                  →
                </span>
              </Link>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
