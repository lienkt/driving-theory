"""Fetch and publish the official French and Dutch Justel text for the 1975 code.

Run manually when checking for amendments:
    python3 scripts/sync_justel_1975.py

The output is a sanitized, script-free HTML snapshot in frontend/public/law/code-1975.
It keeps the official table of contents, article anchors, amendment notes and wording.
"""

from __future__ import annotations

import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "frontend" / "public" / "law" / "code-1975"
OFFICIAL_BASE = "https://www.ejustice.just.fgov.be"
SOURCES = {
    "fr": "https://www.ejustice.just.fgov.be/eli/arrete/1975/12/01/1975120109/justel",
    "nl": (
        "https://www.ejustice.just.fgov.be/cgi_loi/article.pl?language=nl&lg_txt=n"
        "&type=&sort=&numac_search=&cn_search=1975120131&caller=eli"
        "&&view_numac=1975120131fr"
    ),
}
SECTION_IDS = {"list-title-2": "contents", "list-title-3": "law-text"}
ALLOWED_TAGS = {
    "a",
    "b",
    "blockquote",
    "br",
    "em",
    "h1",
    "h2",
    "h3",
    "i",
    "li",
    "ol",
    "p",
    "strong",
    "sub",
    "sup",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}
VOID_TAGS = {"br"}


class OfficialTextParser(HTMLParser):
    """Keep only the official table of contents and consolidated legal wording."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.section: str | None = None
        self.parts: dict[str, list[str]] = {name: [] for name in SECTION_IDS.values()}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if self.section is None and tag == "div":
            target = attributes.get("id")
            if target in SECTION_IDS:
                self.section = SECTION_IDS[target]
                self.depth = 1
                return
        if self.section is None:
            return
        if tag == "div":
            self.depth += 1
        if tag not in ALLOWED_TAGS:
            return
        rendered_attrs: list[str] = []
        if tag == "a":
            name = attributes.get("name") or attributes.get("id")
            href = attributes.get("href")
            if name:
                rendered_attrs.append(f'id="{html.escape(name, quote=True)}"')
            if href:
                target = href if href.startswith("#") else urljoin(OFFICIAL_BASE, href)
                rendered_attrs.append(f'href="{html.escape(target, quote=True)}"')
        if rendered_attrs:
            self.parts[self.section].append(f"<{tag} {' '.join(rendered_attrs)}>")
        else:
            self.parts[self.section].append(f"<{tag}>")
        if tag == "br":
            self.parts[self.section].append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self.section is None:
            return
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.section = None
            return
        if tag in ALLOWED_TAGS and tag not in VOID_TAGS:
            self.parts[self.section].append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.section is not None:
            self.parts[self.section].append(html.escape(data))


def _fetch(language: str, url: str) -> tuple[str, str]:
    request = Request(url, headers={"User-Agent": "DrivingTheoryBelgium/1.0 (official law snapshot)"})
    with urlopen(request, timeout=45) as response:
        raw = response.read()
        charset = response.headers.get_content_charset() or "iso-8859-1"
        source_url = response.geturl()
    document = raw.decode(charset, errors="replace")
    update_match = re.search(
        r"(?:mise à jour au|bijwerking tot)\s*(\d{2}-\d{2}-\d{4})", document, re.I
    )
    consolidated_date = update_match.group(1) if update_match else "not stated"
    parser = OfficialTextParser()
    parser.feed(document)
    contents = "".join(parser.parts["contents"])
    law_text = "".join(parser.parts["law-text"])
    if not law_text or "Art.1" not in law_text:
        raise RuntimeError(f"Could not extract the official law text from the {language} Justel page")
    label = "Français" if language == "fr" else "Nederlands"
    header = (
        f"Texte officiel Justel · Français · Version coordonnée mise à jour le {consolidated_date} · Copie vérifiée le {date.today().isoformat()}"
        if language == "fr"
        else f"Officiële Justel-tekst · Nederlands · Gecoördineerde versie bijgewerkt op {consolidated_date} · Kopie gecontroleerd op {date.today().isoformat()}"
    )
    contents_title = "Table des matières" if language == "fr" else "Inhoudstafel"
    text_title = "Texte officiel" if language == "fr" else "Officiële tekst"
    body = f"""<!doctype html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Code de la route 1975 — {label} — Justel</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, sans-serif; color: #20252b; background: #fff; }}
    body {{ margin: 0; padding: 1rem; line-height: 1.65; overflow-wrap: anywhere; }}
    header {{ position: sticky; top: 0; z-index: 1; padding: .6rem .8rem; border: 1px solid #d4dbe2; border-radius: .65rem; background: #f5f7f9; font-size: .875rem; }}
    main {{ max-width: 76rem; margin: 1rem auto; }}
    #contents {{ padding: 1rem; margin-bottom: 1.5rem; border: 1px solid #d4dbe2; border-radius: .75rem; }}
    #law-text {{ padding: 0 .25rem; }}
    a {{ color: #0758a8; }}
    br {{ display: block; content: ""; margin-top: .2rem; }}
    @media (min-width: 45rem) {{ body {{ padding: 1.5rem; }} }}
  </style>
</head>
<body>
  <header>{header} · <a href="{html.escape(source_url, quote=True)}" target="_blank" rel="noreferrer">{('Source Justel' if language == 'fr' else 'Justel-bron')}</a></header>
  <main>
    <section id="contents"><h1>{contents_title}</h1>{contents}</section>
    <section id="law-text"><h1>{text_title}</h1>{law_text}</section>
  </main>
</body>
</html>
"""
    return body, consolidated_date


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    dates: dict[str, str] = {}
    for language, source in SOURCES.items():
        document, consolidated_date = _fetch(language, source)
        target = OUTPUT / f"official-{language}.html"
        target.write_text(document, encoding="utf-8")
        dates[language] = consolidated_date
        print(f"Wrote {target.relative_to(ROOT)} (Justel consolidated update: {consolidated_date})")
    if len(set(dates.values())) != 1:
        raise RuntimeError(f"Official language snapshots have different update dates: {dates}")


if __name__ == "__main__":
    main()
