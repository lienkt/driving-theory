"""Checks that span several files (each file is already valid on its own)."""

from collections import Counter
from typing import TYPE_CHECKING

from app.importer.errors import ContentError

if TYPE_CHECKING:
    from app.importer.reader import ContentTree

LAW_FILE = "law-references.yaml"


def check_references(tree: ContentTree) -> list[ContentError]:
    errors: list[ContentError] = []

    law_keys = Counter(law.key for law in tree.law_references)
    for key, count in sorted(law_keys.items()):
        if count > 1:
            errors.append(ContentError(LAW_FILE, f'key "{key}" is listed {count} times'))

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
            for key in lesson.law_refs:
                if key not in law_keys:
                    errors.append(
                        ContentError(
                            chapter_file,
                            f'lesson "{lesson.slug}": law_ref "{key}" is not in {LAW_FILE}',
                        )
                    )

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
            if question.law_ref not in law_keys:
                errors.append(
                    ContentError(
                        questions_file,
                        f'{where}: law_ref "{question.law_ref}" is not in {LAW_FILE}',
                    )
                )

    return errors
