"""Searchable chunks indexed from the app's existing learning content."""

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Computed,
    Identity,
    Index,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class TutorDocument(TimestampMixin, Base):
    """One language-specific chunk and its embedding/source metadata."""

    __tablename__ = "tutor_document"
    __table_args__ = (
        UniqueConstraint("source_key", "chunk_index"),
        CheckConstraint("language IN ('en', 'fr', 'nl', 'vi')", name="language_supported"),
        CheckConstraint("country = 'BE'", name="country_belgium"),
        Index("ix_tutor_document_source_key", "source_key"),
        Index("ix_tutor_document_language_country", "language", "country"),
        Index(
            "ix_tutor_document_search",
            "search_vector",
            postgresql_using="gin",
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    source_key: Mapped[str] = mapped_column(Text)
    chunk_index: Mapped[int] = mapped_column(Integer)
    section_id: Mapped[str | None] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(Text)
    source_ref: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    search_vector: Mapped[str] = mapped_column(
        TSVECTOR(),
        Computed("to_tsvector('simple', title || ' ' || content)", persisted=True),
    )
    language: Mapped[str] = mapped_column(Text)
    country: Mapped[str] = mapped_column(Text, server_default="BE")
    legal_article: Mapped[str | None] = mapped_column(Text)
    legal_article_verified: Mapped[bool] = mapped_column(server_default="false")
    source_url: Mapped[str | None] = mapped_column(Text)
    chapter_slug: Mapped[str | None] = mapped_column(Text)
    lesson_slug: Mapped[str | None] = mapped_column(Text)
    sign_category_slug: Mapped[str | None] = mapped_column(Text)
    sign_slug: Mapped[str | None] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql")
    )
