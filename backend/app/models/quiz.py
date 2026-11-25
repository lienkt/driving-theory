"""Quiz questions, their options and translations (CONTEXT.md §3)."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Identity, Index, Text, UniqueConstraint, false, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import Language, Region, language_type, regions_type
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.chapter import Chapter
    from app.models.law import LawReference
    from app.models.lesson import Lesson


class Question(TimestampMixin, Base):
    __tablename__ = "question"
    __table_args__ = (UniqueConstraint("chapter_id", "position"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    # Stable across re-imports, so future exam and progress tables can point at question.id.
    key: Mapped[str] = mapped_column(Text, unique=True)
    chapter_id: Mapped[int] = mapped_column(ForeignKey("chapter.id", ondelete="CASCADE"))
    # RESTRICT: a lesson or law reference still used by a question can't be deleted.
    # The importer checks that the lesson belongs to the question's chapter.
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lesson.id", ondelete="RESTRICT"))
    # One law reference per question (open question 2 in CONTEXT.md).
    law_reference_id: Mapped[int] = mapped_column(
        ForeignKey("law_reference.id", ondelete="RESTRICT")
    )
    # Its replacement (ADR-004): optional until Phase 8b drops law_reference_id.
    # RESTRICT: a provision cited by a question can't be deleted.
    provision_id: Mapped[int | None] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="RESTRICT"), index=True
    )
    position: Mapped[int]
    regions: Mapped[list[Region]] = mapped_column(regions_type, server_default=text("'{}'"))
    is_serious_fault: Mapped[bool] = mapped_column(server_default=false())

    chapter: Mapped[Chapter] = relationship()
    lesson: Mapped[Lesson] = relationship()
    law_reference: Mapped[LawReference] = relationship()
    translations: Mapped[list[QuestionTranslation]] = relationship(
        back_populates="question", cascade="all, delete-orphan", passive_deletes=True
    )
    options: Mapped[list[Option]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Option.position",
    )


class QuestionTranslation(TimestampMixin, Base):
    __tablename__ = "question_translation"

    question_id: Mapped[int] = mapped_column(
        ForeignKey("question.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    prompt: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)

    question: Mapped[Question] = relationship(back_populates="translations")


class Option(TimestampMixin, Base):
    __tablename__ = "option"
    __table_args__ = (
        UniqueConstraint("question_id", "key"),
        UniqueConstraint("question_id", "position"),
        # At most one correct option per question. "Exactly one" is the importer's job.
        Index(
            "uq_option_question_id_one_correct",
            "question_id",
            unique=True,
            postgresql_where=text("is_correct"),
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("question.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(Text)
    position: Mapped[int]
    is_correct: Mapped[bool] = mapped_column(server_default=false())
    # An answer that is an image ("Which sign means…?"), ADR-004.
    # RESTRICT: an image used as an answer can't be deleted.
    sign_asset_id: Mapped[int | None] = mapped_column(
        ForeignKey("sign_asset.id", ondelete="RESTRICT"), index=True
    )

    question: Mapped[Question] = relationship(back_populates="options")
    translations: Mapped[list[OptionTranslation]] = relationship(
        back_populates="option", cascade="all, delete-orphan", passive_deletes=True
    )


class OptionTranslation(TimestampMixin, Base):
    __tablename__ = "option_translation"

    option_id: Mapped[int] = mapped_column(
        ForeignKey("option.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    text: Mapped[str] = mapped_column(Text)

    option: Mapped[Option] = relationship(back_populates="translations")
