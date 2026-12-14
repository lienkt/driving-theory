"""English fallback (CONTEXT.md §1): a missing translation is served in English."""

from collections.abc import Iterable, Mapping

from app.models.enums import Language

FALLBACK = Language.EN
_ORDER = list(Language)


def available_langs(languages: Iterable[Language]) -> list[Language]:
    """Languages in site order (en, fr, nl, vi), without duplicates."""
    present = set(languages)
    return [language for language in _ORDER if language in present]


def serve_lang(requested: Language, available: Iterable[Language]) -> Language:
    """The language actually served: the requested one if available, else English."""
    return requested if requested in set(available) else FALLBACK


def pick[T](translations: Mapping[Language, T], requested: Language) -> tuple[T, Language]:
    """Return the translation to show and its language.

    Raises LookupError if neither the requested language nor English exists; the
    importer guarantees English, so that is a bug, not a user error.
    """
    language = serve_lang(requested, translations)
    try:
        return translations[language], language
    except KeyError:
        raise LookupError(f"no {requested.value} or {FALLBACK.value} translation") from None
