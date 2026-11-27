#!/usr/bin/env python3
"""Save the statutory chapters from the Belgian Code of the Public Road page.

This extracts chapter/article text only. It intentionally does not copy navigation,
editorial explanations, images, or the site's explanatory reports. Output is research
material, not app lesson content, and is written outside ``content/`` by default.
"""

from __future__ import annotations

import argparse
import re
import unicodedata
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

DEFAULT_URL = "https://www.trafficrules.be/en/regelgeving/2024005817~0mocswfbry"
DEFAULT_OUTPUT = Path("research/road-code-2024005817")
CHAPTER = re.compile(
    r"^(?:chapter|chapitre|hoofdstuk|kapitel)\s+([0-9ivxlcdm]+)\b[\s:–-]*(.*)$",
    re.IGNORECASE,
)
ARTICLE = re.compile(
    r"^(?:article|art\.?|artikel)\s+([0-9]+(?:\s*(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies|undecies))?(?:/[0-9]+)?)\b[\s:–.-]*(.*)$",
    re.IGNORECASE,
)
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd"}
SKIP_TAGS = {"script", "style", "nav", "header", "footer", "form", "button", "svg"}


class Blocks(HTMLParser):
    """Collect readable text from semantic blocks while skipping site chrome."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.block_depth = 0
        self.buffer: list[str] = []
        self.blocks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in SKIP_TAGS:
            self.skip_depth += 1
        if self.skip_depth == 0 and tag in BLOCK_TAGS:
            if self.block_depth == 0:
                self.buffer = []
            self.block_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCK_TAGS and self.skip_depth == 0 and self.block_depth:
            self.block_depth -= 1
            if self.block_depth == 0:
                text = clean(" ".join(self.buffer))
                if text:
                    self.blocks.append(text)
                self.buffer = []
        if tag in SKIP_TAGS and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0 and self.block_depth:
            self.buffer.append(data)


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-") or "chapter"


def fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": "DrivingTheoryBelgium research scraper/1.0"})
    with urlopen(request, timeout=30) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def extract_chapters(html: str) -> list[tuple[str, list[str]]]:
    parser = Blocks()
    parser.feed(html)
    chapters: list[tuple[str, list[str]]] = []
    current_title: str | None = None
    current_lines: list[str] = []
    in_article = False

    for block in parser.blocks:
        chapter_match = CHAPTER.match(block)
        if chapter_match:
            if current_title and current_lines:
                chapters.append((current_title, current_lines))
            number, title = chapter_match.groups()
            current_title = f"Chapter {number} - {title}".strip(" -")
            current_lines = [f"# {current_title}"]
            in_article = False
            continue

        if current_title is None:
            continue

        article_match = ARTICLE.match(block)
        if article_match:
            number, title = article_match.groups()
            label = f"Article {number}" + (f" - {title}" if title else "")
            current_lines.extend(["", f"## {label}"])
            in_article = True
            continue

        # Keep only the law's article bodies; ignore section summaries and commentary.
        if in_article:
            current_lines.append(block)

    if current_title and current_lines:
        chapters.append((current_title, current_lines))
    return chapters


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--url", default=DEFAULT_URL, help="Page containing the statute text")
    cli.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = cli.parse_args()

    html = fetch(args.url)
    chapters = extract_chapters(html)
    if not chapters:
        raise SystemExit(
            "No statutory chapters found. The page may have changed or may require JavaScript."
        )

    retrieved = datetime.now(UTC).replace(microsecond=0).isoformat()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for index, (title, lines) in enumerate(chapters, start=1):
        filename = f"{index:02d}-{slugify(title)}.md"
        body = "\n".join(lines).strip()
        document = (
            "---\n"
            'act: "Royal Decree of 3 June 2024 on the Code of the Public Road"\n'
            f"source: {args.url}\n"
            f"retrieved_at: {retrieved}\n"
            'note: "Statutory text extraction for research; not app lesson content."\n'
            "---\n\n"
            f"Source: [{args.url}]({args.url})\n\n"
            f"Retrieved: {retrieved}\n\n"
            f"{body}\n"
        )
        (args.output_dir / filename).write_text(document, encoding="utf-8")
        print(f"Saved {args.output_dir / filename}")

    print(f"Extracted {len(chapters)} chapters into {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
