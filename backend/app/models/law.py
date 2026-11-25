"""Official law references and the lesson ↔ law link (CONTEXT.md §3)."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Identity, Text, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.lesson import Lesson


class LawReference(TimestampMixin, Base):
    """One article of the official law text. The text exists only in FR and NL."""

    __tablename__ = "law_reference"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    key: Mapped[str] = mapped_column(Text, unique=True)
    act: Mapped[str] = mapped_column(Text)
    article: Mapped[str] = mapped_column(Text)
    url_fr: Mapped[str] = mapped_column(Text)
    url_nl: Mapped[str] = mapped_column(Text)
    # False until the owner confirms the article number ("TODO: verify").
    verified: Mapped[bool] = mapped_column(server_default=false())


class LessonLawReference(TimestampMixin, Base):
    __tablename__ = "lesson_law_reference"

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lesson.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: a law reference still cited by a lesson can't be deleted.
    law_reference_id: Mapped[int] = mapped_column(
        ForeignKey("law_reference.id", ondelete="RESTRICT"), primary_key=True
    )
    position: Mapped[int]

    lesson: Mapped[Lesson] = relationship(back_populates="law_references")
    law_reference: Mapped[LawReference] = relationship()
