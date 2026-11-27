import type { Language } from "../i18n/languages";

/**
 * Where the law text on the site comes from, and how recent it is (D9). Update these
 * dates whenever public/law/code-1975/ and the lessons are refreshed from Justel.
 */
export const LAW_SOURCE = {
  /** Justel's coordinated version of the 1975 decree that the site copies. */
  consolidatedOn: "2026-10-16",
  /** When the copy on the site was last checked against Justel. */
  checkedOn: "2026-11-26",
  url: {
    fr: "https://www.ejustice.just.fgov.be/eli/arrete/1975/12/01/1975120109/justel",
    nl: "https://www.ejustice.just.fgov.be/cgi_loi/article.pl?language=nl&lg_txt=n&type=&sort=&numac_search=&cn_search=1975120109&caller=eli&&view_numac=1975120109fr",
  },
} as const;

/** "16 Oct 2026" / "16 oct. 2026" / "16 okt 2026", the same at build time and in the browser. */
export function formatLawDate(isoDate: string, lang: Language): string {
  return new Intl.DateTimeFormat(`${lang}-BE`, {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${isoDate}T00:00:00Z`));
}
