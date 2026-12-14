"""T3.3-T3.7: the read-only content API on sample content. Needs Postgres."""

from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient


def get(api: TestClient, path: str, status: int = 200) -> Any:
    response = api.get(f"/api/v1{path}")
    assert response.status_code == status, response.text
    return response.json()


def not_found(message: str) -> dict[str, Any]:
    return {"error": {"code": "not_found", "message": message, "details": None}}


# --- shared rules -----------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/chapters",
        "/chapters?lang=de",
        "/chapters/alpha?lang=EN",
        "/chapters/alpha/lessons/first",
        "/chapters/alpha/quiz?lang=",
    ],
)
def test_lang_is_required_and_checked(api: TestClient, path: str) -> None:
    body = get(api, path, 422)
    assert body["error"]["code"] == "validation_error"


# --- T3.3 GET /chapters -----------------------------------------------------------


def test_chapters_sidebar_in_french(api: TestClient) -> None:
    assert get(api, "/chapters?lang=fr") == {
        "chapters": [
            {
                "slug": "alpha",
                "position": 1,
                "title": "Alpha (fr)",
                "contentLang": "fr",
                "questionCount": 2,
                "lessons": [
                    {
                        "slug": "first",
                        "position": 1,
                        "title": "Premier",
                        "regions": [],
                        "contentLang": "fr",
                        "availableLangs": ["en", "fr"],
                    },
                    {
                        "slug": "second",
                        "position": 2,
                        "title": "Second",  # no French file: English
                        "regions": ["brussels"],
                        "contentLang": "en",
                        "availableLangs": ["en"],
                    },
                ],
            },
            {
                "slug": "beta",
                "position": 2,
                "title": "Beta",
                "contentLang": "en",
                "questionCount": 0,
                "lessons": [],
            },
        ]
    }


# --- T3.4 GET /chapters/{chapter} ---------------------------------------------------


def test_chapter_overview(api: TestClient) -> None:
    body = get(api, "/chapters/alpha?lang=en")
    assert body["title"] == "Alpha"
    assert body["description"] == "About alpha"
    assert body["contentLang"] == "en"
    assert body["availableLangs"] == ["en", "fr", "nl"]
    assert body["questionCount"] == 2
    assert [lesson["slug"] for lesson in body["lessons"]] == ["first", "second"]


def test_chapter_description_is_optional(api: TestClient) -> None:
    body = get(api, "/chapters/alpha?lang=nl")
    assert (body["title"], body["description"], body["contentLang"]) == ("Alpha (nl)", None, "nl")


def test_unknown_chapter(api: TestClient) -> None:
    assert get(api, "/chapters/nope?lang=en", 404) == not_found("Chapter not found")


# --- T3.5 GET /chapters/{chapter}/lessons/{lesson} ------------------------------------


def test_lesson_in_french(api: TestClient) -> None:
    body = get(api, "/chapters/alpha/lessons/first?lang=fr")
    assert body == {
        "slug": "first",
        "position": 1,
        "title": "Premier",
        "metaDescription": "Meta for Premier",
        "bodyMd": "Placeholder body.",
        "regions": [],
        "contentLang": "fr",
        "availableLangs": ["en", "fr"],
        "chapter": {"slug": "alpha", "title": "Alpha (fr)"},
        "lawReferences": [
            {
                "key": "code-test:art-1",
                "act": "Code test",
                "article": "Art. 1",
                "heading": "Un",
                "verified": False,
                "url": "https://example.invalid/fr/code",
                "urlLang": "fr",
            },
            {
                "key": "code-test:art-2",
                "act": "Code test",
                "article": "Art. 2",
                "heading": None,
                "verified": False,
                "url": "https://example.invalid/fr/code",
                "urlLang": "fr",
            },
        ],
    }


def test_lesson_falls_back_to_english_but_links_the_dutch_text(api: TestClient) -> None:
    body = get(api, "/chapters/alpha/lessons/first?lang=nl")
    assert (body["title"], body["contentLang"]) == ("First", "en")
    assert body["chapter"]["title"] == "Alpha (nl)"
    assert [
        (link["url"], link["urlLang"], link["act"], link["heading"])
        for link in body["lawReferences"]
    ] == [
        ("https://example.invalid/nl/code", "nl", "Testcode", "Een"),
        ("https://example.invalid/nl/code", "nl", "Testcode", None),
    ]


