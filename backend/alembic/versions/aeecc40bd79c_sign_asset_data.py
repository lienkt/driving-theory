"""sign_asset.data: the image file itself, stored in the database (Phase 8e)

The database is the single source of truth (D1): the static build copies sign images
out of it. sign_asset was empty when this ran, so NOT NULL needs no default.

Revision ID: aeecc40bd79c
Revises: f67ace53f043
Create Date: 2026-11-25 22:23:54.676594

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "aeecc40bd79c"
down_revision: str | Sequence[str] | None = "f67ace53f043"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("sign_asset", sa.Column("data", sa.LargeBinary(), nullable=False))


def downgrade() -> None:
    op.drop_column("sign_asset", "data")
