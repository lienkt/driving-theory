import { useTranslation } from "react-i18next";

import type { Language } from "~/i18n/languages";

/** Shown when the API served English because this page isn't translated yet. */
export function FallbackNotice({ lang, contentLang }: { lang: Language; contentLang: Language }) {
  const { t } = useTranslation();
  if (lang === contentLang) return null;
  return (
    <p
      role="note"
      className="mb-4 rounded border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900"
    >
      {t("fallback.notice")}
    </p>
  );
}
