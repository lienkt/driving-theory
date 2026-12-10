"""Read content/ into a validated tree (ADR-002, ADR-004). Never touches the database.

Layout::

    content/
      law/<act>/act.yaml          one legal act: identity, dates, titles, URLs
      law/<act>/structure.yaml     its outline: chapters, sections, articles, ... (nested)
      signs/categories.yaml        sign categories, in display order
      signs/lesson-links.yaml      the lesson section that explains each category (optional)
      signs/<act>/<category>.yaml  the act's signs of that category, in the act's order
      <chapter>/                   folder name = chapter slug ("law" and "signs" are taken)
        _chapter.yaml              position, title, description, lessons (sidebar order),
                                   each lesson citing provisions ("code-2024:art-10")
        <lesson>.<lang>.md         front matter: title, meta_description; body: Markdown
        questions.yaml             chapter quiz, in display order (optional)

A missing ``<lesson>.fr.md`` or a missing ``fr`` text in a question means "not
translated yet": the site then shows English with a notice. English is required.

Derived, never written by hand: provision keys ("art-10.p-1"), provision positions
(document order), sign slugs ("z1-c43") and sign positions (category order, then list order).
"""

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import frontmatter
import yaml
from pydantic import TypeAdapter, ValidationError

from app.importer.errors import ContentError, ContentValidationError, from_validation_error
from app.importer.images import MEDIA_TYPES, image_problem
from app.importer.law_schemas import (
    ActFile,
    CategoryLessonEntry,
    ProvisionEntry,
    SignCategoryEntry,
    SignEntry,
    SignImageEntry,
)
from app.importer.schemas import ChapterFile, LessonPage, QuestionEntry
from app.importer.validate import check_law_and_signs, check_references
from app.models.chapter import SLUG_PATTERN
from app.models.enums import Language, ProvisionKind, Region

CHAPTER_FILE = "_chapter.yaml"
QUESTIONS_FILE = "questions.yaml"
LAW_DIR = "law"
SIGNS_DIR = "signs"
ACT_FILE = "act.yaml"
STRUCTURE_FILE = "structure.yaml"
CATEGORIES_FILE = "categories.yaml"
LESSON_LINKS_FILE = "lesson-links.yaml"
IGNORED_ROOT_ENTRIES = frozenset({"README.md"})
LESSON_FILE = re.compile(r"^(?P<slug>[^.]+)\.(?P<lang>[a-z]+)\.md$")

_questions = TypeAdapter(list[QuestionEntry])
_act = TypeAdapter(ActFile)
_structure = TypeAdapter(list[ProvisionEntry])
_categories = TypeAdapter(list[SignCategoryEntry])
_lesson_links = TypeAdapter(list[CategoryLessonEntry])
_signs = TypeAdapter(list[SignEntry])

# Which kind of outline node may sit inside which (None: the top of the outline).
_K = ProvisionKind
ALLOWED_PARENTS: dict[ProvisionKind, frozenset[ProvisionKind | None]] = {
    _K.CHAPTER: frozenset({None}),
    _K.SECTION: frozenset({_K.CHAPTER}),
    _K.ARTICLE: frozenset({None, _K.CHAPTER, _K.SECTION}),
    _K.GROUP: frozenset({_K.ARTICLE}),
    _K.PARAGRAPH: frozenset({_K.ARTICLE, _K.GROUP}),
    _K.POINT: frozenset({_K.ARTICLE, _K.GROUP, _K.PARAGRAPH}),
    _K.LETTER: frozenset({_K.ARTICLE, _K.PARAGRAPH, _K.POINT}),
    _K.ANNEX: frozenset({None}),
}
KEY_PREFIX = {
    _K.CHAPTER: "ch",
    _K.SECTION: "s",
    _K.ARTICLE: "art",
    _K.GROUP: "g",
    _K.PARAGRAPH: "p",
    _K.POINT: "pt",
    _K.LETTER: "l",
    _K.ANNEX: "annex",
}
# Articles, chapters and annexes are numbered across the whole act, so their keys stand
# alone ("art-10"); the others are cited through their parent ("art-10.p-1.pt-3").
STANDALONE_KINDS = frozenset({_K.CHAPTER, _K.ARTICLE, _K.ANNEX})


def provision_key(kind: ProvisionKind, number: str, parent_key: str | None) -> str:
    part = f"{KEY_PREFIX[kind]}-{_key_part(number)}"
    if kind in STANDALONE_KINDS or parent_key is None:
        return part
    return f"{parent_key}.{part}"


