import type { LawLink } from "~/lib/api-types";

/** Links to the official text (FR or NL), each with its act underneath. */
export function LawLinkList({ links }: { links: readonly LawLink[] }) {
  return (
    <ul className="flex flex-col gap-2">
      {links.map((link) => (
        <li key={link.key} className="flex flex-col">
          <a
            href={link.url}
            target="_blank"
            rel="noreferrer"
            hrefLang={link.urlLang}
            className="font-medium text-sign-blue underline underline-offset-4"
          >
            {link.heading ? `${link.article} – ${link.heading}` : link.article}
          </a>
          <span className="text-sm text-muted">{link.act}</span>
        </li>
      ))}
    </ul>
  );
}
