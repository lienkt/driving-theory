import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";

import type { Language } from "~/i18n/languages";
import { signPath } from "~/lib/paths";
import type { SignMention } from "~/lib/sign-mentions";

import type { LessonSign } from "./lesson-signs";
import { SignCode, SignPicture } from "./SignParts";

/**
 * A sign code in a lesson's text ("sign F19"): a tag that opens the sign's popup. A code
 * the catalogue has no matching sign for is dashed: its popup says so.
 */
export function SignMentionButton({
  mention,
  available,
  onOpen,
}: {
  mention: SignMention;
  available: boolean;
  onOpen: (code: string) => void;
}) {
  return (
    <button
      type="button"
      aria-haspopup="dialog"
      onClick={() => {
        onOpen(mention.code);
      }}
      className={`mx-px inline cursor-pointer rounded-md border px-1.5 py-px font-display font-bold whitespace-nowrap transition-colors ${
        available
          ? "border-sign-blue/40 bg-sign-blue-tint text-sign-blue hover:border-sign-blue hover:bg-white"
          : "border-dashed border-line-strong bg-chip text-ink-soft hover:border-ink-soft"
      }`}
    >
      {mention.text}
    </button>
  );
}

/**
 * The popup a sign code in a lesson opens, over the lesson: the address and the page stay
 * as they are. Esc, ✕ or a click outside closes it; focus goes back to the code.
 */
export function SignMentionDialog({
  lang,
  code,
  sign,
  onClose,
}: {
  lang: Language;
  /** The lesson's code of the sign shown; null when closed. */
  code: string | null;
  sign: LessonSign | undefined;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (code && !element.open) element.showModal();
    if (!code && element.open) element.close();
  }, [code]);

  const close = () => dialog.current?.close();

  return (
    <dialog
      ref={dialog}
      aria-labelledby="sign-mention-title"
      onClose={onClose}
      onClick={(event) => {
        // A click on the dialog itself (not its content) is a click on the backdrop.
        if (event.target === event.currentTarget) close();
      }}
      className="fixed inset-0 z-50 m-auto h-fit max-h-[calc(100dvh-1.5rem)] w-[min(32rem,calc(100vw-1.5rem))] max-w-none overflow-y-auto overscroll-contain rounded-2xl bg-white p-0 text-ink shadow-2xl backdrop:bg-asphalt/60"
    >
      {code && (
        <div className="relative flex flex-col gap-5 px-6 py-7 sm:px-8">
          <button
            type="button"
            aria-label={t("signs.pager.close")}
            onClick={close}
            className="absolute top-3 right-3 flex size-11 cursor-pointer items-center justify-center rounded-lg bg-chip text-ink hover:bg-line"
          >
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
              <path
                d="M4 4l10 10M14 4L4 14"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>
          </button>
          {sign ? (
            <>
              <header className="flex items-center gap-4 pr-12 sm:gap-5">
                <SignPicture
                  code={sign.code}
                  imagePath={sign.imagePath}
                  alt={sign.name ? "" : t("signs.signTitle", { code: sign.code })}
                  large
                />
                <div className="flex min-w-0 flex-col gap-1">
                  <p className="font-display text-3xl leading-tight font-black tracking-tight">
                    {sign.code}
                  </p>
                  <h2
                    id="sign-mention-title"
                    className={`font-display text-xl leading-snug font-bold ${sign.name ? "" : "text-muted"}`}
                  >
                    {sign.name ?? t("signs.unnamed")}
                  </h2>
                  <p className="text-sm text-muted">{sign.categoryName}</p>
                </div>
              </header>
              <p className="rounded-xl bg-sign-blue-tint px-4 py-3 text-sm leading-6 text-ink">
                {t("signs.mention.newCode")}
              </p>
              <Link
                to={signPath(lang, sign.categorySlug, sign.slug)}
                className="w-fit font-medium text-sign-blue underline underline-offset-4"
              >
                {t("signs.mention.openPage")}
              </Link>
            </>
          ) : (
            <>
              <header className="flex items-center gap-4 pr-12">
                <SignCode code={code} large />
                <h2 id="sign-mention-title" className="font-display text-xl leading-snug font-bold">
                  {t("signs.signTitle", { code })}
                </h2>
              </header>
              <p className="rounded-xl border-[1.5px] border-dashed border-line-strong px-4 py-3.5 text-muted">
                {t("signs.mention.unavailable")}
              </p>
            </>
          )}
        </div>
      )}
    </dialog>
  );
}
