import type { Language } from "~/i18n/languages";
import type { createApiClient } from "~/lib/api";
import { unwrap } from "~/lib/loaders";
import { inlineParts, markdownBlocks } from "~/lib/markdown";
import { findSignMentions } from "~/lib/sign-mentions";

import { LESSON_SIGN_CODES } from "./lesson-sign-codes";

/** What the popup over a lesson shows of a sign the lesson mentions. */
export interface LessonSign {
  /** The catalogue's (2024) code. */
  code: string;
  name: string | null;
  imagePath: string | null;
  slug: string;
  categorySlug: string;
  categoryName: string;
}

/** Signs keyed by the code as the lesson writes it, without spaces ("F19"). */
export type LessonSigns = Record<string, LessonSign>;

/** Every sign code the lesson's paragraphs mention, as MarkdownBody finds them. */
export function mentionedSignCodes(markdown: string): Set<string> {
  const codes = new Set<string>();
  for (const block of markdownBlocks(markdown)) {
    if (block.kind !== "paragraph") continue;
    for (const part of inlineParts(block.text)) {
      const plain = part.startsWith("**") && part.endsWith("**") ? part.slice(2, -2) : part;
      for (const mention of findSignMentions(plain)) codes.add(mention.code);
    }
  }
  return codes;
}

/**
 * The catalogue signs behind the lesson's sign codes (lesson-sign-codes.ts), from the
 * catalogue and the categories they are in: pre-rendered into the lesson page, so the
 * popup needs no request. A code without a sign is left out: it shows "not available".
 */
export async function loadLessonSigns(
  api: ReturnType<typeof createApiClient>,
  lang: Language,
  markdown: string,
): Promise<LessonSigns> {
  const wanted = new Map<string, string>(); // lesson code -> catalogue code
  for (const code of mentionedSignCodes(markdown)) {
    const catalogueCode = LESSON_SIGN_CODES.get(code);
    if (catalogueCode) wanted.set(code, catalogueCode);
  }
  if (wanted.size === 0) return {};

  const catalogue = unwrap(
    await api.GET("/api/v1/signs", { params: { query: { lang } } }),
    "GET /api/v1/signs",
  );
  // A sign's category is the one whose code is the sign's letter ("F19" -> "F").
  const letters = new Set([...wanted.values()].map((code) => code.charAt(0)));
  const categories = await Promise.all(
    catalogue.categories
      .filter((category) => letters.has(category.code))
      .map(async (category) =>
        unwrap(
          await api.GET("/api/v1/signs/{category}", {
            params: { path: { category: category.slug }, query: { lang } },
          }),
          `GET /api/v1/signs/${category.slug}`,
        ),
      ),
  );
  const byCode = new Map(
    categories.flatMap((category) =>
      category.signs.map((sign): [string, LessonSign] => [
        sign.code,
        {
          code: sign.code,
          name: sign.name,
          imagePath: sign.imagePath ?? null,
          slug: sign.slug,
          categorySlug: sign.categorySlug,
          categoryName: category.name,
        },
      ]),
    ),
  );
  const signs: LessonSigns = {};
  for (const [lessonCode, catalogueCode] of wanted) {
    const sign = byCode.get(catalogueCode);
    if (sign) signs[lessonCode] = sign;
  }
  return signs;
}
