import { type ReactNode, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";

import { Logo } from "~/components/Logo";
import type { Language } from "~/i18n/languages";
import type { ChapterSummary } from "~/lib/api-types";
import { homePath, normalizePath } from "~/lib/paths";

import { LanguageSwitcher } from "./LanguageSwitcher";
import { NavigationDrawer } from "./NavigationDrawer";
import { Sidebar } from "./Sidebar";

interface AppShellProps {
  lang: Language;
  chapters: readonly ChapterSummary[];
  children: ReactNode;
}

/**
 * Header (menu button, site name, language switcher) over the lane-marking stripe,
 * then the sidebar and the page, then the footer. The home page lists the chapters
 * itself, so it has no sidebar on wide screens.
 */
export function AppShell({ lang, chapters, children }: AppShellProps) {
  const { t } = useTranslation();
  const isHome = normalizePath(useLocation().pathname) === homePath(lang);
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = () => {
    setMenuOpen(false);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-30 focus:rounded-lg focus:bg-white focus:px-4 focus:py-3 focus:font-semibold focus:text-sign-blue focus:shadow"
      >
        {t("nav.skipToContent")}
      </a>

      <div className="sticky top-0 z-20">
        <header className="flex items-center gap-2 bg-white px-3 py-2 sm:gap-4 sm:px-8 sm:py-3">
          <button
            type="button"
            onClick={() => {
              setMenuOpen(true);
            }}
            aria-label={t("nav.openMenu")}
            aria-expanded={menuOpen}
            aria-controls="navigation-drawer"
            className="flex size-11 flex-none items-center justify-center rounded-lg bg-chip text-ink hover:bg-line lg:hidden"
          >
            <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
              <path
                d="M3 5.5h14M3 10h14M3 14.5h14"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
          </button>
          <Link
            to={homePath(lang)}
            className="flex min-h-11 min-w-0 flex-1 items-center gap-3 text-ink no-underline"
          >
            <Logo />
            <span className="truncate font-display text-lg font-extrabold tracking-tight sm:text-xl">
              {t("app.name")}
            </span>
          </Link>
          <LanguageSwitcher lang={lang} />
        </header>
        <div aria-hidden="true" className="lane-stripe" />
      </div>

      <div className="mx-auto flex w-full max-w-[1240px] flex-1 gap-8 px-4 py-6 sm:px-8 sm:py-8">
        {!isHome && (
          <aside className="sticky top-[88px] hidden max-h-[calc(100vh-104px)] w-72 flex-none self-start overflow-y-auto rounded-2xl border border-line bg-white p-3 lg:block">
            <Sidebar lang={lang} chapters={chapters} />
          </aside>
        )}
        <main id="main" className="min-w-0 flex-1">
          {children}
        </main>
      </div>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-[1240px] flex-wrap justify-between gap-x-6 gap-y-2 px-4 py-6 text-sm text-muted sm:px-8">
          <p>{t("footer.source")}</p>
          <p>{t("footer.independent")}</p>
        </div>
      </footer>

      <NavigationDrawer open={menuOpen} onClose={closeMenu}>
        <Sidebar lang={lang} chapters={chapters} onNavigate={closeMenu} />
      </NavigationDrawer>
    </div>
  );
}
