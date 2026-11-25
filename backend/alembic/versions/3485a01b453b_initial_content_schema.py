"""initial_content_schema: chapters, lessons, law references and quiz (CONTEXT.md §3)

Revision ID: 3485a01b453b
Revises:
Create Date: 2026-11-25 10:50:14.211844

Reviewed by hand after autogenerate: the shared enum types `language` and `region`
are created once up front (columns use create_type=False) and dropped in downgrade().
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3485a01b453b"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Shared by several tables: created once in upgrade(), never by a table.
LANGUAGE = postgresql.ENUM("en", "fr", "nl", name="language", create_type=False)
REGION = postgresql.ENUM("brussels", "flanders", "wallonia", name="region", create_type=False)


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE TYPE language AS ENUM ('en', 'fr', 'nl')")
    op.execute("CREATE TYPE region AS ENUM ('brussels', 'flanders', 'wallonia')")
    op.create_table(
        "chapter",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_chapter_slug_kebab_case")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chapter")),
        sa.UniqueConstraint("position", name=op.f("uq_chapter_position")),
        sa.UniqueConstraint("slug", name=op.f("uq_chapter_slug")),
    )
    op.create_table(
        "law_reference",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("act", sa.Text(), nullable=False),
        sa.Column("article", sa.Text(), nullable=False),
        sa.Column("url_fr", sa.Text(), nullable=False),
        sa.Column("url_nl", sa.Text(), nullable=False),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_law_reference")),
        sa.UniqueConstraint("key", name=op.f("uq_law_reference_key")),
    )
    op.create_table(
        "chapter_translation",
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["chapter_id"],
            ["chapter.id"],
            name=op.f("fk_chapter_translation_chapter_id_chapter"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("chapter_id", "lang", name=op.f("pk_chapter_translation")),
    )
    op.create_table(
        "lesson",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "regions",
            postgresql.ARRAY(REGION),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("slug <> 'quiz'", name=op.f("ck_lesson_slug_not_reserved")),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_lesson_slug_kebab_case")
        ),
        sa.ForeignKeyConstraint(
            ["chapter_id"],
            ["chapter.id"],
            name=op.f("fk_lesson_chapter_id_chapter"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lesson")),
        sa.UniqueConstraint("chapter_id", "position", name=op.f("uq_lesson_chapter_id_position")),
        sa.UniqueConstraint("chapter_id", "slug", name=op.f("uq_lesson_chapter_id_slug")),
    )
    op.create_table(
        "lesson_law_reference",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("law_reference_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["law_reference_id"],
            ["law_reference.id"],
            name=op.f("fk_lesson_law_reference_law_reference_id_law_reference"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_lesson_law_reference_lesson_id_lesson"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "lesson_id", "law_reference_id", name=op.f("pk_lesson_law_reference")
        ),
    )
    op.create_table(
        "lesson_translation",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("meta_description", sa.Text(), nullable=False),
        sa.Column("body_md", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_lesson_translation_lesson_id_lesson"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("lesson_id", "lang", name=op.f("pk_lesson_translation")),
    )
    op.create_table(
        "question",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("law_reference_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "regions",
            postgresql.ARRAY(REGION),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column(
            "is_serious_fault", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["chapter_id"],
            ["chapter.id"],
            name=op.f("fk_question_chapter_id_chapter"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["law_reference_id"],
            ["law_reference.id"],
            name=op.f("fk_question_law_reference_id_law_reference"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_question_lesson_id_lesson"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_question")),
        sa.UniqueConstraint("chapter_id", "position", name=op.f("uq_question_chapter_id_position")),
        sa.UniqueConstraint("key", name=op.f("uq_question_key")),
    )
    op.create_table(
        "option",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["question.id"],
            name=op.f("fk_option_question_id_question"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_option")),
        sa.UniqueConstraint("question_id", "key", name=op.f("uq_option_question_id_key")),
        sa.UniqueConstraint("question_id", "position", name=op.f("uq_option_question_id_position")),
    )
    op.create_index(
        "uq_option_question_id_one_correct",
        "option",
        ["question_id"],
        unique=True,
        postgresql_where=sa.text("is_correct"),
    )
    op.create_table(
        "question_translation",
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["question.id"],
            name=op.f("fk_question_translation_question_id_question"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("question_id", "lang", name=op.f("pk_question_translation")),
    )
    op.create_table(
        "option_translation",
        sa.Column("option_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["option_id"],
            ["option.id"],
            name=op.f("fk_option_translation_option_id_option"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("option_id", "lang", name=op.f("pk_option_translation")),
    )


def downgrade() -> None:
    """Downgrade schema: drops every table and type created above (all content is lost)."""
    op.drop_table("option_translation")
    op.drop_table("question_translation")
    op.drop_index(
        "uq_option_question_id_one_correct",
        table_name="option",
        postgresql_where=sa.text("is_correct"),
    )
    op.drop_table("option")
    op.drop_table("question")
    op.drop_table("lesson_translation")
    op.drop_table("lesson_law_reference")
    op.drop_table("lesson")
    op.drop_table("chapter_translation")
    op.drop_table("law_reference")
    op.drop_table("chapter")
    op.execute("DROP TYPE region")
    op.execute("DROP TYPE language")
