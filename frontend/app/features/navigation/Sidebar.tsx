import { type ReactNode, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useParams, useRouteLoaderData } from "react-router";

import type { Language } from "~/i18n/languages";
import type { ChapterSummary } from "~/lib/api-types";
import { numberedLessonTitle } from "~/lib/lesson-number";
import { markdownHeadings } from "~/lib/markdown";
import { SignsButton, SignsCard } from "~/components/SignsCallToAction";
import {
  chapterPath,
  lessonPath,
  normalizePath,
  officialTextPath,
  quizPath,
  signsPath,
} from "~/lib/paths";
import type { loader as lessonLoader } from "~/routes/lesson";

import { useKeepCurrentInView } from "./useKeepCurrentInView";
import { useReadingPosition } from "./useReadingPosition";

const LESSON_ROUTE_ID = "routes/lesson";

interface SidebarProps {
  lang: Language;
  chapters: readonly ChapterSummary[];
  /** Called when a link is followed, e.g. to close the mobile drawer. */
  onNavigate?: () => void;
  /** The phone menu: the signs as a large card at the top instead of a button at the end. */
  signsFirst?: boolean;
}

interface SidebarLinkProps {
  to: string;
  current: string;
  onNavigate?: () => void;
  children: ReactNode;
}

/**
 * Marked aria-current="page" on its own page. Compared without a trailing slash, so
 * the pre-rendered HTML ("/fr/speed/") and the browser ("/fr/speed") agree.
 */
function SidebarLink({ to, current, onNavigate, children }: SidebarLinkProps) {
  const active = to === current;
  return (
    <Link
      to={to}
      aria-current={active ? "page" : undefined}
      onClick={onNavigate}
      className={`flex min-h-10 items-center rounded-lg px-2.5 py-1.5 text-[0.9375rem] no-underline ${
        active
          ? "bg-sign-blue-tint font-semibold text-sign-blue"
          : "text-ink-soft hover:bg-ground hover:text-ink"
      }`}
    >
      {children}
    </Link>
  );
}

/**
 * The contents of the site, tied to the page being read (trafficrules-style, design B):
 * - chapters in their fixed order, each collapsible (native <details>, so it works before
 *   hydration); the current chapter starts open, and all can be opened or closed at once;
 * - on a lesson page, the lesson's sections under it: a link scrolls to the section, and
 *   the section being read is highlighted while scrolling;
 * - a reading progress bar for the page;
 * - its scroll box follows the reader: the current section (or page) stays in the middle.
 * The chapter numbers come from a CSS counter (app.css), so each <summary> is the title alone.
 */
