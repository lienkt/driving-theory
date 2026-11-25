import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import type { Language } from "~/i18n/languages";
import type { PanelRule, SignRef } from "~/lib/api-types";
import { signCategoryPath, signPath } from "~/lib/paths";

/** A sign's code on a white plate, until the sign pages have pictures. */
export function SignCode({ code, large = false }: { code: string; large?: boolean }) {
  return (
    <span
      className={`inline-flex flex-none items-center justify-center rounded-lg border-2 border-ink bg-white font-display font-extrabold tracking-tight text-ink ${
        large ? "min-w-16 px-3 py-2 text-2xl" : "min-w-12 px-2 py-1 text-sm"
      }`}
    >
      {code}
    </span>
  );
}

/** A link to a sign page: its code, then its name or "name not written yet". */
export function SignLink({ lang, sign }: { lang: Language; sign: SignRef }) {
  const { t } = useTranslation();
  return (
    <Link
      to={signPath(lang, sign.categorySlug, sign.slug)}
      className="flex h-full min-h-11 items-center gap-3 rounded-xl border border-line bg-white px-3 py-2.5 text-ink no-underline transition-colors hover:border-sign-blue"
    >
      <SignCode code={sign.code} />{" "}
      <span className={`min-w-0 flex-1 text-[0.9375rem] ${sign.name ? "" : "text-muted"}`}>
        {sign.name ?? t("signs.unnamed")}
      </span>
    </Link>
  );
}

/** Rules for supplementary panels. ``show`` picks the side to show: the panel or its target. */
export function PanelRules({
  lang,
  rules,
  show,
}: {
  lang: Language;
  rules: readonly PanelRule[];
  show: "panel" | "target";
}) {
  const { t } = useTranslation();
  return (
    <ul className="flex flex-col gap-2">
      {rules.map((rule) => {
        const effect = t(`signs.effect.${rule.effect}`);
        let target = <SignLink lang={lang} sign={rule.panel} />;
        if (show === "target" && rule.sign) target = <SignLink lang={lang} sign={rule.sign} />;
        else if (show === "target" && rule.category) {
          target = (
            <Link
              to={signCategoryPath(lang, rule.category.slug)}
              className="flex min-h-11 items-center rounded-xl border border-line bg-white px-3 py-2.5 text-[0.9375rem] text-ink no-underline hover:border-sign-blue"
            >
              {t("signs.wholeCategory", { code: rule.category.code })}
            </Link>
          );
        }
        const key = `${rule.panel.slug}-${rule.sign?.slug ?? rule.category?.slug ?? ""}-${rule.effect}`;
        return (
          <li key={key} className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="min-w-0 flex-[1_1_16rem]">{target}</span>
            <span className="text-sm text-muted">{effect}</span>
          </li>
        );
      })}
    </ul>
  );
}