def test_english_lesson_links_the_french_text(api: TestClient) -> None:
    body = get(api, "/chapters/alpha/lessons/first?lang=en")
    assert {link["urlLang"] for link in body["lawReferences"]} == {"fr"}


@pytest.mark.parametrize(
    "path",
    ["/chapters/alpha/lessons/nope", "/chapters/beta/lessons/first", "/chapters/x/lessons/first"],
)
def test_unknown_lesson(api: TestClient, path: str) -> None:
    assert get(api, f"{path}?lang=en", 404) == not_found("Lesson not found")


# --- T3.6 GET /chapters/{chapter}/quiz ------------------------------------------------


def test_quiz_in_english(api: TestClient) -> None:
    body = get(api, "/chapters/alpha/quiz?lang=en")
    assert body["chapter"] == {"slug": "alpha", "title": "Alpha"}
    assert (body["contentLang"], body["availableLangs"]) == ("en", ["en"])
    first, second = body["questions"]
    assert first == {
        "key": "alpha-q1",
        "position": 1,
        "prompt": "Prompt alpha-q1 (en)",
        "explanation": "Explanation alpha-q1 (en)",
        "isSeriousFault": False,
        "regions": [],
        "options": [
            {"key": "a", "text": "Option a alpha-q1 (en)"},
            {"key": "b", "text": "Option b alpha-q1 (en)"},
            {"key": "c", "text": "Option c alpha-q1 (en)"},
        ],
        "correctOptionKey": "a",
        "lesson": {"slug": "first", "title": "First"},
        "lawReference": {
            "key": "code-test:art-1",
            "act": "Test code",
            "article": "Art. 1",
            "heading": "One",
            "verified": False,
            "url": "https://example.invalid/fr/code",
            "urlLang": "fr",
        },
    }
    assert (second["key"], second["position"], second["lesson"]["slug"]) == (
        "alpha-q2",
        2,
        "second",
    )


def test_quiz_is_all_english_unless_every_question_is_translated(api: TestClient) -> None:
    body = get(api, "/chapters/alpha/quiz?lang=fr")  # alpha-q2 has no French
    assert body["contentLang"] == "en"
    assert body["chapter"]["title"] == "Alpha (fr)"
    assert {q["prompt"] for q in body["questions"]} == {
        "Prompt alpha-q1 (en)",
        "Prompt alpha-q2 (en)",
    }
    assert body["questions"][0]["lawReference"]["urlLang"] == "fr"


@pytest.mark.parametrize(
    ("chapter", "message"), [("beta", "Quiz not found"), ("x", "Quiz not found")]
)
def test_no_quiz(api: TestClient, chapter: str, message: str) -> None:
    assert get(api, f"/chapters/{chapter}/quiz?lang=en", 404) == not_found(message)


# --- T3.7 GET /pages --------------------------------------------------------------


def test_pages_lists_every_page(api: TestClient) -> None:
    pages = get(api, "/pages")["pages"]

    assert [
        (p["kind"], p.get("chapterSlug"), p.get("lessonSlug"), p["availableLangs"]) for p in pages
    ] == [
        ("home", None, None, ["en", "fr", "nl", "vi"]),  # UI text only: every language
        ("chapter", "alpha", None, ["en", "fr", "nl"]),
        ("lesson", "alpha", "first", ["en", "fr"]),
        ("lesson", "alpha", "second", ["en"]),
        ("quiz", "alpha", None, ["en"]),
        ("chapter", "beta", None, ["en"]),  # no questions, so no quiz page
    ]
    for page in pages:
        datetime.fromisoformat(page["updatedAt"])


def test_openapi_lists_every_endpoint(api: TestClient) -> None:
    paths = get(api, "/openapi.json")["paths"]
    assert {
        path: next(iter(methods.values()))["operationId"]
        for path, methods in paths.items()
        if path != "/api/v1/health"
    } == {
        "/api/v1/chapters": "listChapters",
        "/api/v1/chapters/{chapter}": "getChapter",
        "/api/v1/chapters/{chapter}/lessons/{lesson}": "getLesson",
        "/api/v1/chapters/{chapter}/quiz": "getQuiz",
        "/api/v1/pages": "listPages",
        "/api/v1/signs": "getSignCatalogue",
        "/api/v1/signs/{category}": "getSignCategory",
        "/api/v1/signs/{category}/{sign}": "getSign",
        "/api/v1/sign-images": "listSignImages",
        "/api/v1/sign-images/{path}": "getSignImage",
        "/api/v1/tutor/ask": "askTutor",
    }
