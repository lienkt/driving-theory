"""Lessons and their translations (CONTEXT.md §3)."""

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.chapter import SLUG_PATTERN
from app.models.enums import Language, Region, language_type, regions_type
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.chapter import Chapter
    from app.models.legal import LessonProvision


class Lesson(TimestampMixin, Base):
    __tablename__ = "lesson"
    __table_args__ = (
        UniqueConstraint("chapter_id", "slug"),
        UniqueConstraint("chapter_id", "position"),
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_kebab_case"),
        # "/{lang}/{chapter}/quiz" is the chapter quiz page, so no lesson can use it.
        CheckConstraint("slug <> 'quiz'", name="slug_not_reserved"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapter.id", ondelete="CASCADE"))
    slug: Mapped[str] = mapped_column(Text)
    position: Mapped[int]
    regions: Mapped[list[Region]] = mapped_column(regions_type, server_default=text("'{}'"))

    chapter: Mapped[Chapter] = relationship(back_populates="lessons")
    translations: Mapped[list[LessonTranslation]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", passive_deletes=True
    )
    # The provisions the lesson cites, in display order (ADR-004).
    provisions: Mapped[list[LessonProvision]] = relationship(
        back_populates="lesson",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="LessonProvision.position",
    )


class LessonTranslation(TimestampMixin, Base):
    __tablename__ = "lesson_translation"

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lesson.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    meta_description: Mapped[str] = mapped_column(Text)
    body_md: Mapped[str] = mapped_column(Text)

    lesson: Mapped[Lesson] = relationship(back_populates="translations")
