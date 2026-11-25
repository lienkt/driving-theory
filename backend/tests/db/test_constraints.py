"""Every constraint in CONTEXT.md §3 rejects bad data. Needs Postgres (see conftest)."""

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Chapter,
    ChapterTranslation,
    Language,
    LessonLawReference,
    LessonTranslation,
    Option,
    OptionTranslation,
    Question,
    QuestionTranslation,
    Region,
)
from tests.db.factories import (
    make_chapter,
    make_law_reference,
    make_lesson,
    make_option,
    make_question,
)


def assert_flush_fails(session: Session, constraint: str) -> None:
    with pytest.raises(IntegrityError) as info:
        session.flush()
    assert constraint in str(info.value)


# --- chapter ---------------------------------------------------------------------------


def test_chapter_slug_is_unique(db_session: Session) -> None:
    make_chapter(db_session, slug="speed", position=1)
    db_session.add(Chapter(slug="speed", position=2))
    assert_flush_fails(db_session, "uq_chapter_slug")


def test_chapter_position_is_unique(db_session: Session) -> None:
    make_chapter(db_session, slug="speed", position=1)
    db_session.add(Chapter(slug="road-users", position=1))
    assert_flush_fails(db_session, "uq_chapter_position")


@pytest.mark.parametrize("slug", ["Speed", "speed limits", "-speed", "speed--x", "speed_x", ""])
def test_chapter_slug_must_be_kebab_case(db_session: Session, slug: str) -> None:
    db_session.add(Chapter(slug=slug, position=1))
    assert_flush_fails(db_session, "ck_chapter_slug_kebab_case")


def test_chapter_slug_accepts_kebab_case(db_session: Session) -> None:
    chapter = make_chapter(db_session, slug="crossing-passing-and-overtaking-2")
    assert chapter.id is not None


