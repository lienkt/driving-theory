"""T3.1 and T3.2: pure rules, no database."""

import pytest

from app.models import Language, LegalAct, LegalActTranslation, LegalProvision, LegalProvisionText
from app.services.law_links import law_link, provision_label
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


def cited_provision(key: str = "art-10") -> LegalProvision:
    """In memory only: an act with titles and official URLs, and a provision with headings."""
    act = LegalAct(
        key="code-test",
        translations=[
            LegalActTranslation(lang=EN, title="Test code"),
            LegalActTranslation(
                lang=FR, title="Code test", official_url="https://example.invalid/fr"
            ),
            LegalActTranslation(
                lang=NL, title="Testcode", official_url="https://example.invalid/nl"
            ),
        ],
    )
    return LegalProvision(
        key=key,
        verified=False,
        act=act,
        texts=[
            LegalProvisionText(lang=EN, heading="Adapted speed"),
            LegalProvisionText(lang=FR, heading="Vitesse adaptée"),
        ],
    )


@pytest.mark.parametrize(
    ("page", "url", "url_lang", "act", "heading"),
    [
        (FR, "https://example.invalid/fr", FR, "Code test", "Vitesse adaptée"),
        (NL, "https://example.invalid/nl", NL, "Testcode", "Adapted speed"),  # heading falls back
        (EN, "https://example.invalid/fr", FR, "Test code", "Adapted speed"),  # French text, note
    ],
)
def test_law_link_per_page_language(
    page: Language, url: str, url_lang: Language, act: str, heading: str
) -> None:
    link = law_link(cited_provision(), page)
    assert (link.url, link.url_lang, link.act, link.heading) == (url, url_lang, act, heading)
    assert (link.key, link.article, link.verified) == ("code-test:art-10", "Art. 10", False)


@pytest.mark.parametrize(
    ("key", "lang", "label"),
    [
        ("art-10", EN, "Art. 10"),
        ("art-10.p-1.pt-3", EN, "Art. 10 § 1, 3°"),
        ("art-10.p-2.pt-1.l-b", FR, "Art. 10 § 2, 1°, b)"),
        ("art-2.g-i", NL, "Art. 2, I"),
        ("annex-1", FR, "Annexe 1"),
        ("ch-8.s-3", NL, "Hoofdstuk 8, Afdeling 3"),
    ],
)
def test_provision_labels(key: str, lang: Language, label: str) -> None:
    assert provision_label(key, lang) == label
