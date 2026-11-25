"""Read queries for the content API. Everything a page needs is loaded up front."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Chapter,
    LegalAct,
    LegalProvision,
    Lesson,
    LessonProvision,
    Option,
    Question,
)

# A cited provision with what its law link needs: the act's titles and URLs, its headings.
_LESSON_PROVISION = selectinload(Chapter.lessons).selectinload(Lesson.provisions)
_CHAPTER_LOADS = (
    selectinload(Chapter.translations),
    selectinload(Chapter.lessons).selectinload(Lesson.translations),
    _LESSON_PROVISION.selectinload(LessonProvision.provision)
    .selectinload(LegalProvision.act)
    .selectinload(LegalAct.translations),
    _LESSON_PROVISION.selectinload(LessonProvision.provision).selectinload(LegalProvision.texts),
)
_QUESTION_LOADS = (
    selectinload(Question.translations),
    selectinload(Question.options).selectinload(Option.translations),
    selectinload(Question.lesson).selectinload(Lesson.translations),
    selectinload(Question.provision)
    .selectinload(LegalProvision.act)
    .selectinload(LegalAct.translations),
    selectinload(Question.provision).selectinload(LegalProvision.texts),
)


class ContentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def chapters(self) -> Sequence[Chapter]:
        query = select(Chapter).options(*_CHAPTER_LOADS).order_by(Chapter.position)
        return self.session.scalars(query.execution_options(populate_existing=True)).all()

    def chapter(self, slug: str) -> Chapter | None:
        query = select(Chapter).options(*_CHAPTER_LOADS).where(Chapter.slug == slug)
        return self.session.scalars(query.execution_options(populate_existing=True)).one_or_none()

    def question_counts(self) -> dict[int, int]:
        """Questions per chapter id; chapters without questions are absent."""
        rows = self.session.execute(
            select(Question.chapter_id, func.count()).group_by(Question.chapter_id)
        )
        return {chapter_id: count for chapter_id, count in rows}

    def questions(self, chapter_id: int | None = None) -> Sequence[Question]:
        """Questions in quiz order; all chapters when ``chapter_id`` is None."""
        query = select(Question).options(*_QUESTION_LOADS)
        if chapter_id is not None:
            query = query.where(Question.chapter_id == chapter_id)
        query = query.order_by(Question.chapter_id, Question.position)
        return self.session.scalars(query.execution_options(populate_existing=True)).all()