export function Sidebar({ lang, chapters, onNavigate, signsFirst = false }: SidebarProps) {
  const { t } = useTranslation();
  const { chapter: currentChapter, lesson: currentLesson } = useParams();
  const current = normalizePath(useLocation().pathname);
  const lessonData = useRouteLoaderData<typeof lessonLoader>(LESSON_ROUTE_ID);
  const headings = useMemo(
    () =>
      lessonData
        ? markdownHeadings(lessonData.lesson.bodyMd).filter((heading) => heading.level <= 3)
        : [],
    [lessonData],
  );
  const { progress, activeId } = useReadingPosition(headings.map((heading) => heading.id));
  const nav = useRef<HTMLElement>(null);
  useKeepCurrentInView(nav, `${current}#${activeId ?? ""}`);

  const [open, setOpen] = useState<ReadonlySet<string>>(
    () => new Set(currentChapter ? [currentChapter] : []),
  );
  // Following a link to another chapter opens it, and keeps the others as they were
  // (state adjusted while rendering, not in an effect).
  const [seenChapter, setSeenChapter] = useState(currentChapter);
  if (currentChapter !== seenChapter) {
    setSeenChapter(currentChapter);
    if (currentChapter) setOpen((before) => new Set(before).add(currentChapter));
  }
  const toggle = (slug: string, isOpen: boolean) => {
    setOpen((before) => {
      if (before.has(slug) === isOpen) return before;
      const next = new Set(before);
      if (isOpen) next.add(slug);
      else next.delete(slug);
      return next;
    });
  };

  return (
    <nav ref={nav} aria-label={t("nav.chapters")} className="flex flex-col gap-3">
      {signsFirst && (
        <SignsCard
          lang={lang}
          current={current.startsWith(signsPath(lang))}
          onNavigate={onNavigate}
        />
      )}
      <div className="flex flex-col gap-2.5 rounded-xl bg-ground px-3 py-3">
        <p className="font-display text-sm font-extrabold tracking-[0.12em] text-ink uppercase">
          {t("nav.contents")}
        </p>
        <div className="flex items-center gap-2.5">
          <div
            role="progressbar"
            aria-label={t("nav.readingProgress")}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress}
            className="h-2 flex-1 overflow-hidden rounded-full bg-line"
          >
            <div
              className="h-full rounded-full bg-gradient-to-r from-[#f5862f] to-accent transition-[width] duration-150"
              style={{ width: `${String(progress)}%` }}
            />
          </div>
          <span className="min-w-[3.25rem] rounded-full bg-accent-tint px-2 py-0.5 text-center font-display text-xs font-extrabold text-accent-dark tabular-nums">
            {progress}%
          </span>
        </div>
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          <OpenAllButton
            label={t("nav.expandAll")}
            sign="+"
            onClick={() => {
              setOpen(new Set(chapters.map((chapter) => chapter.slug)));
            }}
          />
          <OpenAllButton
            label={t("nav.collapseAll")}
            sign="−"
            onClick={() => {
              setOpen(new Set());
            }}
          />
        </div>
      </div>

      <ol className="chapter-list space-y-0.5">
        {chapters.map((chapter) => (
          <li key={chapter.slug}>
            <details
              open={open.has(chapter.slug)}
              onToggle={(event) => {
                toggle(chapter.slug, event.currentTarget.open);
              }}
            >
              <summary className="chapter-summary flex min-h-11 cursor-pointer items-center gap-2.5 rounded-lg px-2 py-1.5 leading-snug font-medium text-ink hover:bg-ground">
                {chapter.title}
              </summary>
              <ul className="mt-0.5 mb-2 ml-5 space-y-0.5 border-l-2 border-dashed border-line-strong pl-3">
                <li>
                  <SidebarLink
                    to={chapterPath(lang, chapter.slug)}
                    current={current}
                    onNavigate={onNavigate}
                  >
                    {t("nav.overview")}
                  </SidebarLink>
                </li>
                {chapter.lessons.map((lesson, index) => {
                  const reading =
                    chapter.slug === currentChapter &&
                    lesson.slug === currentLesson &&
                    headings.length > 0;
                  return (
                    <li key={lesson.slug}>
                      <LessonLink
                        to={lessonPath(lang, chapter.slug, lesson.slug)}
                        current={current}
                        number={`${String(chapter.position)}.${String(index + 1)}`}
                        title={lesson.title}
                        onNavigate={onNavigate}
                      />
                      {reading && (
                        <ol
                          aria-label={t("nav.sections")}
                          className="my-1 ml-[1.35rem] border-l-2 border-dotted border-line-strong"
                        >
                          {headings.map((heading) => {
                            const active = heading.id === activeId;
                            return (
                              <li key={heading.id}>
                                <a
                                  href={`#${heading.id}`}
                                  aria-current={active ? "location" : undefined}
                                  onClick={onNavigate}
                                  className={`flex min-h-9 items-center gap-2 py-1 pr-2 text-sm ${heading.level === 3 ? "pl-7" : "pl-3"} leading-snug no-underline transition-colors ${
                                    active
                                      ? "font-semibold text-sign-blue"
                                      : "text-muted hover:text-ink"
                                  }`}
                                >
                                  <span
                                    aria-hidden="true"
                                    className={`-ml-[1.15rem] size-2.5 flex-none rounded-full border-2 ${
                                      active
                                        ? "border-accent bg-accent"
                                        : "border-line-strong bg-white"
                                    }`}
                                  />
                                  {heading.text}
                                </a>
                              </li>
                            );
                          })}
                        </ol>
                      )}
                    </li>
                  );
                })}
                {chapter.questionCount > 0 && (
                  <li>
                    <SidebarLink
                      to={quizPath(lang, chapter.slug)}
                      current={current}
                      onNavigate={onNavigate}
                    >
                      {t("nav.questions")}
                    </SidebarLink>
                  </li>
                )}
              </ul>
            </details>
          </li>
        ))}
      </ol>
      {/* After every lesson: the whole law, apart from the lessons that explain it. */}
      <div className="border-t border-line pt-2">
        <SidebarLink to={officialTextPath(lang)} current={current} onNavigate={onNavigate}>
          <span className="flex items-center gap-2.5">
            <ScrollIcon />
            {t("nav.officialText")}
          </span>
        </SidebarLink>
      </div>
      {!signsFirst && (
        <div className="border-t border-line px-1 pt-3 pb-1">
          <SignsButton
            lang={lang}
            current={current.startsWith(signsPath(lang))}
            onNavigate={onNavigate}
            className="w-full"
          />
        </div>
      )}
    </nav>
  );
}

