import type { MarkdownHeading } from "~/lib/markdown";

interface LessonOutlineProps {
  headings: readonly MarkdownHeading[];
  label: string;
}

/**
 * The lesson's sections at the top of the page, on small screens only: on wide screens
 * the sidebar shows them and follows the reader (features/navigation/Sidebar.tsx).
 */
export function LessonOutline({ headings, label }: LessonOutlineProps) {
  if (headings.length === 0) return null;

  return (
    <nav
      aria-label={label}
      className="rounded-xl border border-line bg-ground px-4 py-3 sm:px-5 lg:hidden"
    >
      <details open>
        <summary className="cursor-pointer font-display font-extrabold text-ink marker:text-sign-blue">
          {label}
        </summary>
        <ol className="mt-3 flex flex-col gap-1 border-l-2 border-sign-blue/20 pl-3 text-sm leading-6">
          {headings.map((heading) => (
            <li
              key={heading.id}
              className={heading.level === 2 ? "" : heading.level === 3 ? "pl-4" : "pl-8"}
            >
              <a
                href={`#${heading.id}`}
                className="text-ink-soft underline decoration-sign-blue/30 underline-offset-4 hover:text-sign-blue"
              >
                {heading.text}
              </a>
            </li>
          ))}
        </ol>
      </details>
    </nav>
  );
}
