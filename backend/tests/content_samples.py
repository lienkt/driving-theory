"""A small, valid content/ tree for importer tests. The text is placeholder test data,
not driving-theory content."""

from pathlib import Path
from typing import Any

import yaml

Files = dict[str, Any]  # relative path -> YAML data, or str for Markdown files


def lesson_page(title: str, body: str = "Placeholder body.") -> str:
    return f"---\ntitle: {title}\nmeta_description: Meta for {title}\n---\n{body}\n"


def question(
    key: str, lesson: str, law_ref: str, languages: tuple[str, ...] = ("en", "fr")
) -> dict[str, Any]:
    def texts(label: str) -> dict[str, str]:
        return {lang: f"{label} {key} ({lang})" for lang in languages}

    return {
        "key": key,
        "lesson": lesson,
        "law_ref": law_ref,
        "prompt": texts("Prompt"),
        "explanation": texts("Explanation"),
        "options": [
            {"key": "a", "correct": True, "text": texts("Option a")},
            {"key": "b", "text": texts("Option b")},
            {"key": "c", "text": texts("Option c")},
        ],
    }


def law(key: str) -> dict[str, Any]:
    return {
        "key": key,
        "act": "Test act",
        "article": "TODO: verify",
        "url_fr": f"https://example.invalid/fr/{key}",
        "url_nl": f"https://example.invalid/nl/{key}",
    }


def sample_files() -> Files:
    return {
        "law-references.yaml": [law("law-a"), law("law-b")],
        "alpha/_chapter.yaml": {
            "position": 1,
            "title": {"en": "Alpha", "fr": "Alpha (fr)", "nl": "Alpha (nl)"},
            "description": {"en": "About alpha"},
            "lessons": [
                {"slug": "first", "law_refs": ["law-a", "law-b"]},
                {"slug": "second", "regions": ["brussels"]},
            ],
        },
        "alpha/first.en.md": lesson_page("First"),
        "alpha/first.fr.md": lesson_page("Premier"),
        "alpha/second.en.md": lesson_page("Second"),
        "alpha/questions.yaml": [
            question("alpha-q1", "first", "law-a"),
            question("alpha-q2", "second", "law-b", languages=("en",)),
        ],
        "beta/_chapter.yaml": {"position": 2, "title": {"en": "Beta"}},
    }


def write_content(root: Path, files: Files) -> Path:
    """Write ``files`` under ``root`` (replacing what was there) and return ``root``."""
    # Like a Git checkout: removed files are gone, and so are folders left empty.
    for existing in sorted(root.rglob("*"), reverse=True):
        if existing.is_file():
            existing.unlink()
        else:
            existing.rmdir()
    for relative, data in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        text = data if isinstance(data, str) else yaml.safe_dump(data, allow_unicode=True)
        path.write_text(text, encoding="utf-8")
    return root
