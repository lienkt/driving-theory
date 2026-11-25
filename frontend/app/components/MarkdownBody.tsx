/**
 * The small Markdown subset lessons and sign meanings use: paragraphs, "## " headings and
 * **bold**. Text only, never raw HTML.
 */
export function MarkdownBody({ markdown }: { markdown: string }) {
  return (
    <div className="flex flex-col gap-4 text-base leading-7 text-ink-soft">
      {markdown.split(/\n\s*\n/).map((block, index) => {
        const heading = /^##\s+(.+)$/.exec(block);
        if (heading) {
          return (
            <h2 key={index} className="font-display text-2xl leading-tight font-extrabold text-ink">
              {heading[1]}
            </h2>
          );
        }
        return <p key={index}>{renderInline(block.replaceAll("\n", " "))}</p>;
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
