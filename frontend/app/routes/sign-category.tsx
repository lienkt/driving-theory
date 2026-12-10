import { useTranslation } from "react-i18next";
import { Link, Outlet, useOutlet } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { neighbours } from "~/features/signs/neighbours";
import { PrevNextNav } from "~/features/signs/PrevNextNav";
import { PanelRules, SignLink } from "~/features/signs/SignParts";
import type { Language } from "~/i18n/languages";
import type { SignCatalogue } from "~/lib/api-types";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { signCategoryPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/sign-category";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const api = createApiClient();
  const [categoryResult, catalogueResult] = await Promise.all([
    api.GET("/api/v1/signs/{category}", {
      params: { path: { category: params.category }, query: { lang } },
    }),
    api.GET("/api/v1/signs", { params: { query: { lang } } }),
  ]);
  const category = unwrap(categoryResult, `GET /api/v1/signs/${params.category}`);
  // Only the order and names of the categories, for the previous/next links.
  const categories = unwrap(catalogueResult, "GET /api/v1/signs").categories;
  return { lang, category, categories };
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

/**
 * /{lang}/signs/{category}: the signs of one category, in the act's order, with links to the
 * previous and next category. A sign (/{lang}/signs/{category}/{sign}) opens over it.
 */
export default function SignCategoryPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, category, categories } = loaderData;
  // With a sign open over it, the page is the backdrop: the sign has the page's only <h1>
  // and its own fallback notice.
  const signOpen = useOutlet() !== null;
  const Heading = signOpen ? "h2" : "h1";
  const pager = <CategoryPager lang={lang} categories={categories} current={category.slug} />;

  return (
    <>
      <article className="flex flex-col gap-6 surface px-5 py-7 sm:px-10 sm:py-10">
        {!signOpen && <FallbackNotice lang={lang} contentLang={category.contentLang} />}
        <Link
          to={signsPath(lang)}
          className="w-fit font-medium text-sign-blue underline underline-offset-4"
        >
          {t("nav.signs")}
        </Link>
        <header className="flex items-center justify-between gap-4">
          <div className="min-w-0">
            <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
              {t("signs.category", { code: category.code })}
            </p>
            <Heading className="mt-2 font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
              {category.name}
            </Heading>
          </div>
          {pager}
        </header>
        {category.description && (
          <p className="max-w-[40em] text-lg text-ink-soft">{category.description}</p>
        )}
        <section aria-labelledby="category-signs" className="flex flex-col gap-3">
          <h2 id="category-signs" className="font-display text-2xl font-extrabold tracking-tight">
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
          <section
            aria-labelledby="category-panels"
            className="flex flex-col gap-3 border-t border-line pt-5"
          >
            <h2 id="category-panels" className="font-display text-xl font-extrabold">
              {t("signs.categoryPanels")}
            </h2>
            <PanelRules lang={lang} rules={category.panels} show="panel" />
          </section>
        )}
        <div className="flex justify-end border-t border-line pt-5">{pager}</div>
      </article>
      <Outlet />
    </>
  );
}

function CategoryPager({
  lang,
  categories,
  current,
}: {
  lang: Language;
  categories: SignCatalogue["categories"];
  current: string;
}) {
  const { t } = useTranslation();
  const { previous, next } = neighbours(categories, current);
  return (
    <PrevNextNav
      label={t("signs.pager.categories")}
      previousLabel={t("signs.pager.previousCategory")}
      nextLabel={t("signs.pager.nextCategory")}
      previousTo={previous && signCategoryPath(lang, previous.slug)}
      nextTo={next && signCategoryPath(lang, next.slug)}
    />
  );
}
