"""T2.5: `python -m scripts.import_content --check` (no database needed)."""

from pathlib import Path

import pytest

from scripts.import_content import main
from tests.content_samples import sample_files, write_content


def test_check_accepts_valid_content(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(write_content(tmp_path, sample_files())), "--check"]) == 0

    out = capsys.readouterr().out
    assert "Content is valid: 2 chapters, 2 lessons, 2 questions, 2 law references." in out
    assert "Law references still to verify (TODO: verify): law-a, law-b" in out


def test_check_lists_every_error_and_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = sample_files()
    del files["alpha/second.en.md"]
    files["beta/_chapter.yaml"]["position"] = 0

    assert main([str(write_content(tmp_path, files)), "--check"]) == 1

    err = capsys.readouterr().err
    assert "2 content error(s); nothing was imported:" in err
    assert "content/alpha/second.en.md: file is missing (English is required)" in err
    assert "content/beta/_chapter.yaml: position: Input should be greater than or equal to 1" in err
