import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { HomeIllustration } from "~/components/HomeIllustration";
import { LawUpdateBadge } from "~/components/LawUpdateBadge";
import { Logo } from "~/components/Logo";
import { WarningSignIcon } from "~/components/SignsCallToAction";
import { getI18n } from "~/i18n";
import { LANGUAGES } from "~/i18n/languages";
import { requireLanguage } from "~/lib/loaders";
import { chapterPath, homePath, lessonPath, signsPath } from "~/lib/paths";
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
  { title: "home.step1Title", text: "home.step1Text", icon: "book" },
  { title: "home.step2Title", text: "home.step2Text", icon: "law" },
  { title: "home.step3Title", text: "home.step3Text", icon: "check" },
] as const;

const chip =
  "inline-flex items-center gap-1.5 rounded-full border border-line bg-white/80 px-3 py-1.5 text-sm font-medium shadow-[0_1px_2px_rgb(16_24_40/0.04)]";

/** Simple, rounded icons for the three steps. */
function StepIcon({ icon }: { icon: (typeof STEPS)[number]["icon"] }) {
  const common = {
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 2.2,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="size-7">
      {icon === "book" && (
        <path
          {...common}
          d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5zM4 20.5A2.5 2.5 0 0 0 6.5 23H20v-5"
        />
      )}
      {icon === "law" && (
        <path
          {...common}
          d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"
        />
      )}
      {icon === "check" && (
        <>
          <circle {...common} cx="12" cy="12" r="9" />
          <path {...common} d="m8 12.5 2.8 2.8L16.5 9.5" />
        </>
      )}
    </svg>
  );
}

/**
 * /{lang}: Vroomie's welcome, the three steps, and the chapters as stops on a road to the
 * licence (D3). The data comes from the layout's loader.
 */
