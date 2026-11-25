from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.importer import load_content
from app.main import create_app
from app.repositories.content_import import ContentImportRepository
from tests.content_samples import sample_files, write_content


@pytest.fixture
def api(db_session: Session, tmp_path: Path) -> Iterator[TestClient]:
    """The app on the test database, seeded with tests/content_samples.py."""
    tree = load_content(write_content(tmp_path, sample_files()))
    ContentImportRepository(db_session).sync(tree)

    app = create_app()

    def test_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_session] = test_session
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
