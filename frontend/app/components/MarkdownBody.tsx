import type { ReactNode } from "react";

import { ARTICLE_HEADING, markdownBlocks } from "~/lib/markdown";

// A paragraph's own number in the law text: "9.1.1.", "10.1. 1°", "2°", "a)".
const PARAGRAPH_NUMBER = /^(\(?\d+(?:\.\d+)*\.(?:\s?\d+°)?|\(?\d+°\.?|[a-z]\))\s/;

/**
 * The small Markdown subset lessons and sign meanings use: paragraphs, "##" to "####"
 * headings, "> " notes and **bold**. Text only, never raw HTML. Headings and numbered
 * paragraphs get ids (lib/markdown.ts), so the sidebar, the outline and the address bar
 * can point at them.
 */
export function MarkdownBody({ markdown }: { markdown: string }) {
  return (
    <div className="flex flex-col gap-4 text-base leading-7 text-ink-soft">
      {markdownBlocks(markdown).map((block, index) => {
        if (block.kind === "paragraph") {
          return <Paragraph key={index} text={block.text} id={block.id} />;
        }
        const { id, text, level } = block.heading;
        // The article reference ("Art. 9") becomes a blue tag in front of the heading.
        const article = ARTICLE_HEADING.exec(text);
        if (level === 2) {
          return (
            <h2
              key={index}
              id={id}
              className="mt-4 flex scroll-mt-28 flex-wrap items-center gap-x-3 gap-y-1.5 border-l-4 border-accent pl-3.5 font-display text-2xl leading-tight font-extrabold text-ink"
            >
              <HeadingText text={text} article={article} />
            </h2>
          );
        }
        if (level === 3 && !article) {
          // Sub-parts such as the regional versions of an article: a tag-like heading.
          return (
            <h3
              key={index}
              id={id}
              className="mt-2 w-fit scroll-mt-28 rounded-full bg-sign-blue-tint px-3.5 py-1 font-display text-base font-extrabold text-sign-blue"
            >
              {text}
            </h3>
          );
        }
        const Tag = level === 3 ? "h3" : "h4";
        return (
          <Tag
            key={index}
            id={id}
            className={`mt-2 flex scroll-mt-28 flex-wrap items-center gap-x-2.5 gap-y-1 font-display leading-tight font-extrabold text-ink ${
              level === 3 ? "text-xl" : "text-lg"
            }`}
          >
            <HeadingText text={text} article={article} />
          </Tag>
        );
      })}
    </div>
  );
}

function HeadingText({ text, article }: { text: string; article: RegExpExecArray | null }) {
  if (!article?.[1] || !article[2]) return <>{text}</>;
  return (
    <>
      <span className="rounded-lg bg-sign-blue px-2.5 py-0.5 text-[0.8em] font-extrabold text-white">
        {article[1]}
      </span>{" "}
      <span>{article[2]}</span>
    </>
  );
}

function Paragraph({ text, id }: { text: string; id?: string | undefined }) {
  if (text.startsWith(">")) {
    // A note ("> **All three regions:** …"): an orange-edged box.
    const note = text.replace(/^>\s?/, "").replaceAll(/\s>\s?/g, " ");
    return (
      <aside className="rounded-xl border-l-4 border-accent bg-accent-tint px-4 py-3 text-ink">
        {renderInline(note)}
      </aside>
    );
  }
  const number = PARAGRAPH_NUMBER.exec(text);
  // Numbered paragraphs leave room for the sticky header when the address points at them.
  const anchor = id ? { id, className: "scroll-mt-28" } : {};
  if (!number?.[1]) return <p {...anchor}>{renderInline(text)}</p>;
  return (
    <p {...anchor}>
      <span className="font-display font-extrabold text-sign-blue">{number[1]}</span>
      {renderInline(text.slice(number[1].length))}
    </p>
  );
}

function renderInline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, index) =>
    part.startsWith("**") && part.endsWith("**") ? (
      <strong key={index} className="text-ink">
        {part.slice(2, -2)}
      </strong>
    ) : (
      part
    ),
  );
}
