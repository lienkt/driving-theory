"""add_tutor_documents

Revision ID: 2c86bd96a481
Revises: f67ace53f043
Create Date: 2026-11-27 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2c86bd96a481"
down_revision: str | Sequence[str] | None = ("f67ace53f043", "aeecc40bd79c")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tutor_document",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("source_key", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("section_id", sa.Text(), nullable=True),
        sa.Column("source_type", sa.Text(), nullable=False),
        sa.Column("source_ref", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('simple', title || ' ' || content)", persisted=True),
            nullable=False,
        ),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("country", sa.Text(), server_default="BE", nullable=False),
        sa.Column("legal_article", sa.Text(), nullable=True),
        sa.Column(
            "legal_article_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("chapter_slug", sa.Text(), nullable=True),
        sa.Column("lesson_slug", sa.Text(), nullable=True),
        sa.Column("sign_category_slug", sa.Text(), nullable=True),
        sa.Column("sign_slug", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.Text(), nullable=False),
        sa.Column("embedding", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("language IN ('en', 'fr', 'nl')", name="language_supported"),
        sa.CheckConstraint("country = 'BE'", name="country_belgium"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tutor_document")),
        sa.UniqueConstraint(
            "source_key", "chunk_index", name="uq_tutor_document_source_key_chunk_index"
        ),
    )
    op.create_index("ix_tutor_document_source_key", "tutor_document", ["source_key"])
    op.create_index("ix_tutor_document_language_country", "tutor_document", ["language", "country"])
    op.create_index(
        "ix_tutor_document_search",
        "tutor_document",
        ["search_vector"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_tutor_document_search", table_name="tutor_document")
    op.drop_index("ix_tutor_document_language_country", table_name="tutor_document")
    op.drop_index("ix_tutor_document_source_key", table_name="tutor_document")
    op.drop_table("tutor_document")
