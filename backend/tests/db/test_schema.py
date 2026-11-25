"""The migrations and the models describe the same schema. Needs Postgres (see conftest)."""

from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Engine

import app.models  # noqa: F401  (registers every model on Base.metadata)
from app.db.base import Base


def test_migrations_match_models(db_engine: Engine) -> None:
    """Fails when a model changed without a new migration (or the other way round)."""
    with db_engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        differences = compare_metadata(context, Base.metadata)

    assert differences == []
