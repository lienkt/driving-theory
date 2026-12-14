"""Which official text to link (CONTEXT.md §1, ADR-004): the law exists only in FR and NL.

French, English and Vietnamese pages link to the French text; Dutch pages to the Dutch text.
The frontend shows a note when ``urlLang`` differs from the page language.
"""

from app.models import LegalProvision
from app.models.enums import Language
from app.schemas.content import LawLink

_TEXT_LANG = {
    Language.EN: Language.FR,
    Language.FR: Language.FR,
    Language.NL: Language.NL,
    Language.VI: Language.FR,
}

# How to cite each level of a provision key ("art-10.p-1.pt-3" -> "Art. 10 § 1, 3°").
_WORDS = {
    "ch": {
        Language.EN: "Chapter",
        Language.FR: "Chapitre",
        Language.NL: "Hoofdstuk",
        Language.VI: "Chương",
    },
    "s": {
        Language.EN: "Section",
        Language.FR: "Section",
        Language.NL: "Afdeling",
        Language.VI: "Mục",
    },
    "annex": {
        Language.EN: "Annex",
        Language.FR: "Annexe",
        Language.NL: "Bijlage",
        Language.VI: "Phụ lục",
    },
}


def provision_label(key: str, lang: Language) -> str:
    """A citation built from the key: "Art. 10 § 1, 3°", "Art. 2, I", "Annexe 1"."""
    label = ""
    for segment in key.split("."):
        kind, _, number = segment.partition("-")
        if kind == "art":
            label += f"Art. {number}"
        elif kind == "p":
            label += f" § {number}"
        elif kind == "pt":
            label += f", {number}°"
        elif kind == "l":
            label += f", {number})"
        elif kind == "g":
            label += f", {number.upper()}"
        else:
            words = _WORDS.get(kind)
            part = f"{words[lang]} {number}" if words else segment
            label += f", {part}" if label else part
    return label


def law_link(provision: LegalProvision, page_lang: Language) -> LawLink:
    url_lang = _TEXT_LANG[page_lang]
    act = {t.lang: t for t in provision.act.translations}
    headings = {t.lang: t.heading for t in provision.texts if t.heading}
    # The official text in the expected language, else in the other official language.
    url = next(
        (
            act[lang].official_url
            for lang in (url_lang, Language.FR, Language.NL)
            if lang in act and act[lang].official_url
        ),
        "",
    )
    title = act.get(page_lang) or act[Language.EN]
    return LawLink(
        key=f"{provision.act.key}:{provision.key}",
        act=title.title,
        article=provision_label(provision.key, page_lang),
        heading=headings.get(page_lang) or headings.get(Language.EN),
        verified=provision.verified,
        url=url or "",
        url_lang=url_lang,
    )
