import { markdownBlocks } from "~/lib/markdown";

const HEADING_CLASS = {
  2: "font-display text-2xl leading-tight font-extrabold text-ink",
  3: "font-display text-xl leading-tight font-extrabold text-ink",
  4: "font-display text-lg leading-tight font-bold text-ink",
} as const;

/**
 * The small Markdown subset lessons and sign meanings use: paragraphs, "##" to "####"
 * headings and **bold**. Text only, never raw HTML. Headings get ids (lib/markdown.ts),
 * so the sidebar and the outline can link to them.
 */
export function MarkdownBody({ markdown }: { markdown: string }) {
  return (
    <div className="flex flex-col gap-4 text-base leading-7 text-ink-soft">
      {markdownBlocks(markdown).map((block, index) => {
        if (block.kind === "paragraph") return <p key={index}>{renderInline(block.text)}</p>;
        const { id, text, level } = block.heading;
        const Tag = `h${String(level)}` as "h2" | "h3" | "h4";
        return (
          <Tag key={index} id={id} className={`scroll-mt-28 ${HEADING_CLASS[level]}`}>
            {text}
          </Tag>
        );
      })}
    </div>
  );
}

function renderInline(text: string) {
  return text
    .split(/(\*\*[^*]+\*\*)/g)
    .map((part, index) =>
      part.startsWith("**") && part.endsWith("**") ? (
        <strong key={index}>{part.slice(2, -2)}</strong>
      ) : (
        part
      ),
    );
}
