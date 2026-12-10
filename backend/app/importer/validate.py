"""Checks that span several files (each file is already valid on its own)."""

import re
from collections import Counter
from collections.abc import Mapping
from typing import TYPE_CHECKING

from app.core.lesson_sections import article_section
from app.importer.errors import ContentError
from app.models.enums import SignKind

if TYPE_CHECKING:
    from app.importer.reader import ContentTree, SignContent

CATEGORIES_FILE = "signs/categories.yaml"
LESSON_LINKS_FILE = "signs/lesson-links.yaml"
# An official category is one capital letter ("C"); its codes start with it ("C43").
OFFICIAL_CATEGORY = re.compile(r"^[A-Z]$")


def _provision_problem(ref: str, provisions: set[str]) -> str | None:
    """Why "<act>:<key>" points nowhere, or None when it exists."""
    if ref in provisions:
        return None
    act, _, key = ref.partition(":")
    if not any(p.startswith(f"{act}:") for p in provisions):
        return f'provision "{ref}": act "{act}" has no outline in law/'
    return f'provision "{ref}": "{key}" is not in law/{act}/structure.yaml'


def check_references(tree: ContentTree) -> list[ContentError]:
    errors: list[ContentError] = []
    provisions = {f"{act.key}:{p.key}" for act in tree.acts for p in act.provisions}

    positions: dict[int, str] = {}
    question_chapters: dict[str, str] = {}
    for chapter in tree.chapters:
        chapter_file = f"{chapter.slug}/_chapter.yaml"
        questions_file = f"{chapter.slug}/questions.yaml"

        if chapter.position in positions:
            errors.append(
                ContentError(
                    chapter_file,
                    f"position {chapter.position} is also used by chapter "
                    f'"{positions[chapter.position]}"',
                )
            )
        positions.setdefault(chapter.position, chapter.slug)

        lesson_slugs = Counter(lesson.slug for lesson in chapter.lessons)
        for slug, count in sorted(lesson_slugs.items()):
            if count > 1:
                errors.append(
                    ContentError(chapter_file, f'lesson "{slug}" is listed {count} times')
                )

        for lesson in chapter.lessons:
            for ref in lesson.provisions:
                problem = _provision_problem(ref, provisions)
                if problem:
                    errors.append(ContentError(chapter_file, f'lesson "{lesson.slug}": {problem}'))

        for question in chapter.questions:
            where = f'question "{question.key}"'
            if question.key in question_chapters:
                other = question_chapters[question.key]
                errors.append(ContentError(questions_file, f"{where}: key is also used in {other}"))
            question_chapters.setdefault(question.key, questions_file)
            if question.lesson not in lesson_slugs:
                errors.append(
                    ContentError(
                        questions_file,
                        f'{where}: lesson "{question.lesson}" is not a lesson of chapter '
                        f'"{chapter.slug}"',
                    )
                )
            problem = _provision_problem(question.provision, provisions)
            if problem:
                errors.append(ContentError(questions_file, f"{where}: {problem}"))

    return errors


def check_law_and_signs(tree: ContentTree) -> list[ContentError]:
    """Acts, their signs and every reference between them (ADR-004)."""
    errors: list[ContentError] = []
    acts = {act.key: act for act in tree.acts}
    for act in tree.acts:
        replaced_by = act.act.replaced_by
        if replaced_by is not None and (replaced_by not in acts or replaced_by == act.key):
            errors.append(
                ContentError(
                    f"law/{act.key}/act.yaml",
                    f'replaced_by "{replaced_by}" must be another act in law/',
                )
            )

    categories = {category.code: category for category in tree.sign_categories}
    for name, values in (
        ("code", [category.code for category in tree.sign_categories]),
        ("kind", [category.kind.value for category in tree.sign_categories]),
    ):
        for value, count in sorted(Counter(values).items()):
            if count > 1:
                errors.append(
                    ContentError(CATEGORIES_FILE, f'{name} "{value}" is listed {count} times')
                )

    codes: dict[str, dict[str, SignContent]] = {}
    slugs: dict[tuple[str, str], str] = {}
    for sign in tree.signs:
        path = _sign_file(sign)
        code = sign.entry.code
        if sign.act_key not in acts:
            errors.append(ContentError(path, f'act "{sign.act_key}" has no folder in law/'))
        if code in codes.setdefault(sign.act_key, {}):
            errors.append(ContentError(path, f'sign "{code}" is listed twice for this act'))
        codes[sign.act_key].setdefault(code, sign)
        other = slugs.setdefault((sign.act_key, sign.slug), code)
        if other != code:
            errors.append(ContentError(path, f'sign "{code}" has the same slug as "{other}"'))
        if OFFICIAL_CATEGORY.match(sign.category_code) and not code.startswith(sign.category_code):
            errors.append(
                ContentError(path, f'sign "{code}" must start with "{sign.category_code}"')
            )

    for sign in tree.signs:
        errors += _check_sign_references(sign, tree, codes.get(sign.act_key, {}), categories)
    errors += _check_lesson_links(tree)
    return errors


