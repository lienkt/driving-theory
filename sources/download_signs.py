"""Download sign illustrations embedded in the Trafficrules legislation page.

Run from the repository root with:
    python3 sources/download_signs.py

The script selects table rows containing an image under /media/image/orig/,
uses the row's first cell as the sign code, and writes grouped image paths to
sources/signs.json.
"""

from __future__ import annotations

import json
import re
import urllib.request
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse


PAGE_URL = "https://www.trafficrules.be/en/regelgeving/2024005817~0mocswfbry"
BASE_URL = "https://www.trafficrules.be"
SOURCE_MARKER = "/media/image/orig/"
OUTPUT_DIR = Path(__file__).parent / "sign_images"
JSON_PATH = Path(__file__).parent.parent / "signs.json"


class SignTableParser(HTMLParser):
    """Collect first-cell labels and original image URLs from table rows."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[tuple[str, list[str]]] = []
        self.in_row = False
        self.in_cell = False
        self.cells: list[str] = []
        self.cell_text: list[str] = []
        self.image_urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "tr":
            self.in_row = True
            self.cells = []
            self.image_urls = []
        elif tag in {"td", "th"} and self.in_row:
            self.in_cell = True
            self.cell_text = []
        elif tag == "img" and self.in_row:
            src = attributes.get("src", "")
            if SOURCE_MARKER in src:
                self.image_urls.append(urljoin(BASE_URL, src))

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self.in_row and self.in_cell:
            self.cells.append(" ".join("".join(self.cell_text).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.cells and self.image_urls:
                self.rows.append((self.cells[0], self.image_urls.copy()))
            self.in_row = False
            self.in_cell = False

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell_text.append(data)


def safe_code(value: str) -> str:
    """Turn a table label into a filesystem-safe sign code."""
    code = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    if not code:
        raise ValueError("A sign table row had an empty first column")
    return code


def download(url: str, destination: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "driving-theory-sign-catalog/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    if not payload:
        raise ValueError(f"Downloaded an empty image: {url}")
    destination.write_bytes(payload)


def main() -> None:
    request = urllib.request.Request(PAGE_URL, headers={"User-Agent": "driving-theory-sign-catalog/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8")

    parser = SignTableParser()
    parser.feed(html)
    if not parser.rows:
        raise RuntimeError("No sign rows with /media/image/orig/ images were found")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    grouped: dict[str, list[str]] = defaultdict(list)
    used_paths: set[str] = set()

    for label, urls in parser.rows:
        if not label.strip():
            continue
        code = safe_code(label)
        group_match = re.match(r"[A-Za-z]+", code)
        if not group_match:
            continue
        group = group_match.group(0).upper()

        for index, url in enumerate(urls, start=1):
            suffix = Path(urlparse(url).path).suffix.lower() or ".png"
            filename = f"{code}{suffix}" if index == 1 else f"{code}_{index}{suffix}"
            relative_path = f"sources/sign_images/{filename}"
            if relative_path in used_paths:
                filename = f"{code}_{len(used_paths) + 1}{suffix}"
                relative_path = f"sources/sign_images/{filename}"
            destination = OUTPUT_DIR / filename
            if not destination.exists():
                download(url, destination)
            grouped[group].append(relative_path)
            used_paths.add(relative_path)

    ordered = {group: sorted(set(paths)) for group, paths in sorted(grouped.items())}
    JSON_PATH.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Downloaded/indexed {sum(map(len, ordered.values()))} images in {len(ordered)} groups.")
    print(f"Images: {OUTPUT_DIR}")
    print(f"Index: {JSON_PATH}")


if __name__ == "__main__":
    main()
