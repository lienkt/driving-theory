"""T2.4: upserting content into Postgres. Needs Postgres (see conftest)."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from app.importer import RemovedContentError, load_content
from app.models import (
    Chapter,
    ChapterTranslation,
    Language,
    LegalProvision,
    Lesson,
    LessonProvision,
    LessonTranslation,
    Option,
    OptionTranslation,
    Question,
    QuestionTranslation,
    Region,
)
from app.repositories.content_import import ContentImportRepository, ImportReport
from tests.content_samples import Files, sample_files, write_content


def run_import(session: Session, root: Path, files: Files) -> ImportReport:
    write_content(root, files)
    session.expire_all()  # like a fresh run: reload everything from the database
    return ContentImportRepository(session).sync(load_content(root))


def count(session: Session, model: type[Any]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


@contextmanager
def written_statements(session: Session) -> Iterator[list[str]]:
    """Collect every INSERT, UPDATE and DELETE sent while the block runs."""
    statements: list[str] = []
    connection = session.connection()

    def record(_conn: object, _cursor: object, statement: str, *_args: object) -> None:
        if statement.lstrip().split(" ", 1)[0] in {"INSERT", "UPDATE", "DELETE"}:
            statements.append(statement)

    event.listen(connection, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(connection, "before_cursor_execute", record)


def lesson(session: Session, slug: str) -> Lesson:
    return session.scalars(select(Lesson).where(Lesson.slug == slug)).one()


def question(session: Session, key: str) -> Question:
    return session.scalars(select(Question).where(Question.key == key)).one()


def test_first_import_creates_everything(db_session: Session, tmp_path: Path) -> None:
    report = run_import(db_session, tmp_path, sample_files())

    assert report.created == {
        "acts": 1,
        "act translations": 3,
        "provisions": 2,
        "provision headings": 3,
        "chapters": 2,
        "chapter translations": 4,
        "lessons": 2,
        "lesson translations": 3,
        "lesson provisions": 2,
        "questions": 2,
        "question translations": 3,
        "options": 6,
        "option translations": 9,
    }
    expected_rows = {
        Chapter: 2,
        ChapterTranslation: 4,
        LegalProvision: 2,
        Lesson: 2,
        LessonTranslation: 3,
        LessonProvision: 2,
        Question: 2,
        QuestionTranslation: 3,
        Option: 6,
        OptionTranslation: 9,
    }
    for model, rows in expected_rows.items():
        assert count(db_session, model) == rows, model.__name__

    first = lesson(db_session, "first")
    assert first.chapter.slug == "alpha"
    assert [link.provision.key for link in first.provisions] == ["art-1", "art-2"]
    assert lesson(db_session, "second").regions == [Region.BRUSSELS]
    q1 = question(db_session, "alpha-q1")
    assert q1.lesson is first
    assert [(o.key, o.position, o.is_correct) for o in q1.options] == [
        ("a", 1, True),
        ("b", 2, False),
        ("c", 3, False),
    ]
    assert q1.provision.key == "art-1"
    assert q1.provision.verified is False


def test_second_import_changes_nothing(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, sample_files())
    ids = {q.key: q.id for q in db_session.scalars(select(Question))}
    stamps = {lesson.slug: lesson.updated_at for lesson in db_session.scalars(select(Lesson))}

    with written_statements(db_session) as statements:
        report = run_import(db_session, tmp_path, sample_files())

    assert not report.changed, report.summary()
    assert statements == []
    assert report.summary() == "Content is already up to date: nothing changed."
    assert {q.key: q.id for q in db_session.scalars(select(Question))} == ids
    assert {lesson.slug: lesson.updated_at for lesson in db_session.scalars(select(Lesson))} == (
        stamps
    )


def test_changed_text_updates_only_that_row(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, sample_files())
    files = sample_files()
    files["alpha/first.fr.md"] = files["alpha/first.fr.md"].replace("Premier", "Premier (v2)")

    report = run_import(db_session, tmp_path, files)

    assert report.updated == {"lesson translations": 1}
    assert not report.created and not report.deleted
    page = db_session.get_one(LessonTranslation, (lesson(db_session, "first").id, Language.FR))
    assert page.title == "Premier (v2)"


def test_swapping_lessons_keeps_ids(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, sample_files())
    ids = {slug: lesson(db_session, slug).id for slug in ("first", "second")}
    files = sample_files()
    files["alpha/_chapter.yaml"]["lessons"].reverse()

    run_import(db_session, tmp_path, files)

    assert [(le.slug, le.position) for le in lesson(db_session, "first").chapter.lessons] == [
        ("second", 1),
        ("first", 2),
    ]
    assert {slug: lesson(db_session, slug).id for slug in ids} == ids


def test_swapping_chapters_and_questions(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, sample_files())
    files = sample_files()
    files["alpha/_chapter.yaml"]["position"] = 2
    files["beta/_chapter.yaml"]["position"] = 1
    files["alpha/questions.yaml"].reverse()

    run_import(db_session, tmp_path, files)

    rows = db_session.execute(select(Chapter.slug, Chapter.position))
    positions = {slug: position for slug, position in rows}
    assert positions == {"alpha": 2, "beta": 1}
    assert question(db_session, "alpha-q2").position == 1
    assert question(db_session, "alpha-q1").position == 2


def test_moving_a_question_to_another_chapter(db_session: Session, tmp_path: Path) -> None:
    files = sample_files()
    files["beta/_chapter.yaml"]["lessons"] = [{"slug": "b-lesson"}]
    files["beta/b-lesson.en.md"] = files["alpha/second.en.md"]
    run_import(db_session, tmp_path, files)
    q2_id = question(db_session, "alpha-q2").id

    moved = files["alpha/questions.yaml"].pop()
    files["beta/questions.yaml"] = [{**moved, "lesson": "b-lesson"}]
    run_import(db_session, tmp_path, files)

    q2 = question(db_session, "alpha-q2")
    assert (q2.id, q2.chapter.slug, q2.lesson.slug, q2.position) == (
        q2_id,
        "beta",
        "b-lesson",
        1,
    )


def test_changing_the_correct_option(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, sample_files())
    files = sample_files()
    options = files["alpha/questions.yaml"][0]["options"]
    options[0]["correct"] = False
    options[2]["correct"] = True
    options.reverse()  # and reorder them at the same time

    report = run_import(db_session, tmp_path, files)

    q1 = question(db_session, "alpha-q1")
    assert [(o.key, o.position, o.is_correct) for o in q1.options] == [
        ("c", 1, True),
        ("b", 2, False),
        ("a", 3, False),
    ]
    assert report.updated == {"options": 2}  # a and c; b keeps position 2


def test_removed_translation_and_provision_link_are_deleted(
    db_session: Session, tmp_path: Path
) -> None:
    run_import(db_session, tmp_path, sample_files())
    files = sample_files()
    del files["alpha/first.fr.md"]
    files["alpha/_chapter.yaml"]["lessons"][0]["provisions"] = ["code-test:art-2"]
    files["alpha/questions.yaml"][0] = {
        **files["alpha/questions.yaml"][0],
        "prompt": {"en": "Prompt alpha-q1 (en)"},
        "explanation": {"en": "Explanation alpha-q1 (en)"},
        "options": [
            {**o, "text": {"en": o["text"]["en"]}}
            for o in files["alpha/questions.yaml"][0]["options"]
        ],
    }

    report = run_import(db_session, tmp_path, files)

    assert report.deleted == {
        "lesson translations": 1,
        "lesson provisions": 1,
        "question translations": 1,
        "option translations": 3,
    }
    first = lesson(db_session, "first")
    assert [t.lang for t in first.translations] == [Language.EN]
    assert [(link.provision.key, link.position) for link in first.provisions] == [("art-2", 1)]


def test_a_provision_can_replace_another_at_the_same_position(
    db_session: Session, tmp_path: Path
) -> None:
    files = sample_files()
    files["alpha/_chapter.yaml"]["lessons"][0]["provisions"] = ["code-test:art-1"]
    run_import(db_session, tmp_path, files)
    files["alpha/_chapter.yaml"]["lessons"][0]["provisions"] = ["code-test:art-2"]

    report = run_import(db_session, tmp_path, files)

    assert (report.created["lesson provisions"], report.deleted["lesson provisions"]) == (1, 1)
    first = lesson(db_session, "first")
    assert [(link.provision.key, link.position) for link in first.provisions] == [("art-2", 1)]


@pytest.mark.parametrize(
    ("change", "removed"),
    [
        ("lesson", "lesson alpha/second"),
        ("chapter", "chapter beta"),
        ("question", "question alpha-q2"),
        ("option", "option c of question alpha-q1"),
        ("provision", "provision code-test/art-2"),
    ],
)
def test_removed_content_is_refused(
    db_session: Session, tmp_path: Path, change: str, removed: str
) -> None:
    run_import(db_session, tmp_path, sample_files())
    files = sample_files()
    if change == "lesson":
        files["alpha/_chapter.yaml"]["lessons"].pop()
        del files["alpha/second.en.md"]
        files["alpha/questions.yaml"][1]["lesson"] = "first"
    elif change == "chapter":
        del files["beta/_chapter.yaml"]
    elif change == "question":
        files["alpha/questions.yaml"].pop()
    elif change == "option":
        files["alpha/questions.yaml"][0]["options"].pop()
    else:
        files["law/code-test/structure.yaml"].pop()
        files["alpha/_chapter.yaml"]["lessons"][0]["provisions"] = ["code-test:art-1"]
        files["alpha/questions.yaml"][1]["provision"] = "code-test:art-1"

    with written_statements(db_session) as statements, pytest.raises(RemovedContentError) as info:
        run_import(db_session, tmp_path, files)

    assert info.value.removed == [removed]
    assert statements == []  # refused before anything was written
