"""Response models for the road-sign pages (ADR-004, Phase 8d).

URLs: /{lang}/signs, /{lang}/signs/{category}, /{lang}/signs/{category}/{sign}. A category's
slug is its code in lower case ("c", "traffic-light"); a sign's slug comes from its code
("c43", "m33-p-2"). Only the signs of the federal act in force have pages.
"""

from app.models.enums import Language, PanelEffect, SignKind, SignProvisionRole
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
    law_references: list[SignLawLink]
    ends: list[SignRef]  # C45 ends C43
    ended_by: list[SignRef]
    composed_of: list[SignRef]  # Z1-C43 is made of Z1 and C43
    part_of: list[SignRef]
    similar_to: list[SignRef]  # easily confused, both ways
    # For a main sign: the panels allowed under it, directly or through its category.
    panels: list[PanelRule]
    # For a panel (category M): the signs and categories it may go under.
    panel_for: list[PanelRule]
