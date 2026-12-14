"""The backend enums match the frontend and CONTEXT.md §3. No database needed."""

import re
from pathlib import Path

import pytest

from app.models import Language, Region

LANGUAGES_TS = Path(__file__).resolve().parents[2] / "frontend/app/i18n/languages.ts"


def test_language_values() -> None:
    assert [language.value for language in Language] == ["en", "fr", "nl", "vi"]


def test_region_values() -> None:
    assert [region.value for region in Region] == ["brussels", "flanders", "wallonia"]


def test_language_enum_matches_frontend() -> None:
    if not LANGUAGES_TS.exists():  # e.g. inside the backend Docker image
        pytest.skip(f"{LANGUAGES_TS} not available")
    match = re.search(r"LANGUAGES = \[([^\]]*)\]", LANGUAGES_TS.read_text())
    assert match is not None, "LANGUAGES not found in languages.ts"
    frontend = re.findall(r'"([a-z]+)"', match.group(1))

    assert frontend == [language.value for language in Language]
