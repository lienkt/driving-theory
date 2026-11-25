"""T2.5: `python -m scripts.import_content` against Postgres (see conftest).

The command commits; here its session joins the test transaction (savepoints), so
everything is still rolled back after the test.
"""

from collections.abc import Callable
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Question
from scripts.import_content import main
from tests.content_samples import sample_files, write_content


@pytest.fixture
def session_factory(db_session: Session) -> Callable[[], Session]:
    connection = db_session.connection()
    return lambda: Session(bind=connection, join_transaction_mode="create_savepoint")


def test_import_then_reimport(
    tmp_path: Path,
    db_session: Session,
    session_factory: Callable[[], Session],
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = str(write_content(tmp_path, sample_files()))

    assert main([root], session_factory) == 0
    assert "Imported content. created: " in capsys.readouterr().out
    assert db_session.scalar(select(func.count()).select_from(Question)) == 2

    assert main([root], session_factory) == 0
    assert "Content is already up to date: nothing changed." in capsys.readouterr().out


def test_removed_content_exits_1_and_writes_nothing(
    tmp_path: Path,
    db_session: Session,
    session_factory: Callable[[], Session],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main([str(write_content(tmp_path, sample_files()))], session_factory) == 0
    files = sample_files()
    files["alpha/questions.yaml"].pop()
    files["alpha/questions.yaml"][0]["prompt"]["en"] = "Changed"

    assert main([str(write_content(tmp_path, files))], session_factory) == 1

    err = capsys.readouterr().err
    assert "question alpha-q2" in err
    assert "Nothing was imported." in err
    prompts = db_session.scalars(select(Question).where(Question.key == "alpha-q1")).one()
    assert prompts.translations[0].prompt != "Changed"
