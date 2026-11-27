import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { PanelRules, SignLink } from "~/features/signs/SignParts";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { signCategoryPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/sign-category";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const category = unwrap(
    await createApiClient().GET("/api/v1/signs/{category}", {
      params: { path: { category: params.category }, query: { lang } },
    }),
    `GET /api/v1/signs/${params.category}`,
  );
  return { lang, category };
}

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, category } = loaderData;
  return [
    { title: pageTitle(lang, category.name) },
    {
      name: "description",
      content:
        category.description ??
        getI18n(lang).t("signs.categoryMetaDescription", { name: category.name }),
    },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: category.availableLangs,
      pathFor: (l) => signCategoryPath(l, category.slug),
    }),
  ];
}

/** /{lang}/signs/{category}: the signs of one category, in the act's order. */
export default function SignCategoryPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, category } = loaderData;

  return (
    <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={category.contentLang} />
      <Link
        to={signsPath(lang)}
        className="w-fit font-medium text-sign-blue underline underline-offset-4"
      >
        {t("nav.signs")}
      </Link>
      <header>
        <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
          {t("signs.category", { code: category.code })}
        </p>
        <h1 className="mt-2 font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
          {category.name}
        </h1>
      </header>
      {category.description && (
        <p className="max-w-[40em] text-lg text-ink-soft">{category.description}</p>
      )}
      <section aria-labelledby="signs" className="flex flex-col gap-3">
        <h2 id="signs" className="font-display text-2xl font-extrabold tracking-tight">
          {t("signs.signsHeading")}
        </h2>
        <ul className="grid gap-2.5 sm:grid-cols-[repeat(auto-fill,minmax(15rem,1fr))]">
          {category.signs.map((sign) => (
            <li key={sign.slug}>
              <SignLink lang={lang} sign={sign} />
            </li>
          ))}
        </ul>
      </section>
      {category.panels.length > 0 && (
        <section aria-labelledby="panels" className="flex flex-col gap-3 border-t border-line pt-5">
          <h2 id="panels" className="font-display text-xl font-extrabold">
            {t("signs.categoryPanels")}
          </h2>
          <PanelRules lang={lang} rules={category.panels} show="panel" />
        </section>
      )}
    </article>
  );
}
