import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { WarningSignIcon } from "~/components/SignsCallToAction";
import { getI18n } from "~/i18n";
import { LANGUAGES } from "~/i18n/languages";
import { requireLanguage } from "~/lib/loaders";
import { chapterPath, homePath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/lang-home";
import { useLayoutData } from "./lang-layout";

export function meta({ params }: Route.MetaArgs) {
  const lang = requireLanguage(params.lang);
  const { t } = getI18n(lang);
  return [
    { title: t("home.metaTitle") },
    { name: "description", content: t("home.metaDescription") },
    // The home page is UI text only, so it exists in every language.
    ...seoLinks(SITE_URL, { lang, availableLangs: LANGUAGES, pathFor: homePath }),
  ];
}

const STEPS = [
  { title: "home.step1Title", text: "home.step1Text" },
  { title: "home.step2Title", text: "home.step2Text" },
  { title: "home.step3Title", text: "home.step3Text" },
] as const;

const chip =
  "inline-flex items-center rounded-full border border-line bg-white px-3 py-1.5 text-sm font-medium";

/** /{lang}: introduction and the chapter list (D3). The data comes from the layout's loader. */
export default function LangHome() {
  const { t } = useTranslation();
  const { lang, chapters } = useLayoutData();

  return (
    <div className="flex flex-col gap-12 py-2 sm:gap-14 sm:py-6">
      <section className="flex flex-wrap items-stretch gap-x-12 gap-y-8">
        <div className="flex min-w-0 flex-[999_1_30rem] flex-col justify-center gap-4">
          <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
            {t("home.eyebrow")}
          </p>
          <h1 className="font-display text-4xl leading-[1.05] font-extrabold tracking-tight sm:text-5xl">
            {t("home.heading")}
          </h1>
          <p className="max-w-[34em] text-lg text-ink-soft">{t("home.intro")}</p>
          <ul className="flex flex-wrap gap-2 pt-1">
            <li className={chip}>{t("home.chapterCount", { count: chapters.length })}</li>
            <li className={chip}>
              {LANGUAGES.map((code) => t(`languageNames.${code}`)).join(" · ")}
            </li>
            <li className={chip}>{t("home.lawLinked")}</li>
          </ul>
        </div>

        <aside
          aria-labelledby="how-it-works"
          className="flex min-w-0 flex-[1_1_20rem] flex-col gap-4 surface p-6"
        >
          <h2
            id="how-it-works"
            className="font-display text-sm font-bold tracking-[0.14em] text-muted uppercase"
          >
            {t("home.howTitle")}
          </h2>
          <ol className="flex flex-col gap-4">
            {STEPS.map((step, index) => (
              <li key={step.title} className="flex items-start gap-3.5">
                <span aria-hidden="true" className="sign-tile size-9 text-base">
                  {index + 1}
                </span>
                <span>
                  <span className="block font-semibold">{t(step.title)}</span>
                  <span className="block text-sm text-muted">{t(step.text)}</span>
                </span>
              </li>
            ))}
          </ol>
        </aside>
      </section>

      <section aria-labelledby="chapters" className="flex flex-col gap-5">
        <div className="flex flex-wrap items-baseline justify-between gap-3 border-b-2 border-ink pb-2.5">
          <h2 id="chapters" className="font-display text-3xl font-extrabold tracking-tight">
            {t("nav.chapters")}
          </h2>
          <p className="text-sm text-muted">{t("home.chaptersHint")}</p>
        </div>
        <ol className="grid gap-3.5 sm:grid-cols-[repeat(auto-fill,minmax(18rem,1fr))]">
          {chapters.map((chapter, index) => (
            <li key={chapter.slug}>
              <Link
                to={chapterPath(lang, chapter.slug)}
                className="flex h-full min-h-11 items-center gap-4 tile px-5 py-4 text-ink no-underline"
              >
                <span aria-hidden="true" className="sign-tile size-12 text-xl">
                  {index + 1}
                </span>
                <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                  <span className="font-display text-lg leading-tight font-bold">
                    {chapter.title}
                  </span>
                  <span className="flex flex-wrap gap-x-1.5 text-sm text-muted">
                    <span>{t("home.chapterLessons", { count: chapter.lessons.length })}</span>
                    <span aria-hidden="true">·</span>
                    <span>{t("home.chapterQuestions", { count: chapter.questionCount })}</span>
                  </span>
                </span>
                <svg
                  width="20"
                  height="20"
                  viewBox="0 0 20 20"
                  aria-hidden="true"
                  className="flex-none"
                >
                  <path
                    d="M7 4l6 6-6 6"
                    fill="none"
                    stroke="#0a4fa3"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </Link>
            </li>
          ))}
        </ol>
      </section>

      <Link
        to={signsPath(lang)}
        className="group relative flex min-h-11 flex-wrap items-center justify-between gap-x-6 gap-y-3 overflow-hidden rounded-[1.25rem] bg-gradient-to-br from-[#f5862f] to-accent-dark px-6 py-6 text-white no-underline shadow-[0_18px_40px_-20px_rgb(242_113_28/0.8)] sm:px-8"
      >
        <span className="flex min-w-0 items-center gap-4">
          <span className="animate-attention flex size-14 flex-none items-center justify-center rounded-2xl bg-white/20">
            <WarningSignIcon size={32} />
          </span>
          <span className="flex min-w-0 flex-col gap-1">
            <span className="font-display text-2xl font-extrabold tracking-tight">
              {t("nav.signs")}
            </span>
            <span className="text-white/90">{t("home.signsText")}</span>
          </span>
        </span>
        <span
          aria-hidden="true"
          className="flex size-11 flex-none items-center justify-center rounded-full bg-white font-display text-xl font-extrabold text-accent-dark transition-transform group-hover:translate-x-1"
        >
          →
        </span>
      </Link>
    </div>
  );
}
