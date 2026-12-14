"""add_vietnamese: Vietnamese as a fourth site language (vi)

Adds 'vi' to the language enum, which every translation table uses, and to the languages
the tutor index accepts. Existing rows are unchanged.

Revision ID: 563759ea3fe2
Revises: 548fabbaf7fb
Create Date: 2026-12-11 00:32:32.908055

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "563759ea3fe2"
down_revision: str | Sequence[str] | None = "548fabbaf7fb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TUTOR_CHECK = "ck_tutor_document_language_supported"


def upgrade() -> None:
    """Upgrade schema."""
    # Allowed inside a transaction since PostgreSQL 12; no row uses 'vi' before the commit.
    op.execute("ALTER TYPE language ADD VALUE IF NOT EXISTS 'vi'")
    op.drop_constraint(op.f(TUTOR_CHECK), "tutor_document", type_="check")
    op.create_check_constraint(
        "language_supported", "tutor_document", "language IN ('en', 'fr', 'nl', 'vi')"
    )


def downgrade() -> None:
    """Downgrade schema.

    PostgreSQL can't drop an enum value, so the type is rebuilt without 'vi'. This fails
    (and changes nothing) while any row still uses 'vi': delete those rows first.
    """
    op.drop_constraint(op.f(TUTOR_CHECK), "tutor_document", type_="check")
    op.create_check_constraint(
        "language_supported", "tutor_document", "language IN ('en', 'fr', 'nl')"
    )
    columns = (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND udt_name = 'language'"
            )
        )
        .all()
    )
    op.execute("ALTER TYPE language RENAME TO language_old")
    op.execute("CREATE TYPE language AS ENUM ('en', 'fr', 'nl')")
    for table, column in columns:
        op.execute(
            f'ALTER TABLE "{table}" ALTER COLUMN "{column}" '
            f'TYPE language USING "{column}"::text::language'
        )
    op.execute("DROP TYPE language_old")
