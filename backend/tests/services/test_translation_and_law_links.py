"""T3.1 and T3.2: pure rules, no database."""

import pytest

from app.models import Language, LawReference
from app.services.law_links import law_link
from app.services.translation import available_langs, pick, serve_lang

EN, FR, NL = Language.EN, Language.FR, Language.NL


def test_available_langs_are_in_site_order() -> None:
    assert available_langs([NL, EN, NL]) == [EN, NL]
    assert available_langs([]) == []


@pytest.mark.parametrize(
    ("requested", "available", "served"),
    [(FR, [EN, FR], FR), (NL, [EN, FR], EN), (EN, [EN], EN)],
)
def test_serve_lang_falls_back_to_english(
    requested: Language, available: list[Language], served: Language
) -> None:
    assert serve_lang(requested, available) == served


def test_pick_returns_translation_and_its_language() -> None:
    texts = {EN: "Speed", FR: "Vitesse"}
    assert pick(texts, FR) == ("Vitesse", FR)
    assert pick(texts, NL) == ("Speed", EN)


def test_pick_without_english_is_a_bug() -> None:
    with pytest.raises(LookupError):
        pick({FR: "Vitesse"}, NL)


LAW = LawReference(
    key="k",
    act="Act",
    article="TODO: verify",
    url_fr="https://example.invalid/fr",
    url_nl="https://example.invalid/nl",
    verified=False,
)


@pytest.mark.parametrize(
    ("page", "url", "url_lang"),
    [
        (FR, "https://example.invalid/fr", FR),
        (NL, "https://example.invalid/nl", NL),
        (EN, "https://example.invalid/fr", FR),  # no English text: French, with a note
    ],
)
def test_law_link_per_page_language(page: Language, url: str, url_lang: Language) -> None:
    link = law_link(LAW, page)
    assert (link.url, link.url_lang) == (url, url_lang)
    assert (link.key, link.article, link.verified) == ("k", "TODO: verify", False)
