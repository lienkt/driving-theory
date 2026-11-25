import { useTranslation } from "react-i18next";

import type { Language } from "~/i18n/languages";

/** Shown when the API served English because this page isn't translated yet. */
export function FallbackNotice({ lang, contentLang }: { lang: Language; contentLang: Language }) {
  const { t } = useTranslation();
  if (lang === contentLang) return null;
  return (
    <p role="note" className="mb-5 rounded-xl bg-note px-4 py-3 text-sm font-medium text-note-ink">
      {t("fallback.notice")}
    </p>
  );
}
