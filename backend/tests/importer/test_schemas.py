"""T2.1: each content file on its own. No database, no files."""

from typing import Any

import pytest
from pydantic import ValidationError

from app.importer.schemas import ChapterFile, LessonEntry, QuestionEntry
from app.models import Language, Region
from tests.content_samples import question


def test_regions_are_sorted() -> None:
    lesson = LessonEntry(slug="x", regions=["wallonia", "brussels"])
    assert lesson.regions == [Region.BRUSSELS, Region.WALLONIA]


def test_empty_regions_mean_everywhere() -> None:
    assert LessonEntry(slug="x").regions == []


@pytest.mark.parametrize(
    ("regions", "message"),
    [
        (["brussels", "brussels"], "listed twice"),
        (["brussels", "flanders", "wallonia"], r"use \[\]"),
        (["mars"], "Input should be"),
    ],
)
def test_bad_regions(regions: list[str], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        LessonEntry.model_validate({"slug": "x", "regions": regions})


@pytest.mark.parametrize("slug", ["quiz", "Speed", "speed_limits", "speed limits"])
def test_bad_lesson_slugs(slug: str) -> None:
    with pytest.raises(ValidationError):
        LessonEntry.model_validate({"slug": slug})


def test_provisions_listed_once() -> None:
    with pytest.raises(ValidationError, match="twice"):
        LessonEntry.model_validate({"slug": "x", "provisions": ["a:art-1", "a:art-1"]})


@pytest.mark.parametrize(
    "ref", ["art-10", "code-2024", "code-2024:", "Code-2024:art-10", "code-2024:art-10."]
)
def test_a_provision_is_cited_as_act_colon_key(ref: str) -> None:
    with pytest.raises(ValidationError):
        LessonEntry.model_validate({"slug": "x", "provisions": [ref]})


def test_a_provision_reference_accepts_nested_keys() -> None:
    entry = LessonEntry.model_validate({"slug": "x", "provisions": ["code-2024:art-2.g-i"]})
    assert entry.provisions == ["code-2024:art-2.g-i"]


def test_english_title_is_required() -> None:
    with pytest.raises(ValidationError, match="English"):
        ChapterFile.model_validate({"position": 1, "title": {"fr": "Vitesse"}})


def test_description_is_optional_but_needs_english_if_given() -> None:
    assert ChapterFile.model_validate({"position": 1, "title": {"en": "S"}}).description == {}
    with pytest.raises(ValidationError, match="English"):
        ChapterFile.model_validate(
            {"position": 1, "title": {"en": "S"}, "description": {"nl": "x"}}
        )


def test_unknown_language_and_unknown_field_are_rejected() -> None:
    with pytest.raises(ValidationError):
        ChapterFile.model_validate({"position": 1, "title": {"en": "S", "de": "G"}})
    with pytest.raises(ValidationError, match="Extra inputs"):
        ChapterFile.model_validate({"position": 1, "title": {"en": "S"}, "order": 1})


def test_blank_text_is_rejected() -> None:
    with pytest.raises(ValidationError):
        ChapterFile.model_validate({"position": 1, "title": {"en": "   "}})


def test_valid_question() -> None:
    entry = QuestionEntry.model_validate(question("q", "lesson", "code-test:art-1"))
    assert [option.key for option in entry.options] == ["a", "b", "c"]
    assert set(entry.prompt) == {Language.EN, Language.FR}


@pytest.mark.parametrize("correct", [[], ["a", "b"]])
def test_question_needs_exactly_one_correct_option(correct: list[str]) -> None:
    data = question("q", "lesson", "code-test:art-1")
    for option in data["options"]:
        option["correct"] = option["key"] in correct
    with pytest.raises(ValidationError, match="exactly one correct option"):
        QuestionEntry.model_validate(data)


def test_option_keys_are_unique() -> None:
    data = question("q", "lesson", "code-test:art-1")
    data["options"][1]["key"] = "a"
    with pytest.raises(ValidationError, match="share a key"):
        QuestionEntry.model_validate(data)


def test_question_needs_two_options() -> None:
    data = question("q", "lesson", "code-test:art-1")
    data["options"] = data["options"][:1]
    with pytest.raises(ValidationError, match="at least 2"):
        QuestionEntry.model_validate(data)


def test_question_translation_is_all_or_nothing() -> None:
    data: dict[str, Any] = question("q", "lesson", "code-test:art-1")
    del data["options"][2]["text"]["fr"]
    with pytest.raises(ValidationError, match="option c has languages en"):
        QuestionEntry.model_validate(data)
