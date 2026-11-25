"""Chapters and their translations (CONTEXT.md §3)."""

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import Language, language_type
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.lesson import Lesson

# Lowercase kebab-case: "speed", "positioning-and-parking".
SLUG_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*$"


class Chapter(TimestampMixin, Base):
    __tablename__ = "chapter"
    __table_args__ = (CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_kebab_case"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    slug: Mapped[str] = mapped_column(Text, unique=True)
    position: Mapped[int] = mapped_column(unique=True)

    translations: Mapped[list[ChapterTranslation]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan", passive_deletes=True
    )
    lessons: Mapped[list[Lesson]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Lesson.position",
    )


class ChapterTranslation(TimestampMixin, Base):
    __tablename__ = "chapter_translation"

    chapter_id: Mapped[int] = mapped_column(
        ForeignKey("chapter.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    # Optional: Phase 2 imports most chapters with a title only.
    description: Mapped[str | None] = mapped_column(Text)

    chapter: Mapped[Chapter] = relationship(back_populates="translations")
