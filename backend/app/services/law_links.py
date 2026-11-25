"""Which official text to link (CONTEXT.md §1): the law exists only in FR and NL.

French and English pages link to the French text; Dutch pages to the Dutch text.
The frontend shows a note when ``urlLang`` differs from the page language.
"""

from app.models.enums import Language
from app.models.law import LawReference
from app.schemas.content import LawLink

_TEXT_LANG = {Language.EN: Language.FR, Language.FR: Language.FR, Language.NL: Language.NL}


def law_link(law: LawReference, page_lang: Language) -> LawLink:
    url_lang = _TEXT_LANG[page_lang]
    return LawLink(
        key=law.key,
        act=law.act,
        article=law.article,
        verified=law.verified,
        url=law.url_nl if url_lang is Language.NL else law.url_fr,
        url_lang=url_lang,
    )
