/** Headings of a lesson ("##" to "####"), with the ids the page gives them. The sidebar,
 * the in-page outline and the page all use these, so their links always match. */
export interface MarkdownHeading {
  id: string;
  text: string;
  level: 2 | 3 | 4;
}

export type MarkdownBlock =
  { kind: "heading"; heading: MarkdownHeading } | { kind: "paragraph"; text: string };

const HEADING = /^(#{2,4})\s+(.+)$/;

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

/** Markdown blocks (split on blank lines); each heading gets a unique id. */
export function markdownBlocks(markdown: string): MarkdownBlock[] {
  const used = new Map<string, number>();
  return markdown.split(/\n\s*\n/).map((block): MarkdownBlock => {
    const match = HEADING.exec(block.trim());
    const hashes = match?.[1];
    const raw = match?.[2];
    if (!hashes || !raw) return { kind: "paragraph", text: block.replaceAll("\n", " ") };
    const text = raw.trim();
    const base = headingSlug(text);
    const count = (used.get(base) ?? 0) + 1;
    used.set(base, count);
    const id = count === 1 ? base : `${base}-${String(count)}`;
    return { kind: "heading", heading: { id, text, level: hashes.length as 2 | 3 | 4 } };
  });
}

export function markdownHeadings(markdown: string): MarkdownHeading[] {
  return markdownBlocks(markdown).flatMap((block) =>
    block.kind === "heading" ? [block.heading] : [],
  );
}
