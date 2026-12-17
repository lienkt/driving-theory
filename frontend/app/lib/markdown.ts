/** Headings of a lesson ("##" to "####"), with the ids the page gives them. The sidebar,
 * the in-page outline and the page all use these, so their links always match. */
export interface MarkdownHeading {
  id: string;
  text: string;
  level: 2 | 3 | 4;
}

export type MarkdownBlock =
  { kind: "heading"; heading: MarkdownHeading } | { kind: "paragraph"; text: string; id?: string };

const HEADING = /^(#{2,4})\s+(.+)$/;

/** "Art. 9 — Place …", "Article 11 — Speed limits", "Articles 24–25 — …": the article
 * reference (group 1) and the topic (group 2). */
export const ARTICLE_HEADING =
  /^((?:Art\.|Articles?|Artikelen?)\s+[^\s—]+(?:\s*[–-]\s*[^\s—]+)?)\s+—\s+(.+)$/;

// The article a heading is about, with or without a topic: "Art. 7bis — …" or the bare
// "Art. 7bis" some Dutch lessons use.
const ARTICLE_REFERENCE =
  /^(?:Art\.|Articles?|Artikelen?)\s+([^\s—]+(?:\s*[–-]\s*[^\s—]+)?)(?:\s+—|$)/;

// A paragraph's number in the law text, "2.12.", "(2.15.1.)", "10.1. 1°" or "(10.1.1°":
// its anchor. Single numbers ("2°", "11.") are left out: they repeat too often.
const PARAGRAPH_ANCHOR = /^\(?(\d+(?:\.\d+)+)\.\)?(?:\s|\d+°|$)/;

/** "Toujours pouvoir s'arrêter" -> "toujours-pouvoir-s-arreter". */
export function headingSlug(text: string): string {
  return (
    text
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "") || "section"
  );
}

/** "Art. 16 — Overtaking" and "Art. 16 — Dépassement" -> "art-16": the same in every
 * language, so switching language keeps the reader's place. Null for other headings. */
function articleAnchor(text: string): string | null {
  const reference = ARTICLE_REFERENCE.exec(text)?.[1];
  return reference ? `art-${headingSlug(reference)}` : null;
}

/** The anchor of a lesson section, from its heading text (sign pages link to it). */
export function sectionAnchor(text: string): string {
  return articleAnchor(text) ?? headingSlug(text);
}

/**
 * Markdown blocks (split on blank lines). Headings and numbered paragraphs get ids that
 * are the same in every language: "art-16" for an article, "art-16-2" for the second
 * heading under it (a heading outside any article keeps its text: "adapt"), "2.12" for paragraph 2.12 ("2.12-2" when the text
 * repeats it, as in the regional versions of an article).
 */
export function markdownBlocks(markdown: string): MarkdownBlock[] {
  const used = new Map<string, number>();
  const unique = (base: string) => {
    const count = (used.get(base) ?? 0) + 1;
    used.set(base, count);
    return count === 1 ? base : `${base}-${String(count)}`;
  };
  let article: string | null = null;
  let subHeadings = 0;

  return markdown.split(/\n\s*\n/).map((block): MarkdownBlock => {
    const match = HEADING.exec(block.trim());
    const hashes = match?.[1];
    const raw = match?.[2];
    if (!hashes || !raw) {
      const text = block.replaceAll("\n", " ");
      const number = PARAGRAPH_ANCHOR.exec(text.trim())?.[1];
      return number ? { kind: "paragraph", text, id: unique(number) } : { kind: "paragraph", text };
    }
    const text = raw.trim();
    const anchor = articleAnchor(text);
    if (anchor) {
      article = anchor;
      subHeadings = 0;
    } else {
      subHeadings += 1;
    }
    const id = unique(
      anchor ?? (article ? `${article}-${String(subHeadings)}` : headingSlug(text)),
    );
    return { kind: "heading", heading: { id, text, level: hashes.length as 2 | 3 | 4 } };
  });
}

/** The parts a paragraph's text is rendered in: **bold** apart from the rest. */
export const inlineParts = (text: string) => text.split(/(\*\*[^*]+\*\*)/g);

export function markdownHeadings(markdown: string): MarkdownHeading[] {
  return markdownBlocks(markdown).flatMap((block) =>
    block.kind === "heading" ? [block.heading] : [],
  );
}

/** Ids of everything a reader can be "at": headings and numbered paragraphs, in order. */
export function markdownAnchors(markdown: string): string[] {
  return markdownBlocks(markdown).flatMap((block) =>
    block.kind === "heading" ? [block.heading.id] : block.id ? [block.id] : [],
  );
}
