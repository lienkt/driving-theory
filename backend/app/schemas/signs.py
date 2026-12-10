"""Response models for the road-sign pages (ADR-004, Phase 8d).

URLs: /{lang}/signs, /{lang}/signs/{category}, /{lang}/signs/{category}/{sign}. A category's
slug is its code in lower case ("c", "traffic-light"); a sign's slug comes from its code
("c43", "m33-p-2"). Only the signs of the federal act in force have pages.
"""

from app.models.enums import AssetSource, Language, PanelEffect, SignKind, SignProvisionRole
from app.schemas.base import ApiModel
from app.schemas.content import LawLink


class SignCategoryRef(ApiModel):
    slug: str
    code: str
    name: str


class SignRef(ApiModel):
    """A link to a sign page. ``name`` is None until the sign's name is written."""

    code: str
    slug: str
    category_slug: str
    name: str | None
    image_path: str | None = None  # the sign's first image (SignImage.path), if it has one


class SignImage(ApiModel):
    """One picture of a sign, with what its licence asks us to show (D7)."""

    # "code-2024/C/C43-50.svg". The site serves it at /sign-images/<path>; the API at
    # /api/v1/sign-images/<path>, which the build copies from.
    path: str
    variant: str
    value: str | None  # the value shown on a sign with a variable part ("50")
    source: AssetSource  # own or wikimedia_commons
    source_url: str | None
    author: str | None
    license: str
    license_url: str | None


class PanelRule(ApiModel):
    """A supplementary panel allowed under one sign or under a whole category."""

    panel: SignRef
    effect: PanelEffect
    # Exactly one of these is set: the sign or the category the panel goes under.
    sign: SignRef | None = None
    category: SignCategoryRef | None = None


class SignLawLink(ApiModel):
    role: SignProvisionRole  # defines, cited or transitional
    link: LawLink


class SignLessonLink(ApiModel):
    """The section of our lesson that explains the sign's category (8f)."""

    chapter_slug: str
    lesson_slug: str
    title: str  # the lesson's title
    # Its "Art. 66 — Danger signs" heading; the page makes the heading's anchor from it.
    # None if the lesson lost the heading since the import checked it.
    section: str | None
    content_lang: Language  # the lesson's language: English until it is translated


# --- GET /signs -----------------------------------------------------------------------


class SignCategorySummary(ApiModel):
    slug: str
    code: str
    kind: SignKind
    position: int
    name: str
    content_lang: Language
    sign_count: int


class SignCatalogue(ApiModel):
    content_lang: Language
    available_langs: list[Language]
    categories: list[SignCategorySummary]


# --- GET /signs/{category} --------------------------------------------------------------


class SignCategoryDetail(ApiModel):
    slug: str
    code: str
    kind: SignKind
    name: str
    description: str | None
    content_lang: Language
    available_langs: list[Language]
    signs: list[SignRef]
    # Panels allowed under every sign of this category.
    panels: list[PanelRule]


# --- GET /signs/{category}/{sign} -------------------------------------------------------


class SignDetail(ApiModel):
    code: str
    slug: str
    name: str | None  # None until written: the page then shows only the code
    meaning_md: str | None
    is_official_code: bool  # false for our own codes (lights, road markings)
    verified: bool  # false until checked against the Moniteur belge (D9)
    content_lang: Language
    available_langs: list[Language]
    category: SignCategoryRef
    images: list[SignImage]  # the default image first
    law_references: list[SignLawLink]
    lesson: SignLessonLink | None  # None when no lesson explains the category yet
    ends: list[SignRef]  # C45 ends C43
    ended_by: list[SignRef]
    composed_of: list[SignRef]  # Z1-C43 is made of Z1 and C43
    part_of: list[SignRef]
    similar_to: list[SignRef]  # easily confused, both ways
    # For a main sign: the panels allowed under it, directly or through its category.
    panels: list[PanelRule]
    # For a panel (category M): the signs and categories it may go under.
    panel_for: list[PanelRule]


# --- GET /sign-images -------------------------------------------------------------------


class SignImageFile(ApiModel):
    path: str
    media_type: str
    sha256: str  # of the file, so the build can check what it copied


class SignImageList(ApiModel):
    images: list[SignImageFile]
