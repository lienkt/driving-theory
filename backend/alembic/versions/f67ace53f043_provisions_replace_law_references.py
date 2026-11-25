"""provisions_replace_law_references: lessons and questions cite legal provisions (ADR-004)

Revision ID: f67ace53f043
Revises: 10ad45fe0a4d
Create Date: 2026-11-25 21:30:44.755163

Phase 8b, approved by the owner on 2026-11-25:
- question.law_reference_id goes, question.provision_id becomes required;
- lesson_law_reference and law_reference go, with their rows (8 law references and
  7 lesson links in the dev database at the time, replaced by lesson_provision links
  from content/). The importer re-creates the links from content/ after this migration.

Reviewed by hand after autogenerate, which listed the steps in an order the foreign keys
refuse: the question column and the link table go first, then law_reference.
Downgrade recreates the old tables empty; it needs a database without questions, since
law_reference_id is required again.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f67ace53f043"
down_revision: str | Sequence[str] | None = "10ad45fe0a4d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column[object]]:
    return [
        sa.Column(
            name,
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(
        op.f("fk_question_law_reference_id_law_reference"), "question", type_="foreignkey"
    )
    op.drop_column("question", "law_reference_id")
    op.drop_table("lesson_law_reference")
    op.drop_table("law_reference")
    op.alter_column("question", "provision_id", existing_type=sa.INTEGER(), nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column("question", "provision_id", existing_type=sa.INTEGER(), nullable=True)
    op.create_table(
        "law_reference",
        sa.Column("id", sa.INTEGER(), sa.Identity(always=False), nullable=False),
        sa.Column("key", sa.TEXT(), nullable=False),
        sa.Column("act", sa.TEXT(), nullable=False),
        sa.Column("article", sa.TEXT(), nullable=False),
        sa.Column("url_fr", sa.TEXT(), nullable=False),
        sa.Column("url_nl", sa.TEXT(), nullable=False),
        sa.Column("verified", sa.BOOLEAN(), server_default=sa.text("false"), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_law_reference")),
        sa.UniqueConstraint("key", name=op.f("uq_law_reference_key")),
    )
    op.create_table(
        "lesson_law_reference",
        sa.Column("lesson_id", sa.INTEGER(), nullable=False),
        sa.Column("law_reference_id", sa.INTEGER(), nullable=False),
        sa.Column("position", sa.INTEGER(), nullable=False),
        *_timestamps(),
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
    op.add_column("question", sa.Column("law_reference_id", sa.INTEGER(), nullable=False))
    op.create_foreign_key(
        op.f("fk_question_law_reference_id_law_reference"),
        "question",
        "law_reference",
        ["law_reference_id"],
        ["id"],
        ondelete="RESTRICT",
    )
