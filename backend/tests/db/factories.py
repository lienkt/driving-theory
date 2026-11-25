"""Small builders for valid rows. Each one adds the row and flushes it, so ids exist."""

from sqlalchemy.orm import Session

from app.models import Chapter, LawReference, Lesson, Option, Question


def make_chapter(session: Session, slug: str = "speed", position: int = 1) -> Chapter:
    chapter = Chapter(slug=slug, position=position)
    session.add(chapter)
    session.flush()
    return chapter


def make_lesson(
    session: Session, chapter: Chapter, slug: str = "speed-limits", position: int = 1
) -> Lesson:
    lesson = Lesson(chapter=chapter, slug=slug, position=position)
    session.add(lesson)
    session.flush()
    return lesson


def make_law_reference(session: Session, key: str = "speed-built-up-area") -> LawReference:
    law = LawReference(
        key=key,
        act="TODO: verify",
        article="TODO: verify",
        url_fr="https://example.invalid/fr",
        url_nl="https://example.invalid/nl",
    )
    session.add(law)
    session.flush()
    return law


def make_question(
    session: Session,
    lesson: Lesson,
    law: LawReference,
    key: str = "speed-q1",
    position: int = 1,
) -> Question:
    question = Question(
        key=key, chapter=lesson.chapter, lesson=lesson, law_reference=law, position=position
    )
    session.add(question)
    session.flush()
    return question


def make_option(
    session: Session, question: Question, key: str, position: int, is_correct: bool = False
) -> Option:
    option = Option(question=question, key=key, position=position, is_correct=is_correct)
    session.add(option)
    session.flush()
    return option
