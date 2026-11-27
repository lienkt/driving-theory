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
    <div className="flex flex-col gap-5">
      <FallbackNotice lang={lang} contentLang={catalogue.contentLang} />
      <header className="relative overflow-hidden rounded-[1.25rem] bg-gradient-to-br from-[#3459e6] to-sign-blue-dark px-6 py-6 text-white shadow-[0_16px_36px_-24px_rgb(37_70_212/0.9)] sm:px-8 sm:py-7">
        <div aria-hidden="true">
          <FloatingSign kind="warning" className="top-[18%] right-[5%] hidden w-11 sm:block" />
          <FloatingSign
            kind="no-entry"
            className="right-[14%] bottom-[16%] hidden w-8 [animation-delay:-1.4s] md:block"
          />
        </div>
        <div className="relative flex max-w-[40rem] flex-col gap-2">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-display text-3xl leading-tight font-black tracking-tight sm:text-4xl">
              {t("nav.signs")}
            </h1>
            <span className="rounded-full bg-white/15 px-2.5 py-0.5 font-display text-sm font-extrabold">
              {t("signs.signCount", { count: total })}
            </span>
          </div>
          <p className="text-[0.9375rem] leading-relaxed text-white/85">{t("signs.intro")}</p>
        </div>
      </header>

      <ol className="grid gap-2.5 sm:grid-cols-2">
        {catalogue.categories.map((category) => {
          const style = KIND_STYLE[category.kind];
          return (
            <li key={category.slug}>
              <Link
                to={signCategoryPath(lang, category.slug)}
                className={`tile group flex h-full min-h-11 items-center gap-3 border-l-4 py-2.5 pr-3 pl-2.5 text-ink no-underline ${style.edge}`}
              >
                <span
                  className={`flex size-12 flex-none items-center justify-center rounded-xl p-1.5 transition-transform group-hover:-rotate-3 group-hover:scale-105 ${style.tint}`}
                >
                  <SignCategoryEmblem kind={category.kind} code={category.code} />
                </span>
                <span className="flex min-w-0 flex-1 flex-col">
                  <span className="font-display text-[0.9375rem] leading-snug font-extrabold">
                    {category.name}
                  </span>
                  <span className="text-xs text-muted">
                    {t("signs.signCount", { count: category.signCount })}
                  </span>
                </span>
                <span className="flex-none rounded-md bg-chip px-2 py-0.5 font-display text-xs font-black text-ink-soft transition-colors group-hover:bg-accent group-hover:text-white">
                  {category.code}
                </span>
              </Link>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
