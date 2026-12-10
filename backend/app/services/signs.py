"""The road-sign pages (ADR-004, Phase 8d): catalogue, one page per category, one per sign.

Only the signs of the federal act in force get pages. A sign whose name isn't written yet
is shown by its code; its page then holds nothing to translate but the category name, so it
counts as translated wherever its category is.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import chain
from typing import Protocol

from app.core.lesson_sections import article_section
from app.models import (
    Language,
    PanelEffect,
    PanelUse,
    Sign,
    SignAsset,
    SignCategory,
    SignRelationKind,
)
from app.models.mixins import TimestampMixin
from app.repositories.signs import SignRepository
from app.schemas.content import PageEntry, PageKind
from app.schemas.signs import (
    PanelRule,
    SignCatalogue,
    SignCategoryDetail,
    SignCategoryRef,
    SignCategorySummary,
    SignDetail,
    SignImage,
    SignImageFile,
    SignImageList,
    SignLawLink,
    SignLessonLink,
    SignRef,
)
from app.services.errors import NotFoundError
from app.services.law_links import law_link
from app.services.translation import available_langs, pick, serve_lang

_EFFECT_ORDER = list(PanelEffect)
# sign_asset.file_path is relative to content/; image paths in the API start below signs/.
_IMAGE_ROOT = "signs/"


def image_path(asset: SignAsset) -> str:
    """ "signs/code-2024/C/C43-50.svg" -> "code-2024/C/C43-50.svg"."""
    return asset.file_path.removeprefix(_IMAGE_ROOT)


def _images(sign: Sign) -> list[SignAsset]:
    """The default image first, then the others in the order they were added."""
    return sorted(sign.assets, key=lambda asset: (asset.variant != "default", asset.id))


def category_slug(category: SignCategory) -> str:
    """The category in URLs: its code in lower case ("c", "traffic-light")."""
    return category.code.lower()


@dataclass(frozen=True)
class _Catalogue:
    """Everything the pages share: categories with signs, and the act's signs."""

    categories: dict[int, SignCategory]  # only those with signs, in order
    signs: Sequence[Sign]  # in the act's order
    signs_by_id: dict[int, Sign]

    def signs_of(self, category: SignCategory) -> list[Sign]:
        return [sign for sign in self.signs if sign.category_id == category.id]

    def category_by_slug(self, slug: str) -> SignCategory | None:
        return next((c for c in self.categories.values() if category_slug(c) == slug), None)


