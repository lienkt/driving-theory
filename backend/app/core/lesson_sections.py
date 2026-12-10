"""Find the section of a lesson that explains one article (8f).

Lessons that follow the law article by article give each one a level-2 heading such as
"## Art. 66 — Danger signs" (FR "## Art. 66 — Signaux de danger"). The importer checks that
the heading exists in every language; the sign API returns it, and the frontend turns it
into the same anchor the lesson page gives it.
"""

import re

_HEADING = re.compile(r"^## +(?P<text>.+?) *$", re.MULTILINE)


def article_section(body_md: str, number: str) -> str | None:
    """The text of the first "## Art. <number> …" heading, or None when there is none."""
    prefix = f"Art. {number}"
    for match in _HEADING.finditer(body_md):
        text = match["text"]
        if text == prefix or text.startswith(f"{prefix} "):
            return text
    return None