/** A rolled document: the law text. */
function ScrollIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="size-5 flex-none"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M7 3h11a2 2 0 0 1 2 2v2h-4" />
      <path d="M16 7v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-1h10" />
      <path d="M7 3a2 2 0 0 0-2 2v13" />
      <path d="M9 8h4M9 12h4" />
    </svg>
  );
}

function OpenAllButton({
  label,
  sign,
  onClick,
}: {
  label: string;
  sign: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="inline-flex min-h-8 items-center gap-1.5 text-sm font-semibold text-sign-blue hover:text-sign-blue-dark"
    >
      <span
        aria-hidden="true"
        className="flex size-[1.125rem] items-center justify-center rounded bg-sign-blue font-display text-xs leading-none font-extrabold text-white"
      >
        {sign}
      </span>
      {label}
    </button>
  );
}

/** "Title II · Articles 9–11 — Position and speed": the articles in a small tag, then the
 * topic. Titles without that pattern are shown as they are. */
function LessonLabel({ title }: { title: string }) {
  const numbered = numberedLessonTitle(title);
  if (!numbered) return <>{title}</>;
  const articles = numbered.reference.split(" · ").pop() ?? numbered.reference;
  return (
    <span className="flex min-w-0 flex-col">
      <span className="font-display text-[0.6875rem] font-extrabold tracking-[0.06em] text-muted uppercase">
        {articles}
      </span>
      <span>{numbered.title}</span>
    </span>
  );
}

/** A lesson in the sidebar: its number (2.3) in a ring, the articles, then the topic. The
 * lesson being read gets an orange edge and a filled ring, so the reader's place stands out. */
function LessonLink({
  to,
  current,
  number,
  title,
  onNavigate,
}: {
  to: string;
  current: string;
  number: string;
  title: string;
  onNavigate?: () => void;
}) {
  const active = to === current;
  return (
    <Link
      to={to}
      aria-current={active ? "page" : undefined}
      onClick={onNavigate}
      className={`group flex min-h-11 items-start gap-2.5 rounded-lg border-l-[3px] py-2 pr-2 pl-2 text-[0.9375rem] no-underline transition-colors ${
        active
          ? "border-accent bg-sign-blue-tint font-semibold text-sign-blue"
          : "border-transparent text-ink-soft hover:bg-ground hover:text-ink"
      }`}
    >
      <span
        aria-hidden="true"
        className={`mt-0.5 flex size-7 flex-none items-center justify-center rounded-full border-2 font-display text-[0.6875rem] font-extrabold tabular-nums ${
          active
            ? "border-accent bg-accent text-white"
            : "border-line-strong bg-white text-muted group-hover:border-sign-blue group-hover:text-sign-blue"
        }`}
      >
        {number}
      </span>
      <LessonLabel title={title} />
    </Link>
  );
}