export default function LangHome() {
  const { t } = useTranslation();
  const { lang, chapters } = useLayoutData();
  const first = chapters[0];
  const firstLesson = first?.lessons[0];
  const start = first
    ? firstLesson
      ? lessonPath(lang, first.slug, firstLesson.slug)
      : chapterPath(lang, first.slug)
    : signsPath(lang);

  return (
    <div className="flex flex-col gap-16 py-2 sm:gap-20 sm:py-6">
      {/* Welcome */}
      <section className="grid items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="flex min-w-0 flex-col items-start gap-5">
          <p className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1.5 font-display text-sm font-extrabold text-sign-blue shadow-[0_2px_10px_-4px_rgb(37_70_212/0.35)]">
            <span className="flex size-6 [&>svg]:size-full">
              <Logo />
            </span>
            {t("home.greeting")}
          </p>
          <h1 className="font-display text-4xl leading-[1.05] font-black tracking-tight sm:text-[3.4rem]">
            {t("home.heading")}
          </h1>
          <p className="max-w-[34em] text-lg text-ink-soft">{t("home.intro")}</p>
          <div className="flex flex-wrap items-center gap-3">
            <Link to={start} className="btn-accent gap-2 px-6 text-lg">
              {t("home.start")}
              <span aria-hidden="true">→</span>
            </Link>
            <Link
              to={signsPath(lang)}
              className="inline-flex min-h-11 items-center rounded-[0.875rem] border border-line bg-white px-5 font-display font-extrabold text-ink no-underline hover:border-sign-blue-line hover:text-sign-blue"
            >
              {t("nav.signs")}
            </Link>
          </div>
          <LawUpdateBadge lang={lang} />
          <ul className="flex flex-wrap gap-2">
            <li className={chip}>{t("home.eyebrow")}</li>
            <li className={chip}>{t("home.chapterCount", { count: chapters.length })}</li>
            <li className={chip}>
              {LANGUAGES.map((code) => t(`languageNames.${code}`)).join(" · ")}
            </li>
            <li className={chip}>{t("home.lawLinked")}</li>
          </ul>
        </div>
        <div className="flex justify-center lg:justify-end">
          <HomeIllustration />
        </div>
      </section>

      {/* How it works */}
      <aside aria-labelledby="how-it-works" className="flex flex-col gap-6">
        <h2
          id="how-it-works"
          className="text-center font-display text-3xl font-black tracking-tight"
        >
          {t("home.howTitle")}
        </h2>
        <ol className="relative grid gap-4 md:grid-cols-3 md:gap-6">
          <span
            aria-hidden="true"
            className="absolute top-12 right-[16%] left-[16%] hidden border-t-[3px] border-dashed border-accent/50 md:block"
          />
          {STEPS.map((step, index) => (
            <li
              key={step.title}
              className="surface relative flex flex-col items-center gap-3 px-6 pt-6 pb-7 text-center"
            >
              <span className="relative flex size-14 items-center justify-center rounded-2xl bg-sign-blue-tint text-sign-blue">
                <StepIcon icon={step.icon} />
                <span className="absolute -top-2 -right-2 flex size-6 items-center justify-center rounded-full bg-accent font-display text-xs font-extrabold text-white shadow">
                  {index + 1}
                </span>
              </span>
              <span className="font-display text-lg font-extrabold">{t(step.title)}</span>
              <span className="text-sm text-muted">{t(step.text)}</span>
            </li>
          ))}
        </ol>
      </aside>

      {/* The route: chapters as stops */}
      <section aria-labelledby="chapters" className="flex flex-col gap-6">
        <div className="flex flex-col items-center gap-1.5 text-center">
          <h2 id="chapters" className="font-display text-3xl font-black tracking-tight">
            {t("home.routeTitle")}
          </h2>
          <p className="text-muted">{t("home.chaptersHint")}</p>
        </div>
        <ol className="relative mx-auto flex w-full max-w-3xl flex-col gap-4">
          <span
            aria-hidden="true"
            className="absolute top-6 bottom-6 left-[1.6rem] w-2 rounded-full bg-[#2b3352] [background-image:repeating-linear-gradient(to_bottom,#f2711c_0_12px,transparent_12px_24px)] [background-position:center] [background-repeat:repeat-y] [background-size:2px_24px] sm:left-[1.85rem]"
          />
          {chapters.map((chapter, index) => (
            <li key={chapter.slug} className="relative flex items-center gap-4 sm:gap-5">
              <span
                aria-hidden="true"
                className="z-10 flex size-[3.25rem] flex-none items-center justify-center rounded-full border-4 border-white bg-sign-blue font-display text-xl font-black text-white shadow-[0_6px_16px_-6px_rgb(37_70_212/0.7)] sm:size-[3.75rem]"
              >
                {index + 1}
              </span>
              <Link
                to={chapterPath(lang, chapter.slug)}
                className="tile flex min-h-11 min-w-0 flex-1 items-center gap-4 px-5 py-4 text-ink no-underline"
              >
                <span className="flex min-w-0 flex-1 flex-col gap-1">
                  <span className="font-display text-lg leading-tight font-extrabold">
                    {chapter.title}
                  </span>
                  <span className="flex flex-wrap gap-x-1.5 text-sm text-muted">
                    <span>{t("home.chapterLessons", { count: chapter.lessons.length })}</span>
                    <span aria-hidden="true">·</span>
                    <span>{t("home.chapterQuestions", { count: chapter.questionCount })}</span>
                  </span>
                </span>
                <span
                  aria-hidden="true"
                  className="flex size-9 flex-none items-center justify-center rounded-full bg-sign-blue-tint font-display font-extrabold text-sign-blue"
                >
                  →
                </span>
              </Link>
            </li>
          ))}
          <li className="relative flex items-center gap-4 sm:gap-5">
            <span
              aria-hidden="true"
              className="z-10 flex size-[3.25rem] flex-none items-center justify-center rounded-full border-4 border-white bg-accent text-2xl shadow-[0_6px_16px_-6px_rgb(242_113_28/0.8)] sm:size-[3.75rem]"
            >
              <svg viewBox="0 0 24 24" className="size-6" aria-hidden="true">
                <path d="M6 21V4" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" />
                <path d="M6 4h12l-2.5 4L18 12H6" fill="#fff" />
              </svg>
            </span>
            <p className="font-display text-lg font-extrabold text-accent-dark">
              {t("home.finish")}
            </p>
          </li>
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
