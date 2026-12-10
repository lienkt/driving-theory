"""Phase 8d: the road-sign endpoints, on tests/law_sign_samples.py. Needs Postgres."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.importer import load_content
from app.main import create_app
from app.repositories.content_import import ContentImportRepository
from tests.content_samples import write_content
from tests.importer.test_sign_images import SVG
from tests.law_sign_samples import act_file, law_sign_files, lesson_link_files


@pytest.fixture
def api(db_session: Session, tmp_path: Path) -> Iterator[TestClient]:
    """The app on the test database, with the sample act, categories and signs."""
    files = law_sign_files() | lesson_link_files()
    files["signs/code-test/C.yaml"][1] |= {
        "name": {"en": "Speed limit (test)", "fr": "Limite (test)"},
        "meaning": {"en": "Placeholder **meaning**."},
        "images": [
            {
                "file": "C43-70.svg",
                "variant": "70",
                "value": "70",
                "source": "own",
                "license": "CC0-1.0",
            },
            {
                "file": "C43-50.svg",
                "variant": "default",
                "value": "50",
                "source": "own",
                "license": "CC0-1.0",
            },
        ],
    }
    files["signs/code-test/C/C43-50.svg"] = SVG
    files["signs/code-test/C/C43-70.svg"] = SVG.replace("<circle", "<rect")
    files["signs/code-test/M.yaml"][0]["images"] = [
        {
            "file": "M63.svg",
            "source": "wikimedia_commons",
            "source_url": "https://commons.wikimedia.org/wiki/File:Example.svg",
            "author": "Someone",
            "license": "CC-BY-SA-4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        }
    ]
    files["signs/code-test/M/M63.svg"] = SVG
    # A replaced federal act: its signs never get pages.
    files["law/code-old/act.yaml"] = act_file(numac="1975120109", replaced_by="code-test")
    files["law/code-old/structure.yaml"] = [{"kind": "article", "number": 1}]
    files["signs/code-old/C.yaml"] = [{"code": "C3", "defined_in": "art-1"}]
    ContentImportRepository(db_session).sync(load_content(write_content(tmp_path, files)))

    app = create_app()

    def test_session() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_session] = test_session
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def get(api: TestClient, path: str, status: int = 200) -> Any:
    response = api.get(f"/api/v1{path}")
    assert response.status_code == status, response.text
    return response.json()


def ref(
    code: str, category: str, name: str | None = None, image: str | None = None
) -> dict[str, Any]:
    slug = code.lower().replace(".", "-")
    return {"code": code, "slug": slug, "categorySlug": category, "name": name, "imagePath": image}


C43_IMAGE = "code-test/C/C43-50.svg"
M63_IMAGE = "code-test/M/M63.svg"


# --- GET /signs -----------------------------------------------------------------------


def test_catalogue_lists_categories_that_have_signs(api: TestClient) -> None:
    body = get(api, "/signs?lang=en")

    assert [(c["slug"], c["code"], c["signCount"]) for c in body["categories"]] == [
        ("c", "C", 3),
        ("m", "M", 2),
        ("p", "P", 1),
        ("traffic-light", "traffic-light", 1),
    ]
    assert body["categories"][0] == {
        "slug": "c",
        "code": "C",
        "kind": "prohibition",
        "position": 1,
        "name": "Prohibition signs",
        "contentLang": "en",
        "signCount": 3,
    }
    # The sample categories are named in English only.
    assert (body["contentLang"], body["availableLangs"]) == ("en", ["en"])


def test_catalogue_falls_back_to_english(api: TestClient) -> None:
    body = get(api, "/signs?lang=fr")
    assert body["contentLang"] == "en"
    assert body["categories"][0]["name"] == "Prohibition signs"


# --- GET /signs/{category} --------------------------------------------------------------


def test_category_lists_its_signs_in_order(api: TestClient) -> None:
    body = get(api, "/signs/c?lang=fr")

    assert (body["slug"], body["code"], body["name"], body["description"]) == (
        "c",
        "C",
        "Prohibition signs",
        None,
    )
    assert body["signs"] == [
        ref("C3", "c"),
        ref("C43", "c", "Limite (test)", C43_IMAGE),
        ref("C45", "c"),
    ]
    assert body["panels"] == [
        {
            "panel": ref("M33-P.2", "m"),
            "effect": "vehicle_category",
            "sign": None,
            "category": {"slug": "c", "code": "C", "name": "Prohibition signs"},
        }
    ]


def test_category_slug_is_the_code_in_lower_case(api: TestClient) -> None:
    assert get(api, "/signs/traffic-light?lang=en")["signs"] == [
        ref("traffic-light-red", "traffic-light", "Red light")
    ]
    get(api, "/signs/C?lang=en", 404)


@pytest.mark.parametrize("path", ["/signs/x", "/signs/law"])
def test_unknown_category(api: TestClient, path: str) -> None:
    body = get(api, f"{path}?lang=en", 404)
    assert body["error"]["message"] == "Sign category not found"


# --- GET /signs/{category}/{sign} -------------------------------------------------------


def test_sign_with_a_name_and_its_links(api: TestClient) -> None:
    body = get(api, "/signs/c/c43?lang=en")

    assert {k: body[k] for k in ("code", "slug", "name", "meaningMd", "isOfficialCode")} == {
        "code": "C43",
        "slug": "c43",
        "name": "Speed limit (test)",
        "meaningMd": "Placeholder **meaning**.",
        "isOfficialCode": True,
    }
    assert (body["contentLang"], body["availableLangs"], body["verified"]) == (
        "en",
        ["en", "fr"],
        False,
    )
    assert body["category"] == {"slug": "c", "code": "C", "name": "Prohibition signs"}
    assert [(law["role"], law["link"]["key"]) for law in body["lawReferences"]] == [
        ("defines", "code-test:art-66"),
        ("cited", "code-test:art-66.p-1.pt-3"),
    ]
    assert body["lawReferences"][1]["link"]["article"] == "Art. 66 § 1, 3°"
    assert body["endedBy"] == [ref("C45", "c")]
    assert body["similarTo"] == [ref("C45", "c")]  # written on C45, shown on both
    assert (body["ends"], body["composedOf"], body["partOf"], body["panelFor"]) == ([], [], [], [])
    # Only through its category.
    assert [(p["panel"]["code"], p["category"]["code"]) for p in body["panels"]] == [
        ("M33-P.2", "C")
    ]


def test_sign_links_the_lesson_section_of_its_category(api: TestClient) -> None:
    assert get(api, "/signs/c/c43?lang=fr")["lesson"] == {
        "chapterSlug": "gamma",
        "lessonSlug": "road-signs",
        "title": "Signaux (test)",
        "section": "Art. 66 — Interdiction (test)",
        "contentLang": "fr",
    }
    # Not translated into Dutch yet: the English lesson and its section.
    assert get(api, "/signs/c/c43?lang=nl")["lesson"] == {
        "chapterSlug": "gamma",
        "lessonSlug": "road-signs",
        "title": "Signs (test)",
        "section": "Art. 66 — Prohibition (test)",
        "contentLang": "en",
    }


def test_sign_of_a_category_without_a_lesson_section(api: TestClient) -> None:
    assert get(api, "/signs/m/m63?lang=en")["lesson"] is None


def test_sign_images_with_their_source_default_first(api: TestClient) -> None:
    images = get(api, "/signs/c/c43?lang=en")["images"]
    assert images == [
        {
            "path": C43_IMAGE,
            "variant": "default",
            "value": "50",
            "source": "own",
            "sourceUrl": None,
            "author": None,
            "license": "CC0-1.0",
            "licenseUrl": None,
        },
        {
            "path": "code-test/C/C43-70.svg",
            "variant": "70",
            "value": "70",
            "source": "own",
            "sourceUrl": None,
            "author": None,
            "license": "CC0-1.0",
            "licenseUrl": None,
        },
    ]
    m63 = get(api, "/signs/m/m63?lang=en")["images"][0]
    assert (m63["source"], m63["author"], m63["license"]) == (
        "wikimedia_commons",
        "Someone",
        "CC-BY-SA-4.0",
    )
    assert get(api, "/signs/c/c45?lang=en")["images"] == []


def test_lists_every_image_file_for_the_build(api: TestClient) -> None:
    files = get(api, "/sign-images")["images"]
    assert [(f["path"], f["mediaType"]) for f in files] == [
        ("code-test/C/C43-50.svg", "image/svg+xml"),
        ("code-test/C/C43-70.svg", "image/svg+xml"),
        ("code-test/M/M63.svg", "image/svg+xml"),
    ]
    assert all(len(f["sha256"]) == 64 for f in files)


def test_serves_an_image_file(api: TestClient) -> None:
    response = api.get(f"/api/v1/sign-images/{C43_IMAGE}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"
    assert response.content == SVG.encode()
    body = get(api, "/sign-images/code-test/C/nope.svg", 404)
    assert body["error"]["message"] == "Sign image not found"


def test_sign_falls_back_to_english_but_links_the_dutch_text(api: TestClient) -> None:
    body = get(api, "/signs/c/c43?lang=nl")
    assert (body["name"], body["contentLang"]) == ("Speed limit (test)", "en")
    assert {law["link"]["urlLang"] for law in body["lawReferences"]} == {"nl"}


def test_sign_without_a_name_is_shown_by_its_code(api: TestClient) -> None:
    body = get(api, "/signs/c/c45?lang=fr")

    assert (body["name"], body["meaningMd"]) == (None, None)
    # Nothing to translate but the category: the page counts as translated where it is.
    assert (body["contentLang"], body["availableLangs"]) == ("en", ["en"])
    assert body["ends"] == [ref("C43", "c", "Limite (test)", C43_IMAGE)]
    assert body["similarTo"] == [ref("C43", "c", "Limite (test)", C43_IMAGE)]


def test_panel_lists_where_it_may_go(api: TestClient) -> None:
    body = get(api, "/signs/m/m63?lang=en")
    assert body["panelFor"] == [
        {
            "panel": ref("M63", "m", image=M63_IMAGE),
            "effect": "label",
            "sign": ref("C3", "c"),
            "category": None,
        }
    ]
    assert get(api, "/signs/c/c3?lang=en")["panels"] == [
        body["panelFor"][0],
        {
            "panel": ref("M33-P.2", "m"),
            "effect": "vehicle_category",
            "sign": None,
            "category": {"slug": "c", "code": "C", "name": "Prohibition signs"},
        },
    ]


def test_composed_sign_and_its_parts(api: TestClient) -> None:
    assert get(api, "/signs/m/m33-p-2?lang=en")["composedOf"] == [ref("P.2", "p")]
    assert get(api, "/signs/p/p-2?lang=en")["partOf"] == [ref("M33-P.2", "m")]


def test_own_codes_are_marked(api: TestClient) -> None:
    body = get(api, "/signs/traffic-light/traffic-light-red?lang=en")
    assert (body["isOfficialCode"], body["lawReferences"]) == (False, [])


@pytest.mark.parametrize(
    "path",
    [
        "/signs/c/nope",
        "/signs/m/c43",  # the sign exists, in another category
        "/signs/x/c43",
    ],
)
def test_unknown_sign(api: TestClient, path: str) -> None:
    body = get(api, f"{path}?lang=en", 404)
    assert body["error"]["message"] == "Sign not found"


def test_lang_is_required(api: TestClient) -> None:
    for path in ["/signs", "/signs/c", "/signs/c/c43"]:
        assert get(api, path, 422)["error"]["code"] == "validation_error"


# --- GET /pages -----------------------------------------------------------------------


def test_pages_list_the_catalogue_every_category_and_every_sign(api: TestClient) -> None:
    pages = [p for p in get(api, "/pages")["pages"] if p["kind"].startswith("sign")]

    assert [
        (p["kind"], p.get("categorySlug"), p.get("signSlug"), p["availableLangs"]) for p in pages
    ] == [
        ("signs", None, None, ["en"]),
        ("sign_category", "c", None, ["en"]),
        ("sign", "c", "c3", ["en"]),
        ("sign", "c", "c43", ["en", "fr"]),
        ("sign", "c", "c45", ["en"]),
        ("sign_category", "m", None, ["en"]),
        ("sign", "m", "m63", ["en"]),
        ("sign", "m", "m33-p-2", ["en"]),
        ("sign_category", "p", None, ["en"]),
        ("sign", "p", "p-2", ["en"]),
        ("sign_category", "traffic-light", None, ["en"]),
        ("sign", "traffic-light", "traffic-light-red", ["en"]),
    ]
    assert all(p["updatedAt"] for p in pages)


def test_no_signs_means_no_sign_pages(db_session: Session, tmp_path: Path) -> None:
    files = {k: v for k, v in law_sign_files().items() if not k.startswith("signs/code-test/")}
    ContentImportRepository(db_session).sync(load_content(write_content(tmp_path, files)))
    app = create_app()
    app.dependency_overrides[get_session] = lambda: db_session
    with TestClient(app) as client:
        assert [p["kind"] for p in get(client, "/pages")["pages"]] == ["home"]
        assert get(client, "/signs?lang=en")["categories"] == []
