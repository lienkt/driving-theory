import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { quizSigns } from "~/features/signs/quiz";
import { type QuizCategory, SignQuiz } from "~/features/signs/SignQuiz";
import { getI18n } from "~/i18n";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { signQuizPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/sign-quiz";

/**
 * Every sign the quiz can ask about, from the catalogue and each category (no API of its
 * own): pre-rendered into the page, so the quiz runs entirely in the browser.
 */
export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const api = createApiClient();
  const catalogue = unwrap(
    await api.GET("/api/v1/signs", { params: { query: { lang } } }),
    "GET /api/v1/signs",
  );
  const details = await Promise.all(
    catalogue.categories.map(async (category) =>
      unwrap(
        await api.GET("/api/v1/signs/{category}", {
          params: { path: { category: category.slug }, query: { lang } },
        }),
        `GET /api/v1/signs/${category.slug}`,
      ),
    ),
  );
  const signs = quizSigns(details.flatMap((detail) => detail.signs));
  const categories: QuizCategory[] = catalogue.categories
    .map(({ slug, code, name }) => ({
      slug,
      code,
      name,
      count: signs.filter((sign) => sign.categorySlug === slug).length,
    }))
    .filter((category) => category.count > 0);
  return {
    lang,
    signs,
    categories,
    contentLang: catalogue.contentLang,
    availableLangs: catalogue.availableLangs,
  };
}

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, availableLangs } = loaderData;
  const { t } = getI18n(lang);
  return [
    { title: pageTitle(lang, t("signs.quiz.title")) },
    { name: "description", content: t("signs.quiz.metaDescription") },
    ...seoLinks(SITE_URL, { lang, availableLangs, pathFor: (l) => signQuizPath(l) }),
  ];
}

/** /{lang}/signs/quiz: guess the sign from its picture (features/signs/SignQuiz.tsx). */
export default function SignQuizPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, signs, categories, contentLang } = loaderData;

  return (
    <div className="flex flex-col gap-5">
      <FallbackNotice lang={lang} contentLang={contentLang} />
      <header className="flex flex-col gap-2">
        <Link
          to={signsPath(lang)}
          className="w-fit text-sm font-medium text-sign-blue underline underline-offset-4"
        >
          {t("nav.signs")}
        </Link>
        <h1 className="font-display text-3xl leading-tight font-black tracking-tight sm:text-4xl">
          {t("signs.quiz.title")}
        </h1>
        <p className="text-[0.9375rem] leading-relaxed text-ink-soft">{t("signs.quiz.intro")}</p>
      </header>
      <SignQuiz lang={lang} signs={signs} categories={categories} />
    </div>
  );
}