def test_chapter_translation_one_per_language(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    db_session.add(ChapterTranslation(chapter=chapter, lang=Language.EN, title="Speed"))
    db_session.flush()
    db_session.add(ChapterTranslation(chapter_id=chapter.id, lang=Language.EN, title="Again"))
    with pytest.raises(IntegrityError, match="pk_chapter_translation"):
        db_session.flush()


def test_unknown_language_is_rejected(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    with pytest.raises(DBAPIError, match="invalid input value for enum language"):
        db_session.execute(
            text(
                "INSERT INTO chapter_translation (chapter_id, lang, title) VALUES (:id, 'de', 'x')"
            ),
            {"id": chapter.id},
        )


def test_deleting_a_chapter_cascades_to_translations_and_lessons(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    lesson = make_lesson(db_session, chapter)
    db_session.add(ChapterTranslation(chapter=chapter, lang=Language.EN, title="Speed"))
    db_session.add(
        LessonTranslation(
            lesson=lesson, lang=Language.EN, title="Limits", meta_description="m", body_md="b"
        )
    )
    db_session.flush()

    db_session.execute(delete(Chapter).where(Chapter.id == chapter.id))
    db_session.expire_all()

    for table in ("chapter_translation", "lesson", "lesson_translation"):
        assert db_session.execute(text(f"SELECT count(*) FROM {table}")).scalar() == 0


# --- lesson ----------------------------------------------------------------------------


def test_lesson_slug_is_unique_within_a_chapter(db_session: Session) -> None:
    speed = make_chapter(db_session, slug="speed", position=1)
    other = make_chapter(db_session, slug="road-users", position=2)
    make_lesson(db_session, speed, slug="basics", position=1)
    make_lesson(db_session, other, slug="basics", position=1)  # another chapter: allowed

    with pytest.raises(IntegrityError, match="uq_lesson_chapter_id_slug"):
        make_lesson(db_session, speed, slug="basics", position=2)


def test_lesson_position_is_unique_within_a_chapter(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    make_lesson(db_session, chapter, slug="a", position=1)
    with pytest.raises(IntegrityError, match="uq_lesson_chapter_id_position"):
        make_lesson(db_session, chapter, slug="b", position=1)


def test_lesson_slug_quiz_is_reserved(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    with pytest.raises(IntegrityError, match="ck_lesson_slug_not_reserved"):
        make_lesson(db_session, chapter, slug="quiz")


def test_lesson_slug_must_be_kebab_case(db_session: Session) -> None:
    chapter = make_chapter(db_session)
    with pytest.raises(IntegrityError, match="ck_lesson_slug_kebab_case"):
        make_lesson(db_session, chapter, slug="Speed_Limits")


def test_lesson_regions_default_to_empty_list(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    db_session.refresh(lesson)
    assert lesson.regions == []


def test_lesson_regions_round_trip(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    lesson.regions = [Region.BRUSSELS, Region.FLANDERS]
    db_session.flush()
    db_session.expire_all()

    stored = db_session.execute(text("SELECT regions::text FROM lesson")).scalar()
    assert stored == "{brussels,flanders}"
    assert db_session.get_one(type(lesson), lesson.id).regions == [
        Region.BRUSSELS,
        Region.FLANDERS,
    ]


def test_unknown_region_is_rejected(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    with pytest.raises(DBAPIError, match="invalid input value for enum region"):
        db_session.execute(
            text("UPDATE lesson SET regions = '{mars}' WHERE id = :id"), {"id": lesson.id}
        )


# --- law references --------------------------------------------------------------------


def test_law_reference_key_is_unique(db_session: Session) -> None:
    make_law_reference(db_session, key="art-11")
    with pytest.raises(IntegrityError, match="uq_law_reference_key"):
        make_law_reference(db_session, key="art-11")


def test_law_reference_is_unverified_by_default(db_session: Session) -> None:
    law = make_law_reference(db_session)
    db_session.refresh(law)
    assert law.verified is False


@pytest.mark.parametrize("column", ["url_fr", "url_nl"])
def test_law_reference_urls_are_required(db_session: Session, column: str) -> None:
    other = "url_nl" if column == "url_fr" else "url_fr"
    with pytest.raises(IntegrityError, match=f'null value in column "{column}"'):
        db_session.execute(
            text(
                f"INSERT INTO law_reference (key, act, article, {other}) "
                "VALUES ('k', 'act', 'art', 'https://example.invalid')"
            )
        )


def test_lesson_cites_a_law_reference_once(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    law = make_law_reference(db_session)
    db_session.add(LessonLawReference(lesson=lesson, law_reference=law, position=1))
    db_session.flush()
    db_session.add(LessonLawReference(lesson_id=lesson.id, law_reference_id=law.id, position=2))
    with pytest.raises(IntegrityError, match="pk_lesson_law_reference"):
        db_session.flush()


def test_cited_law_reference_cannot_be_deleted(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    law = make_law_reference(db_session)
    db_session.add(LessonLawReference(lesson=lesson, law_reference=law, position=1))
    db_session.flush()
    with pytest.raises(IntegrityError, match="fk_lesson_law_reference_law_reference_id"):
        db_session.execute(text("DELETE FROM law_reference WHERE id = :id"), {"id": law.id})


# --- questions -------------------------------------------------------------------------


def test_question_key_is_unique(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    law = make_law_reference(db_session)
    make_question(db_session, lesson, law, key="q1", position=1)
    with pytest.raises(IntegrityError, match="uq_question_key"):
        make_question(db_session, lesson, law, key="q1", position=2)


def test_question_position_is_unique_within_a_chapter(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    law = make_law_reference(db_session)
    make_question(db_session, lesson, law, key="q1", position=1)
    with pytest.raises(IntegrityError, match="uq_question_chapter_id_position"):
        make_question(db_session, lesson, law, key="q2", position=1)


@pytest.mark.parametrize("column", ["lesson_id", "law_reference_id"])
def test_question_needs_a_lesson_and_a_law_reference(db_session: Session, column: str) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    law = make_law_reference(db_session)
    values: dict[str, int | None] = {
        "chapter_id": lesson.chapter_id,
        "lesson_id": lesson.id,
        "law_reference_id": law.id,
    }
    values[column] = None
    with pytest.raises(IntegrityError, match=f'null value in column "{column}"'):
        db_session.execute(
            text(
                "INSERT INTO question (key, chapter_id, lesson_id, law_reference_id, position) "
                "VALUES ('q', :chapter_id, :lesson_id, :law_reference_id, 1)"
            ),
            values,
        )


def test_question_defaults(db_session: Session) -> None:
    question = make_question(
        db_session,
        make_lesson(db_session, make_chapter(db_session)),
        make_law_reference(db_session),
    )
    db_session.refresh(question)
    assert question.is_serious_fault is False
    assert question.regions == []
    assert question.created_at is not None
    assert question.updated_at >= question.created_at


def test_lesson_used_by_a_question_cannot_be_deleted(db_session: Session) -> None:
    lesson = make_lesson(db_session, make_chapter(db_session))
    make_question(db_session, lesson, make_law_reference(db_session))
    with pytest.raises(IntegrityError, match="fk_question_lesson_id_lesson"):
        db_session.execute(text("DELETE FROM lesson WHERE id = :id"), {"id": lesson.id})


# --- options ---------------------------------------------------------------------------


@pytest.fixture
def question(db_session: Session) -> Question:
    lesson = make_lesson(db_session, make_chapter(db_session))
    return make_question(db_session, lesson, make_law_reference(db_session))


def test_at_most_one_correct_option(db_session: Session, question: Question) -> None:
    make_option(db_session, question, key="a", position=1, is_correct=True)
    with pytest.raises(IntegrityError, match="uq_option_question_id_one_correct"):
        make_option(db_session, question, key="b", position=2, is_correct=True)


def test_several_wrong_options_and_one_correct_per_question(
    db_session: Session, question: Question
) -> None:
    make_option(db_session, question, key="a", position=1, is_correct=True)
    make_option(db_session, question, key="b", position=2)
    make_option(db_session, question, key="c", position=3)

    second = make_question(
        db_session, question.lesson, question.law_reference, key="q2", position=2
    )
    make_option(db_session, second, key="a", position=1, is_correct=True)  # other question

    correct = db_session.scalars(select(Option).where(Option.is_correct)).all()
    assert len(correct) == 2


def test_option_key_is_unique_within_a_question(db_session: Session, question: Question) -> None:
    make_option(db_session, question, key="a", position=1)
    with pytest.raises(IntegrityError, match="uq_option_question_id_key"):
        make_option(db_session, question, key="a", position=2)


def test_option_position_is_unique_within_a_question(
    db_session: Session, question: Question
) -> None:
    make_option(db_session, question, key="a", position=1)
    with pytest.raises(IntegrityError, match="uq_option_question_id_position"):
        make_option(db_session, question, key="b", position=1)


def test_deleting_a_question_cascades_to_options_and_translations(
    db_session: Session, question: Question
) -> None:
    option = make_option(db_session, question, key="a", position=1, is_correct=True)
    db_session.add(
        QuestionTranslation(question=question, lang=Language.EN, prompt="p", explanation="e")
    )
    db_session.add(OptionTranslation(option=option, lang=Language.EN, text="50 km/h"))
    db_session.flush()

    db_session.execute(delete(Question).where(Question.id == question.id))
    db_session.expire_all()

    for table in ("option", "option_translation", "question_translation"):
        assert db_session.execute(text(f"SELECT count(*) FROM {table}")).scalar() == 0
