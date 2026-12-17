import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useRouteLoaderData } from "react-router";

import { FallbackNotice } from "~/components/FallbackNotice";
import { LawLinkList } from "~/components/LawLinkList";
import { MarkdownBody } from "~/components/MarkdownBody";
import { neighbours } from "~/features/signs/neighbours";
import { PrevNextNav } from "~/features/signs/PrevNextNav";
import { SignDialog } from "~/features/signs/SignDialog";
import { PanelRules, SignLink, SignPicture } from "~/features/signs/SignParts";
import { getI18n } from "~/i18n";
import type { Language } from "~/i18n/languages";
import type { SignDetail, SignRef } from "~/lib/api-types";
import { createApiClient } from "~/lib/api";
import { pageTitle, requireLanguage, revalidateOnLanguageChange, unwrap } from "~/lib/loaders";
import { sectionAnchor } from "~/lib/markdown";
import { lessonPath, signCategoryPath, signImageUrl, signPath, signsPath } from "~/lib/paths";
import { seoLinks } from "~/lib/seo";
import { SITE_URL } from "~/lib/site-url";

import type { Route } from "./+types/sign";
import type { loader as categoryLoader } from "./sign-category";

/** The category page this popup opens over (its route id is its file). */
export const CATEGORY_ROUTE_ID = "routes/sign-category";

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

/**
 * /{lang}/signs/{category}/{sign}: one sign, its law text and the signs it relates to, as a
 * popup over its category page, with links (and ← →) to the previous and next sign there.
 */
export default function SignPage({ loaderData }: Route.ComponentProps) {
  const { t } = useTranslation();
  const { lang, sign } = loaderData;
  const relations = RELATIONS.filter((key) => sign[key].length > 0);
  const siblings = useRouteLoaderData<typeof categoryLoader>(CATEGORY_ROUTE_ID)?.category.signs;
  const { previous, next, index } = neighbours(siblings ?? [], sign.slug);
  const pathOf = (other: SignRef | undefined) =>
    other && signPath(lang, other.categorySlug, other.slug);
  const pager = siblings && index >= 0 && (
    <PrevNextNav
      label={t("signs.pager.signs")}
      previousLabel={t("signs.pager.previousSign")}
      nextLabel={t("signs.pager.nextSign")}
      previousTo={pathOf(previous)}
      nextTo={pathOf(next)}
      position={t("signs.pager.position", { index: index + 1, total: siblings.length })}
      preventScrollReset
    />
  );

  return (
    <SignDialog
      labelledBy="sign-title"
      closeTo={signCategoryPath(lang, sign.category.slug)}
      closeLabel={t("signs.pager.close")}
      previousTo={pathOf(previous)}
      nextTo={pathOf(next)}
      resetKey={sign.slug}
      swipeHint={t("signs.pager.swipeHint")}
    >
      <article className="flex flex-col gap-6 px-5 py-7 sm:px-10 sm:py-10">
        <FallbackNotice lang={lang} contentLang={sign.contentLang} />
        <nav className="flex flex-wrap items-center gap-x-2 pr-12 text-sm">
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
        {/* The sign's code on the left, the previous/next arrows on the right. */}
        <div className="flex items-center justify-between gap-4">
          <p className="font-display text-3xl leading-tight font-black tracking-tight text-ink sm:text-4xl">
            {sign.code}
          </p>
          {pager}
        </div>
        <header className="flex items-center gap-4 sm:gap-5">
          <SignPicture
            code={sign.code}
            imagePath={sign.images[0]?.path}
            alt={signImageAlt(lang, sign, sign.images[0]?.value)}
            large
          />
          <div className="min-w-0">
            <h1
              id="sign-title"
              className="font-display text-xl leading-snug font-bold tracking-tight sm:text-2xl"
            >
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

        <LawSection lang={lang} sign={sign} />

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
          <section
            aria-labelledby="panels"
            className="flex flex-col gap-3 border-t border-line pt-5"
          >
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
    </SignDialog>
  );
}

function signImageAlt(lang: Language, sign: SignDetail, value?: string | null): string {
  const heading = sign.name ? `${sign.code} – ${sign.name}` : signHeading(lang, sign);
  return value ? getI18n(lang).t("signs.variant", { sign: heading, value }) : heading;
}

/**
 * Further images (other values), then credits for images from elsewhere (their licences ask
 * for one). Our own drawings get no credit line; their source and licence stay in the YAML (D7).
 */
function ImageSection({ lang, sign }: { lang: Language; sign: SignDetail }) {
  const { t } = useTranslation();
  if (sign.images.length === 0) return null;
  const others = sign.images.slice(1);
  const credits = new Map<string, ReactNode>();
  for (const image of sign.images) {
    if (image.source === "own") continue;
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
  if (others.length === 0 && credits.size === 0) return null;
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
      {credits.size > 0 && (
        <ul className="text-xs text-muted">
          {[...credits].map(([key, credit]) => (
            <li key={key}>{credit}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Where our lesson explains the sign's category: its page, at the article's section (8f). */
function lessonSectionPath(lang: Language, sign: SignDetail): string | undefined {
  const lesson = sign.lesson;
  if (!lesson) return undefined;
  const page = lessonPath(lang, lesson.chapterSlug, lesson.lessonSlug);
  return lesson.section ? `${page}#${sectionAnchor(lesson.section)}` : page;
}

/**
 * The provisions about the sign. "Defined in" opens our lesson section on the category when
 * there is one; the other provisions link to the official text.
 */
function LawSection({ lang, sign }: { lang: Language; sign: SignDetail }) {
  const { t } = useTranslation();
  if (sign.lawReferences.length === 0) return null;
  const lessonSection = lessonSectionPath(lang, sign);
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
            <LawLinkList links={links} to={role === "defines" ? lessonSection : undefined} />
          </div>
        );
      })}
    </section>
  );
}
