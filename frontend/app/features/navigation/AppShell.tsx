import { type ReactNode, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import type { Language } from "~/i18n/languages";
import type { ChapterSummary } from "~/lib/api-types";
import { homePath } from "~/lib/paths";

import { LanguageSwitcher } from "./LanguageSwitcher";
import { NavigationDrawer } from "./NavigationDrawer";
import { Sidebar } from "./Sidebar";

interface AppShellProps {
  lang: Language;
  chapters: readonly ChapterSummary[];
  children: ReactNode;
}

/** Header (menu button, site name, language switcher), sidebar and main content. */
export function AppShell({ lang, chapters, children }: AppShellProps) {
  const { t } = useTranslation();
  const [menuOpen, setMenuOpen] = useState(false);
  const closeMenu = () => {
    setMenuOpen(false);
  };

  return (
    <div className="min-h-screen">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-20 focus:rounded focus:bg-white focus:px-3 focus:py-2"
      >
        {t("nav.skipToContent")}
      </a>
      <header className="sticky top-0 z-10 flex h-14 items-center gap-3 border-b border-gray-200 bg-white px-4">
        <button
          type="button"
          onClick={() => {
            setMenuOpen(true);
          }}
          aria-label={t("nav.openMenu")}
          aria-expanded={menuOpen}
          aria-controls="navigation-drawer"
          className="rounded px-2 py-1 text-xl leading-none hover:bg-gray-100 lg:hidden"
        >
          <span aria-hidden="true">☰</span>
        </button>
        <Link to={homePath(lang)} className="font-semibold text-gray-900">
          {t("app.name")}
        </Link>
        <div className="ml-auto">
          <LanguageSwitcher lang={lang} />
        </div>
      </header>

      <div className="mx-auto flex max-w-6xl">
        <aside className="sticky top-14 hidden h-[calc(100vh-3.5rem)] w-72 shrink-0 overflow-y-auto border-r border-gray-200 p-3 lg:block">
          <Sidebar lang={lang} chapters={chapters} />
        </aside>
        <main id="main" className="min-w-0 flex-1 p-6">
          {children}
        </main>
      </div>

      <NavigationDrawer open={menuOpen} onClose={closeMenu}>
        <Sidebar lang={lang} chapters={chapters} onNavigate={closeMenu} />
      </NavigationDrawer>
    </div>
  );
}
