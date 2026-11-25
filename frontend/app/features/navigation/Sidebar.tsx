import { useTranslation } from "react-i18next";
import { Link, useLocation, useParams } from "react-router";

import type { Language } from "~/i18n/languages";
import type { ChapterSummary } from "~/lib/api-types";
import { chapterPath, lessonPath, normalizePath, quizPath } from "~/lib/paths";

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
      className={`block rounded px-3 py-1.5 text-sm ${
        active ? "bg-teal-50 font-medium text-teal-800" : "text-gray-700 hover:bg-gray-100"
      }`}
    >
      {children}
    </Link>
  );
}

/**
 * Chapters in their fixed order, each collapsible (native <details>, so it works
 * before hydration and without JavaScript). The current chapter starts open.
 */
export function Sidebar({ lang, chapters, onNavigate }: SidebarProps) {
  const { t } = useTranslation();
  const { chapter: currentChapter } = useParams();
  const current = normalizePath(useLocation().pathname);

  return (
    <nav aria-label={t("nav.chapters")}>
      <ol className="space-y-1">
        {chapters.map((chapter) => (
          <li key={chapter.slug}>
            <details open={chapter.slug === currentChapter}>
              <summary className="cursor-pointer rounded px-3 py-2 font-medium text-gray-900 hover:bg-gray-100">
                {chapter.title}
              </summary>
              <ul className="mt-1 ml-3 space-y-0.5 border-l border-gray-200 pl-2">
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
    </nav>
  );
}
