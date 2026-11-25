import { useTranslation } from "react-i18next";
import { Link, useLocation, useParams } from "react-router";

import type { Language } from "~/i18n/languages";
import type { ChapterSummary } from "~/lib/api-types";
import { chapterPath, lessonPath, normalizePath, quizPath, signsPath } from "~/lib/paths";

interface SidebarProps {
  lang: Language;
  chapters: readonly ChapterSummary[];
  /** Called when a link is followed, e.g. to close the mobile drawer. */
  onNavigate?: () => void;
}

interface SidebarLinkProps {
  to: string;
  current: string;
  onNavigate?: () => void;
  children: string;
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
 * Chapters in their fixed order, each collapsible (native <details>, so it works
 * before hydration and without JavaScript). The current chapter starts open. The
 * numbers come from a CSS counter (app.css), so each <summary> is the title alone.
 */
export function Sidebar({ lang, chapters, onNavigate }: SidebarProps) {
  const { t } = useTranslation();
  const { chapter: currentChapter } = useParams();
  const current = normalizePath(useLocation().pathname);

  return (
    <nav aria-label={t("nav.chapters")}>
      <ol className="chapter-list space-y-0.5">
        {chapters.map((chapter) => (
          <li key={chapter.slug}>
            <details open={chapter.slug === currentChapter}>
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
                {chapter.lessons.map((lesson) => (
                  <li key={lesson.slug}>
                    <SidebarLink
                      to={lessonPath(lang, chapter.slug, lesson.slug)}
                      current={current}
                      onNavigate={onNavigate}
                    >
                      {lesson.title}
                    </SidebarLink>
                  </li>
                ))}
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
      <div className="mt-2 border-t border-line pt-2">
        <SidebarLink to={signsPath(lang)} current={current} onNavigate={onNavigate}>
          {t("nav.signs")}
        </SidebarLink>
      </div>
    </nav>
  );
}
