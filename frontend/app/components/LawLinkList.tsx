import { Link } from "react-router";

import type { LawLink } from "~/lib/api-types";

const LINK_CLASS = "font-medium text-sign-blue underline underline-offset-4";

/**
 * Links to the official text (FR or NL), each with its act underneath. With ``to``, the
 * links open that page of our own site instead, such as the lesson section that explains
 * the provision (8f).
 */
export function LawLinkList({ links, to }: { links: readonly LawLink[]; to?: string }) {
  return (
    <ul className="flex flex-col gap-2">
      {links.map((link) => {
        const label = link.heading ? `${link.article} – ${link.heading}` : link.article;
        return (
          <li key={link.key} className="flex flex-col">
            {to ? (
              <Link to={to} className={LINK_CLASS}>
                {label}
              </Link>
            ) : (
              <a
                href={link.url}
                target="_blank"
                rel="noreferrer"
                hrefLang={link.urlLang}
                className={LINK_CLASS}
              >
                {label}
              </a>
            )}
            <span className="text-sm text-muted">{link.act}</span>
          </li>
        );
      })}
    </ul>
  );
}
