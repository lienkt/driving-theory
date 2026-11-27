import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { LawLinkList } from "~/components/LawLinkList";
import { MarkdownBody } from "~/components/MarkdownBody";
import { PanelRules, SignLink, SignPicture } from "~/features/signs/SignParts";
import { getI18n } from "~/i18n";
import type { Language } from "~/i18n/languages";
import type { SignDetail, SignRef } from "~/lib/api-types";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { signCategoryPath, signImageUrl, signPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/sign";

export async function loader({ params }: Route.LoaderArgs) {
  const lang = requireLanguage(params.lang);
  const sign = unwrap(
    await createApiClient().GET("/api/v1/signs/{category}/{sign}", {
      params: { path: { category: params.category, sign: params.sign }, query: { lang } },
    }),
    `GET /api/v1/signs/${params.category}/${params.sign}`,
  );
  return { lang, sign };
}

/** The sign's name, or "Sign C43" until the name is written. */
export function signHeading(lang: Language, sign: Pick<SignRef, "code" | "name">): string {
  return sign.name ?? getI18n(lang).t("signs.signTitle", { code: sign.code });
}

/** Switching language reloads the content (lib/loaders.ts). */
export const shouldRevalidate = revalidateOnLanguageChange;

export function meta({ loaderData }: Route.MetaArgs) {
  const { lang, sign } = loaderData;
  const title = sign.name ? `${sign.code} – ${sign.name}` : signHeading(lang, sign);
  return [
    { title: pageTitle(lang, title) },
    {
      name: "description",
      content: getI18n(lang).t("signs.signMetaDescription", {
        code: sign.code,
        category: sign.category.name,
      }),
    },
    ...seoLinks(SITE_URL, {
      lang,
      availableLangs: sign.availableLangs,
      pathFor: (l) => signPath(l, sign.category.slug, sign.slug),
    }),
  ];
}

const ROLES = ["defines", "cited", "transitional"] as const;
const RELATIONS = ["ends", "endedBy", "composedOf", "partOf", "similarTo"] as const;

/** /{lang}/signs/{category}/{sign}: one sign, its law text and the signs it relates to. */
export default function SignPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, sign } = loaderData;
  const relations = RELATIONS.filter((key) => sign[key].length > 0);

  return (
    <article className="flex flex-col gap-6 rounded-2xl border border-line bg-white px-5 py-7 sm:px-10 sm:py-10">
      <FallbackNotice lang={lang} contentLang={sign.contentLang} />
      <nav className="flex flex-wrap items-center gap-x-2 text-sm">
        <Link
          to={signsPath(lang)}
          className="font-medium text-sign-blue underline underline-offset-4"
        >
          {t("nav.signs")}
        </Link>
        <span aria-hidden="true" className="text-muted">
          /
        </span>
        <Link
          to={signCategoryPath(lang, sign.category.slug)}
          className="font-medium text-sign-blue underline underline-offset-4"
        >
          {sign.category.name}
        </Link>
      </nav>
      <header className="flex items-center gap-4 sm:gap-5">
        <SignPicture
          code={sign.code}
          imagePath={sign.images[0]?.path}
          alt={signImageAlt(lang, sign, sign.images[0]?.value)}
          large
        />
        <div className="min-w-0">
          <p className="font-display text-sm font-bold tracking-[0.14em] text-sign-blue uppercase">
            {t("signs.category", { code: sign.category.code })}
          </p>
          <h1 className="font-display text-3xl leading-tight font-extrabold tracking-tight sm:text-4xl">
            {signHeading(lang, sign)}
          </h1>
        </div>
      </header>

      {!sign.isOfficialCode && <p className="text-sm text-muted">{t("signs.ownCode")}</p>}
      {sign.meaningMd ? (
        <MarkdownBody markdown={sign.meaningMd} />
      ) : (
        !sign.name && (
          <p className="max-w-[40em] rounded-xl border-[1.5px] border-dashed border-line-strong px-4 py-3.5 text-muted">
            {t("signs.noName")}
          </p>
        )
      )}

      <ImageSection lang={lang} sign={sign} />

      <LawSection sign={sign} />

      {relations.length > 0 && (
        <section
          aria-labelledby="related"
          className="flex flex-col gap-4 border-t border-line pt-5"
        >
          <h2 id="related" className="font-display text-xl font-extrabold">
            {t("signs.related")}
          </h2>
          {relations.map((key) => (
            <div key={key} className="flex flex-col gap-2">
              <h3 className="text-sm font-bold tracking-[0.08em] text-muted uppercase">
                {t(`signs.${key}`)}
              </h3>
              <ul className="grid gap-2.5 sm:grid-cols-[repeat(auto-fill,minmax(15rem,1fr))]">
                {sign[key].map((other) => (
                  <li key={other.slug}>
                    <SignLink lang={lang} sign={other} />
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}

      {sign.panels.length > 0 && (
        <section aria-labelledby="panels" className="flex flex-col gap-3 border-t border-line pt-5">
          <h2 id="panels" className="font-display text-xl font-extrabold">
            {t("signs.panels")}
          </h2>
          <PanelRules lang={lang} rules={sign.panels} show="panel" />
        </section>
      )}
      {sign.panelFor.length > 0 && (
        <section
          aria-labelledby="panel-for"
          className="flex flex-col gap-3 border-t border-line pt-5"
        >
          <h2 id="panel-for" className="font-display text-xl font-extrabold">
            {t("signs.panelFor")}
          </h2>
          <PanelRules lang={lang} rules={sign.panelFor} show="target" />
        </section>
      )}
    </article>
  );
}

function signImageAlt(lang: Language, sign: SignDetail, value?: string | null): string {
  const heading = sign.name ? `${sign.code} – ${sign.name}` : signHeading(lang, sign);
  return value ? getI18n(lang).t("signs.variant", { sign: heading, value }) : heading;
}

/** Further images (other values), then who drew each image and under which licence (D7). */
function ImageSection({ lang, sign }: { lang: Language; sign: SignDetail }) {
  const { t } = useTranslation();
  if (sign.images.length === 0) return null;
  const others = sign.images.slice(1);
  const credits = new Map<string, ReactNode>();
  for (const image of sign.images) {
    if (image.source === "own") {
      credits.set(`own:${image.license}`, t("signs.credit.own", { license: image.license }));
      continue;
    }
    const author = image.author ?? t("signs.credit.unknownAuthor");
    credits.set(
      `${image.sourceUrl ?? ""}:${author}:${image.license}`,
      <>
        {t("signs.credit.external", { author, license: image.license })}
        {image.sourceUrl && (
          <>
            {" ("}
            <a href={image.sourceUrl} target="_blank" rel="noreferrer" className="underline">
              {t("signs.credit.source")}
            </a>
            {")"}
          </>
        )}
      </>,
    );
  }
  return (
    <div className="flex flex-col gap-3">
      {others.length > 0 && (
        <ul className="flex flex-wrap gap-3">
          {others.map((image) => (
            <li key={image.path}>
              <img
                src={signImageUrl(image.path)}
                alt={signImageAlt(lang, sign, image.value)}
                width={64}
                height={64}
                loading="lazy"
                className="size-16 object-contain"
              />
            </li>
          ))}
        </ul>
      )}
      <ul className="text-xs text-muted">
        {[...credits].map(([key, credit]) => (
          <li key={key}>{credit}</li>
        ))}
      </ul>
    </div>
  );
}

function LawSection({ sign }: { sign: SignDetail }) {
  const { t } = useTranslation();
  if (sign.lawReferences.length === 0) return null;
  return (
    <section aria-labelledby="law" className="flex flex-col gap-4 border-t border-line pt-5">
      <h2 id="law" className="font-display text-xl font-extrabold">
        {t("signs.law")}
      </h2>
      {ROLES.map((role) => {
        const links = sign.lawReferences.filter((r) => r.role === role).map((r) => r.link);
        if (links.length === 0) return null;
        return (
          <div key={role} className="flex flex-col gap-2">
            <h3 className="text-sm font-bold tracking-[0.08em] text-muted uppercase">
              {t(`signs.role.${role}`)}
            </h3>
            <LawLinkList links={links} />
          </div>
        );
      })}
    </section>
  );
}
