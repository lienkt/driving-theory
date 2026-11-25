import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import get_settings
from app.db.session import get_engine
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(), raise_server_exceptions=False) as test_client:
        yield test_client


def _test_database_url() -> str:
    """TEST_DATABASE_URL, or DATABASE_URL with "_test" added to the database name."""
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        url = make_url(explicit)
    else:
        url = make_url(get_settings().database_url)
        url = url.set(database=f"{url.database}_test")
    # Never run tests against a database that isn't clearly a test database.
    if not (url.database or "").endswith("_test"):
        raise RuntimeError(f"test database name must end with '_test', got {url.database!r}")
    return url.render_as_string(hide_password=False)


def _create_database_if_missing(test_url: str) -> None:
    url = make_url(test_url)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
            ).scalar()
            if not exists:
                connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    except OperationalError as error:
        pytest.fail(
            f"Postgres is not reachable at {url.host}:{url.port} ({error.orig}). "
            "Start it with `docker compose up --detach --wait db`.",
            pytrace=False,
        )
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    """A migrated test database. Data never persists: each test runs in a rolled-back
    transaction (see ``db_session``), so the schema is only upgraded, never dropped."""
    test_url = _test_database_url()
    _create_database_if_missing(test_url)

    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_url
    get_settings.cache_clear()
    get_engine.cache_clear()
    try:
        command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
        engine = create_engine(test_url)
        yield engine
        engine.dispose()
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous
        get_settings.cache_clear()
        get_engine.cache_clear()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
    """A session whose work is rolled back after the test, even after commit()."""
    with db_engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()