def _check_lesson_links(tree: ContentTree) -> list[ContentError]:
    """Each category once; the lesson exists, cites the provision and, in every language,
    has a "## Art. <number> …" section for it (8f)."""
    errors: list[ContentError] = []
    categories = {category.code for category in tree.sign_categories}
    provisions = {f"{act.key}:{p.key}": p.number for act in tree.acts for p in act.provisions}
    lessons = {
        (chapter.slug, lesson.slug): lesson
        for chapter in tree.chapters
        for lesson in chapter.lessons
    }
    seen: set[str] = set()
    for link in tree.category_lessons:
        where = f'category "{link.category}"'
        if link.category in seen:
            errors.append(ContentError(LESSON_LINKS_FILE, f"{where} is listed twice"))
        seen.add(link.category)
        if link.category not in categories:
            errors.append(ContentError(LESSON_LINKS_FILE, f"{where} is not in {CATEGORIES_FILE}"))
        lesson = lessons.get((link.chapter, link.lesson))
        if lesson is None:
            errors.append(
                ContentError(
                    LESSON_LINKS_FILE,
                    f'{where}: lesson "{link.chapter}/{link.lesson}" does not exist',
                )
            )
            continue
        problem = _provision_problem(link.provision, set(provisions))
        if problem:
            errors.append(ContentError(LESSON_LINKS_FILE, f"{where}: {problem}"))
            continue
        if link.provision not in lesson.provisions:
            errors.append(
                ContentError(
                    LESSON_LINKS_FILE,
                    f'{where}: lesson "{link.lesson}" does not cite "{link.provision}" '
                    "in its _chapter.yaml",
                )
            )
        number = provisions[link.provision]
        for lang, page in sorted(lesson.pages.items()):
            if article_section(page.body_md, number) is None:
                errors.append(
                    ContentError(
                        LESSON_LINKS_FILE,
                        f'{where}: {link.lesson}.{lang}.md has no "## Art. {number} …" heading',
                    )
                )
    return errors


def _check_sign_references(
    sign: SignContent,
    tree: ContentTree,
    act_codes: dict[str, SignContent],
    categories: Mapping[str, object],
) -> list[ContentError]:
    errors: list[ContentError] = []
    path = _sign_file(sign)
    entry = sign.entry
    where = f'sign "{entry.code}"'

    act = next((a for a in tree.acts if a.key == sign.act_key), None)
    provision_keys = {p.key for p in act.provisions} if act else set()
    cited = [entry.defined_in] if entry.defined_in else []
    for key in [*cited, *entry.cited_in, *entry.transitional_in]:
        if key not in provision_keys:
            errors.append(
                ContentError(
                    path, f'{where}: provision "{key}" is not in law/{sign.act_key}/structure.yaml'
                )
            )

    for relation, related in (
        ("ends", entry.ends),
        ("composed_of", entry.composed_of),
        ("similar_to", entry.similar_to),
    ):
        for code in related:
            if code not in act_codes:
                errors.append(
                    ContentError(path, f'{where}: {relation} "{code}" is not a sign of this act')
                )

    category = next(c for c in tree.sign_categories if c.code == sign.category_code)
    if entry.panel_for and category.kind is not SignKind.SUPPLEMENTARY_PANEL:
        errors.append(ContentError(path, f"{where}: panel_for is only for supplementary panels"))
    for target in entry.panel_for:
        if target.sign is not None and target.sign not in act_codes:
            errors.append(
                ContentError(
                    path, f'{where}: panel_for sign "{target.sign}" is not a sign of this act'
                )
            )
        if target.category is not None and target.category not in categories:
            errors.append(
                ContentError(
                    path,
                    f'{where}: panel_for category "{target.category}" is not in {CATEGORIES_FILE}',
                )
            )
    return errors


def _sign_file(sign: SignContent) -> str:
    return f"signs/{sign.act_key}/{sign.category_code}.yaml"