class SignService:
    def __init__(self, repository: SignRepository) -> None:
        self.repository = repository

    # --- responses ----------------------------------------------------------------

    def get_catalogue(self, lang: Language) -> SignCatalogue:
        catalogue = self._catalogue()
        categories = list(catalogue.categories.values())
        langs = _shared_langs(categories)
        content_lang = serve_lang(lang, langs)
        return SignCatalogue(
            content_lang=content_lang,
            available_langs=langs,
            categories=[
                self._category_summary(category, len(catalogue.signs_of(category)), content_lang)
                for category in categories
            ],
        )

    def get_category(self, slug: str, lang: Language) -> SignCategoryDetail:
        catalogue = self._catalogue()
        category = catalogue.category_by_slug(slug)
        if category is None:
            raise NotFoundError("Sign category not found")
        translation, content_lang = pick(_by_lang(category.translations), lang)
        rules = self.repository.panel_uses(None, category.id)
        return SignCategoryDetail(
            slug=category_slug(category),
            code=category.code,
            kind=category.kind,
            name=translation.name,
            description=translation.description,
            content_lang=content_lang,
            available_langs=_category_langs(category),
            signs=[_sign_ref(sign, category, lang) for sign in catalogue.signs_of(category)],
            panels=self._panel_rules(catalogue, rules, lang),
        )

    def get_sign(self, category: str, slug: str, lang: Language) -> SignDetail:
        catalogue = self._catalogue()
        sign_category = catalogue.category_by_slug(category)
        sign = next(
            (
                s
                for s in (catalogue.signs_of(sign_category) if sign_category else [])
                if s.slug == slug
            ),
            None,
        )
        if sign_category is None or sign is None:
            raise NotFoundError("Sign not found")

        langs = _sign_langs(sign, sign_category)
        name: str | None = None
        meaning: str | None = None
        content_lang = serve_lang(lang, langs)
        if sign.translations:
            translation, content_lang = pick(_by_lang(sign.translations), lang)
            name, meaning = translation.name, translation.meaning_md

        related = self._relations(catalogue, sign, lang)
        rules = self.repository.panel_uses(sign.id, sign.category_id)
        return SignDetail(
            code=sign.code,
            slug=sign.slug,
            name=name,
            meaning_md=meaning,
            is_official_code=sign.is_official_code,
            verified=sign.verified,
            content_lang=content_lang,
            available_langs=langs,
            category=_category_ref(sign_category, lang),
            images=[
                SignImage(
                    path=image_path(asset),
                    variant=asset.variant,
                    value=asset.value,
                    source=asset.source,
                    source_url=asset.source_url,
                    author=asset.author,
                    license=asset.license,
                    license_url=asset.license_url,
                )
                for asset in _images(sign)
            ],
            # The page's language decides the law text, even when the sign falls back.
            law_references=[
                SignLawLink(role=role, link=law_link(provision, lang))
                for role, provision in self.repository.provisions(sign.id)
            ],
            lesson=self._lesson_link(sign.category_id, lang),
            ends=related[SignRelationKind.ENDS, True],
            ended_by=related[SignRelationKind.ENDS, False],
            composed_of=related[SignRelationKind.COMPOSED_OF, True],
            part_of=related[SignRelationKind.COMPOSED_OF, False],
            similar_to=related[SignRelationKind.SIMILAR_TO, True],
            panels=self._panel_rules(
                catalogue,
                [r for r in rules if r.main_sign_id == sign.id]
                + [r for r in rules if r.main_category_id == sign.category_id],
                lang,
            ),
            panel_for=self._panel_rules(
                catalogue, [r for r in rules if r.panel_sign_id == sign.id], lang
            ),
        )

    def list_images(self) -> SignImageList:
        return SignImageList(
            images=[
                SignImageFile(path=path.removeprefix(_IMAGE_ROOT), media_type=media, sha256=sha)
                for path, media, sha in self.repository.image_files()
            ]
        )

    def get_image(self, path: str) -> tuple[bytes, str]:
        found = self.repository.image_file(_IMAGE_ROOT + path)
        if found is None:
            raise NotFoundError("Sign image not found")
        return found

    def pages(self) -> list[PageEntry]:
        """The catalogue, then each category followed by its signs. None without signs."""
        catalogue = self._catalogue()
        categories = list(catalogue.categories.values())
        if not categories:
            return []
        pages = [
            PageEntry(
                kind=PageKind.SIGNS,
                available_langs=_shared_langs(categories),
                updated_at=max(
                    _stamps(chain.from_iterable(_category_rows(c) for c in categories)),
                    default=datetime.min,
                ),
            )
        ]
        for category in categories:
            signs = catalogue.signs_of(category)
            pages.append(
                PageEntry(
                    kind=PageKind.SIGN_CATEGORY,
                    category_slug=category_slug(category),
                    available_langs=_category_langs(category),
                    updated_at=max(
                        _stamps(
                            chain(
                                _category_rows(category),
                                signs,
                                chain.from_iterable(s.translations for s in signs),
                            )
                        )
                    ),
                )
            )
            pages += [
                PageEntry(
                    kind=PageKind.SIGN,
                    category_slug=category_slug(category),
                    sign_slug=sign.slug,
                    available_langs=_sign_langs(sign, category),
                    updated_at=max(
                        _stamps(chain([sign], sign.translations, _category_rows(category)))
                    ),
                )
                for sign in signs
            ]
        return pages

    # --- helpers ----------------------------------------------------------------------

    def _catalogue(self) -> _Catalogue:
        act = self.repository.current_act()
        signs = self.repository.signs(act.id) if act else []
        used = {sign.category_id for sign in signs}
        categories = {c.id: c for c in self.repository.categories() if c.id in used}
        return _Catalogue(categories, signs, {sign.id: sign for sign in signs})

    def _lesson_link(self, category_id: int, lang: Language) -> SignLessonLink | None:
        found = self.repository.category_lesson(category_id)
        if found is None:
            return None
        lesson, provision = found
        translation, content_lang = pick(_by_lang(lesson.translations), lang)
        return SignLessonLink(
            chapter_slug=lesson.chapter.slug,
            lesson_slug=lesson.slug,
            title=translation.title,
            section=article_section(translation.body_md, provision.number),
            content_lang=content_lang,
        )

    @staticmethod
    def _category_summary(
        category: SignCategory, sign_count: int, lang: Language
    ) -> SignCategorySummary:
        translation, content_lang = pick(_by_lang(category.translations), lang)
        return SignCategorySummary(
            slug=category_slug(category),
            code=category.code,
            kind=category.kind,
            position=category.position,
            name=translation.name,
            content_lang=content_lang,
            sign_count=sign_count,
        )

    def _relations(
        self, catalogue: _Catalogue, sign: Sign, lang: Language
    ) -> dict[tuple[SignRelationKind, bool], list[SignRef]]:
        """(kind, outgoing) -> related signs in the act's order. similar_to goes both ways."""
        found: dict[tuple[SignRelationKind, bool], set[int]] = {
            (kind, outgoing): set()
            for kind in (
                SignRelationKind.ENDS,
                SignRelationKind.COMPOSED_OF,
                SignRelationKind.SIMILAR_TO,
            )
            for outgoing in (True, False)
        }
        for relation in self.repository.relations(sign.id):
            outgoing = relation.sign_id == sign.id
            other = relation.related_sign_id if outgoing else relation.sign_id
            if relation.kind is SignRelationKind.SIMILAR_TO:
                outgoing = True
            key = (relation.kind, outgoing)
            if key in found and other in catalogue.signs_by_id:
                found[key].add(other)
        return {
            key: [
                _sign_ref(s, catalogue.categories[s.category_id], lang)
                for s in sorted((catalogue.signs_by_id[i] for i in ids), key=lambda s: s.position)
            ]
            for key, ids in found.items()
        }

    @staticmethod
    def _panel_rules(
        catalogue: _Catalogue, rules: Iterable[PanelUse], lang: Language
    ) -> list[PanelRule]:
        """Rules under one sign first, then rules under a category; then by panel, target
        and effect. Rules with a panel outside the act are left out."""

        def ref(sign_id: int) -> SignRef:
            sign = catalogue.signs_by_id[sign_id]
            return _sign_ref(sign, catalogue.categories[sign.category_id], lang)

        def order(rule: PanelUse) -> tuple[bool, int, int, int]:
            target = (
                catalogue.signs_by_id[rule.main_sign_id].position
                if rule.main_sign_id is not None
                else catalogue.categories[rule.main_category_id or 0].position
            )
            panel = catalogue.signs_by_id[rule.panel_sign_id].position
            return rule.main_sign_id is None, panel, target, _EFFECT_ORDER.index(rule.effect)

        known = [
            rule
            for rule in {rule.id: rule for rule in rules}.values()
            if rule.panel_sign_id in catalogue.signs_by_id
            and (
                rule.main_sign_id in catalogue.signs_by_id
                or rule.main_category_id in catalogue.categories
            )
        ]
        return [
            PanelRule(
                panel=ref(rule.panel_sign_id),
                effect=rule.effect,
                sign=ref(rule.main_sign_id) if rule.main_sign_id is not None else None,
                category=(
                    _category_ref(catalogue.categories[rule.main_category_id], lang)
                    if rule.main_category_id is not None
                    else None
                ),
            )
            for rule in sorted(known, key=order)
        ]