def sign_slug(code: str) -> str:
    """The code in URLs: "Z1-C43" -> "z1-c43", "M33-P.2" -> "m33-p-2"."""
    return _key_part(code)


def _key_part(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


@dataclass(frozen=True)
class LessonContent:
    slug: str
    position: int
    regions: list[Region]
    provisions: list[str]  # "<act key>:<provision key>", display order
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
class ProvisionContent:
    key: str
    parent_key: str | None
    position: int  # document order within the act
    kind: ProvisionKind
    number: str
    heading: dict[Language, str]
    verified: bool


@dataclass(frozen=True)
class ActContent:
    key: str
    act: ActFile
    provisions: list[ProvisionContent]


@dataclass(frozen=True)
class ImageContent:
    entry: SignImageEntry
    file_path: str  # relative to content/: "signs/code-2024/C/C43-50.svg"
    media_type: str
    data: bytes
    sha256: str


@dataclass(frozen=True)
class SignContent:
    act_key: str
    category_code: str
    position: int  # within the act: category order, then list order
    slug: str
    entry: SignEntry
    images: list[ImageContent] = field(default_factory=list)


@dataclass(frozen=True)
class ContentTree:
    chapters: list[ChapterContent]
    acts: list[ActContent] = field(default_factory=list)
    sign_categories: list[SignCategoryEntry] = field(default_factory=list)
    signs: list[SignContent] = field(default_factory=list)
    category_lessons: list[CategoryLessonEntry] = field(default_factory=list)


def load_content(root: Path) -> ContentTree:
    """Read and check everything. Raises ContentValidationError listing every problem."""
    reader = _Reader(root)
    tree = reader.read()
    # Cross-file checks only make sense once every file parsed; otherwise one broken
    # file would cause a cascade of follow-up errors.
    errors = reader.errors or [*check_references(tree), *check_law_and_signs(tree)]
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
            return ContentTree([])

        chapters: list[ChapterContent] = []
        acts: list[ActContent] = []
        categories: list[SignCategoryEntry] = []
        signs: list[SignContent] = []
        lesson_links: list[CategoryLessonEntry] = []
        for entry in sorted(self.root.iterdir()):
            if entry.name.startswith(".") or entry.name in IGNORED_ROOT_ENTRIES:
                continue
            if entry.name == LAW_DIR and entry.is_dir():
                acts = self._read_law(entry)
            elif entry.name == SIGNS_DIR and entry.is_dir():
                categories, signs = self._read_signs(entry)
                lesson_links = self._read_lesson_links(entry)
            elif entry.is_dir():
                chapter = self._read_chapter(entry)
                if chapter is not None:
                    chapters.append(chapter)
            else:
                self.error(entry, "unexpected file (expected folders only)")

        return ContentTree(
            sorted(chapters, key=lambda c: c.position),
            acts,
            categories,
            signs,
            lesson_links,
        )

    # --- chapters and lessons -------------------------------------------------------------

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
                LessonContent(entry.slug, position, entry.regions, entry.provisions, lesson_pages)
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

    # --- law (ADR-004) ---------------------------------------------------------------------

    def _read_law(self, folder: Path) -> list[ActContent]:
        acts = []
        for entry in sorted(folder.iterdir()):
            if entry.name.startswith("."):
                continue
            if not entry.is_dir() or not re.fullmatch(SLUG_PATTERN, entry.name):
                self.error(entry, "expected a folder named after the act's key (kebab-case)")
                continue
            act = self._read_act(entry)
            if act is not None:
                acts.append(act)
        return acts

    def _read_act(self, folder: Path) -> ActContent | None:
        for path in sorted(folder.iterdir()):
            if not path.name.startswith(".") and path.name not in (ACT_FILE, STRUCTURE_FILE):
                self.error(path, f"unexpected file (expected {ACT_FILE} or {STRUCTURE_FILE})")
        act_path = folder / ACT_FILE
        if not act_path.exists():
            self.error(act_path, "file is missing")
            return None
        act = self._parse(act_path, _act)
        structure_path = folder / STRUCTURE_FILE
        entries = self._parse(structure_path, _structure) if structure_path.exists() else []
        if act is None or entries is None:
            return None
        return ActContent(folder.name, act, self._flatten(structure_path, entries))

    def _flatten(self, path: Path, entries: Sequence[ProvisionEntry]) -> list[ProvisionContent]:
        """The nested outline as a list in document order, with derived keys."""
        provisions: list[ProvisionContent] = []
        seen: set[str] = set()

        def visit(items: Sequence[ProvisionEntry], parent: ProvisionContent | None) -> None:
            for item in items:
                parent_key = parent.key if parent else None
                key = provision_key(item.kind, item.number, parent_key)
                if (parent.kind if parent else None) not in ALLOWED_PARENTS[item.kind]:
                    place = f"inside {parent_key}" if parent_key else "at the top of the outline"
                    self.error(path, f'"{key}" ({item.kind.value}) cannot be {place}')
                if key in seen:
                    self.error(path, f'"{key}" is listed twice')
                seen.add(key)
                provision = ProvisionContent(
                    key=key,
                    parent_key=parent_key,
                    position=len(provisions) + 1,
                    kind=item.kind,
                    number=item.number,
                    heading=dict(item.heading),
                    verified=item.verified,
                )
                provisions.append(provision)
                visit(item.children, provision)

        visit(entries, None)
        return provisions

    # --- signs (ADR-004) -------------------------------------------------------------------

    def _read_signs(self, folder: Path) -> tuple[list[SignCategoryEntry], list[SignContent]]:
        categories_path = folder / CATEGORIES_FILE
        if not categories_path.exists():
            self.error(categories_path, "file is missing")
            return [], []
        categories = self._parse(categories_path, _categories)
        if categories is None:
            return [], []  # the sign files can't be checked without their categories
        order = {category.code: index for index, category in enumerate(categories)}

        signs: list[SignContent] = []
        for entry in sorted(folder.iterdir()):
            if entry.name.startswith(".") or entry.name in (CATEGORIES_FILE, LESSON_LINKS_FILE):
                continue
            if not entry.is_dir() or not re.fullmatch(SLUG_PATTERN, entry.name):
                self.error(
                    entry,
                    f"expected {CATEGORIES_FILE}, {LESSON_LINKS_FILE} or a folder named after "
                    "an act's key",
                )
                continue
            signs += self._read_act_signs(entry, order)
        return categories, signs

    def _read_lesson_links(self, folder: Path) -> list[CategoryLessonEntry]:
        """The optional lesson-links.yaml: which lesson section explains each category (8f)."""
        path = folder / LESSON_LINKS_FILE
        if not path.exists():
            return []
        return self._parse(path, _lesson_links) or []

    def _read_act_signs(self, folder: Path, order: dict[str, int]) -> list[SignContent]:
        files: list[tuple[int, str, list[SignEntry]]] = []
        image_folders: list[Path] = []
        for path in sorted(folder.iterdir()):
            if path.name.startswith("."):
                continue
            if path.is_dir() and path.name in order:
                image_folders.append(path)  # images of that category's signs
                continue
            code = path.name.removesuffix(".yaml")
            if path.suffix != ".yaml" or code not in order:
                self.error(
                    path,
                    "unexpected file (expected <category code>.yaml, "
                    f"for a category listed in {CATEGORIES_FILE})",
                )
                continue
            entries = self._parse(path, _signs)
            if entries is not None:
                files.append((order[code], code, entries))

        signs: list[SignContent] = []
        used: set[Path] = set()
        for _, code, entries in sorted(files, key=lambda item: item[0]):
            for entry in entries:
                position = len(signs) + 1
                images = [self._read_image(folder / code, image, used) for image in entry.images]
                signs.append(
                    SignContent(
                        folder.name,
                        code,
                        position,
                        sign_slug(entry.code),
                        entry,
                        [image for image in images if image is not None],
                    )
                )
        parsed = {code for _, code, _ in files}
        for image_folder in image_folders:
            if image_folder.name not in parsed:
                continue  # its YAML is broken: that error is enough
            for path in sorted(image_folder.iterdir()):
                if not path.name.startswith(".") and path not in used:
                    unused = f"unexpected file (no sign in {image_folder.name}.yaml uses it)"
                    self.error(path, unused)
        return signs

    def _read_image(
        self, folder: Path, image: SignImageEntry, used: set[Path]
    ) -> ImageContent | None:
        path = folder / image.file
        if path in used:
            self.error(path, "is used by two signs")
            return None
        used.add(path)
        if not path.is_file():
            self.error(path, "file is missing")
            return None
        data = path.read_bytes()
        problem = image_problem(image.file, data)
        if problem:
            self.error(path, problem)
            return None
        return ImageContent(
            entry=image,
            file_path=self._relative(path),
            media_type=MEDIA_TYPES[path.suffix],
            data=data,
            sha256=hashlib.sha256(data).hexdigest(),
        )

    # --- helpers ---------------------------------------------------------------------------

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
