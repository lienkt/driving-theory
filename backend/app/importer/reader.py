"""Read content/ into a validated tree (ADR-002). Never touches the database.

Layout::

    content/
      law-references.yaml          list of law references
      signs/                       road signs (not imported yet: open question 4)
      <chapter>/                   folder name = chapter slug
        _chapter.yaml              position, title, description, lessons (sidebar order)
        <lesson>.<lang>.md         front matter: title, meta_description; body: Markdown
        questions.yaml             chapter quiz, in display order (optional)

A missing ``<lesson>.fr.md`` or a missing ``fr`` text in a question means "not
translated yet": the site then shows English with a notice. English is required.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import frontmatter
import yaml
from pydantic import TypeAdapter, ValidationError

from app.importer.errors import ContentError, ContentValidationError, from_validation_error
from app.importer.schemas import (
    ChapterFile,
    LawReferenceEntry,
    LessonPage,
    QuestionEntry,
)
from app.importer.validate import check_references
from app.models.chapter import SLUG_PATTERN
from app.models.enums import Language, Region

LAW_REFERENCES_FILE = "law-references.yaml"
CHAPTER_FILE = "_chapter.yaml"
QUESTIONS_FILE = "questions.yaml"
IGNORED_ROOT_ENTRIES = frozenset({"signs", "README.md"})
LESSON_FILE = re.compile(r"^(?P<slug>[^.]+)\.(?P<lang>[a-z]+)\.md$")

_law_references = TypeAdapter(list[LawReferenceEntry])
_questions = TypeAdapter(list[QuestionEntry])


@dataclass(frozen=True)
class LessonContent:
    slug: str
    position: int
    regions: list[Region]
    law_refs: list[str]
    pages: dict[Language, LessonPage]


@dataclass(frozen=True)
class ChapterContent:
    slug: str
    position: int
    title: dict[Language, str]
    description: dict[Language, str]
    lessons: list[LessonContent]
    questions: list[QuestionEntry]


@dataclass(frozen=True)
class ContentTree:
    law_references: list[LawReferenceEntry]
    chapters: list[ChapterContent]


def load_content(root: Path) -> ContentTree:
    """Read and check everything. Raises ContentValidationError listing every problem."""
    reader = _Reader(root)
    tree = reader.read()
    # Cross-file checks only make sense once every file parsed; otherwise one broken
    # file would cause a cascade of follow-up errors.
    errors = reader.errors or check_references(tree)
    if errors:
        raise ContentValidationError(errors)
    return tree


class _Reader:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.errors: list[ContentError] = []

    def error(self, path: Path, message: str) -> None:
        self.errors.append(ContentError(self._relative(path), message))

    def read(self) -> ContentTree:
        if not self.root.is_dir():
            self.error(self.root, "content folder not found")
            return ContentTree([], [])

        law_references: list[LawReferenceEntry] = []
        chapters: list[ChapterContent] = []
        for entry in sorted(self.root.iterdir()):
            if entry.name.startswith(".") or entry.name in IGNORED_ROOT_ENTRIES:
                continue
            if entry.name == LAW_REFERENCES_FILE:
                law_references = self._parse(entry, _law_references) or []
            elif entry.is_dir():
                chapter = self._read_chapter(entry)
                if chapter is not None:
                    chapters.append(chapter)
            else:
                self.error(entry, "unexpected file (expected law-references.yaml or folders)")

        if not (self.root / LAW_REFERENCES_FILE).exists():
            self.error(self.root / LAW_REFERENCES_FILE, "file is missing")
        return ContentTree(law_references, sorted(chapters, key=lambda c: c.position))

    def _read_chapter(self, folder: Path) -> ChapterContent | None:
        if not re.fullmatch(SLUG_PATTERN, folder.name):
            self.error(folder, "folder name must be a lowercase kebab-case chapter slug")
            return None
        chapter_path = folder / CHAPTER_FILE
        if not chapter_path.exists():
            self.error(chapter_path, "file is missing")
            return None

        chapter = self._parse(chapter_path, TypeAdapter(ChapterFile))
        pages = self._read_lesson_pages(folder)
        questions_path = folder / QUESTIONS_FILE
        questions = self._parse(questions_path, _questions) if questions_path.exists() else []
        if chapter is None:
            return None

        lessons = []
        listed = {lesson.slug for lesson in chapter.lessons}
        for position, entry in enumerate(chapter.lessons, start=1):
            lesson_pages = pages.get(entry.slug, {})
            if Language.EN not in lesson_pages:
                self.error(folder / f"{entry.slug}.en.md", "file is missing (English is required)")
            lessons.append(
                LessonContent(entry.slug, position, entry.regions, entry.law_refs, lesson_pages)
            )
        for slug in sorted(pages.keys() - listed):
            self.error(folder / f"{slug}.en.md", f'lesson "{slug}" is not listed in {CHAPTER_FILE}')

        return ChapterContent(
            slug=folder.name,
            position=chapter.position,
            title=chapter.title,
            description=chapter.description,
            lessons=lessons,
            questions=questions or [],
        )

    def _read_lesson_pages(self, folder: Path) -> dict[str, dict[Language, LessonPage]]:
        pages: dict[str, dict[Language, LessonPage]] = {}
        for path in sorted(folder.iterdir()):
            if path.name.startswith(".") or path.name in (CHAPTER_FILE, QUESTIONS_FILE):
                continue
            match = LESSON_FILE.match(path.name)
            languages = {language.value for language in Language}
            if match is None or match["lang"] not in languages:
                self.error(path, "unexpected file (expected <lesson>.<en|fr|nl>.md)")
                continue
            page = self._parse_lesson_page(path)
            if page is not None:
                pages.setdefault(match["slug"], {})[Language(match["lang"])] = page
        return pages

    def _parse_lesson_page(self, path: Path) -> LessonPage | None:
        try:
            post = frontmatter.loads(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            self.error(path, f"front matter is not valid YAML: {_yaml_problem(error)}")
            return None
        try:
            return LessonPage.model_validate({**post.metadata, "body_md": post.content})
        except ValidationError as error:
            self.errors.extend(from_validation_error(self._relative(path), error))
            return None

    def _parse[T](self, path: Path, adapter: TypeAdapter[T]) -> T | None:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            self.error(path, f"not valid YAML: {_yaml_problem(error)}")
            return None
        try:
            return adapter.validate_python([] if data is None else data)
        except ValidationError as error:
            self.errors.extend(from_validation_error(self._relative(path), error))
            return None

    def _relative(self, path: Path) -> str:
        try:
            return path.relative_to(self.root).as_posix() or "."
        except ValueError:
            return path.as_posix()


def _yaml_problem(error: yaml.YAMLError) -> str:
    mark = getattr(error, "problem_mark", None)
    problem = getattr(error, "problem", None) or str(error)
    return f"line {mark.line + 1}: {problem}" if mark is not None else problem