class _HasLang(Protocol):
    @property
    def lang(self) -> Language: ...


def _by_lang[T: _HasLang](translations: Iterable[T]) -> dict[Language, T]:
    return {t.lang: t for t in translations}


def _category_langs(category: SignCategory) -> list[Language]:
    return available_langs(t.lang for t in category.translations)


def _shared_langs(categories: Sequence[SignCategory]) -> list[Language]:
    """Languages every category is named in (all of them when there is no category)."""
    sets = [set(_category_langs(c)) for c in categories]
    return available_langs(set.intersection(*sets) if sets else Language)


def _sign_langs(sign: Sign, category: SignCategory) -> list[Language]:
    if sign.translations:
        return available_langs(t.lang for t in sign.translations)
    return _category_langs(category)


def _category_ref(category: SignCategory, lang: Language) -> SignCategoryRef:
    translation, _ = pick(_by_lang(category.translations), lang)
    return SignCategoryRef(slug=category_slug(category), code=category.code, name=translation.name)


def _sign_ref(sign: Sign, category: SignCategory, lang: Language) -> SignRef:
    name = pick(_by_lang(sign.translations), lang)[0].name if sign.translations else None
    images = _images(sign)
    return SignRef(
        code=sign.code,
        slug=sign.slug,
        category_slug=category_slug(category),
        name=name,
        image_path=image_path(images[0]) if images else None,
    )


def _category_rows(category: SignCategory) -> Iterable[TimestampMixin]:
    return chain([category], category.translations)


def _stamps(rows: Iterable[TimestampMixin]) -> Iterable[datetime]:
    return (row.updated_at for row in rows)
