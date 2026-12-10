"""Pydantic models for content/law/ and content/signs/ (ADR-004).

Field names follow the data model (CONTEXT.md §3). Keys, positions and slugs are never
written by hand: the reader derives them from the outline and from list order.
"""

from datetime import date
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints, model_validator

from app.importer.schemas import (
    HttpsUrl,
    Key,
    NonEmpty,
    OptionalTranslated,
    ProvisionRef,
    Regions,
    Slug,
    Translated,
)
from app.models.enums import (
    AssetSource,
    Language,
    PanelEffect,
    ProvisionKind,
    Region,
    SignKind,
    SignShape,
    SignValueKind,
)
from app.models.legal import PROVISION_KEY_PATTERN
from app.models.sign import CATEGORY_CODE_PATTERN, SIGN_CODE_PATTERN


class LawContentModel(BaseModel):
    """Same rules as schemas.ContentModel: unknown fields are errors, values are frozen.
    It subclasses BaseModel directly so that ruff sees a Pydantic model (RUF012)."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _number_as_text(value: Any) -> Any:
    """YAML reads 10 or 2024005817 as numbers; in these files they are text."""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return value


Text = Annotated[NonEmpty, BeforeValidator(_number_as_text)]
Numac = Annotated[str, BeforeValidator(_number_as_text), StringConstraints(pattern=r"^[0-9]{10}$")]
SignCode = Annotated[str, StringConstraints(pattern=SIGN_CODE_PATTERN)]
CategoryCode = Annotated[str, StringConstraints(pattern=CATEGORY_CODE_PATTERN)]
ProvisionKey = Annotated[str, StringConstraints(pattern=PROVISION_KEY_PATTERN)]
Urls = dict[Language, HttpsUrl]


def _no_repeats(values: list[str], name: str) -> None:
    if len(set(values)) != len(values):
        raise ValueError(f"{name} lists the same value twice")


# --- content/law/<act>/act.yaml ---------------------------------------------------------


class ActFile(LawContentModel):
    region: Region | None = None  # leave out for a federal act
    signed_on: date
    numac: Numac | None = None
    published_on: date | None = None  # in the Moniteur belge
    in_force_from: date | None = None
    in_force_until: date | None = None  # the last day it applies
    replaced_by: Key | None = None
    verified: bool = False  # only the owner sets this to true (D9)
    title: Translated
    official_url: Urls = {}  # the official text (Moniteur belge / Justel), per language
    structure_url: Urls = {}  # where the outline was taken from (D9)

    @model_validator(mode="after")
    def _check(self) -> ActFile:
        if (
            self.in_force_from is not None
            and self.in_force_until is not None
            and self.in_force_until <= self.in_force_from
        ):
            raise ValueError("in_force_until must be after in_force_from")
        for name in ("official_url", "structure_url"):
            extra = set(getattr(self, name)) - set(self.title)
            if extra:
                languages = ", ".join(sorted(extra))
                raise ValueError(f"{name} has a language without a title: {languages}")
        return self


# --- content/law/<act>/structure.yaml ---------------------------------------------------


class ProvisionEntry(LawContentModel):
    """One node of the outline, in document order. The key is derived (ADR-004)."""

    kind: ProvisionKind
    number: Text  # as printed, without its symbol: "10", "2" for § 2 or 2°, "a", "I"
    heading: OptionalTranslated = {}
    verified: bool = False  # only the owner sets this to true (D9)
    children: list[ProvisionEntry] = []


# --- content/signs/categories.yaml ------------------------------------------------------


class SignCategoryEntry(LawContentModel):
    code: CategoryCode
    kind: SignKind
    name: Translated
    description: OptionalTranslated = {}


# --- content/signs/lesson-links.yaml (8f) ---------------------------------------------------


class CategoryLessonEntry(LawContentModel):
    """Where our lessons explain a sign category: the lesson, and the article of its outline
    whose section covers the category ("code-1975:art-66" for danger signs)."""

    category: CategoryCode
    chapter: Slug
    lesson: Slug
    provision: ProvisionRef


# --- content/signs/<act>/<category>.yaml ------------------------------------------------


class PanelTarget(LawContentModel):
    """Where a supplementary panel may go: under one sign, or under a whole category."""

    sign: SignCode | None = None
    category: CategoryCode | None = None
    effect: PanelEffect

    @model_validator(mode="after")
    def _one_target(self) -> PanelTarget:
        if (self.sign is None) == (self.category is None):
            raise ValueError("give exactly one of sign or category")
        return self


# A file next to the category's YAML: content/signs/<act>/<category>/<file>.
ImageFile = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(svg|png)$")]


class SignImageEntry(LawContentModel):
    """One picture of a sign (D7): our own drawing or a Wikimedia Commons file."""

    variant: Key = "default"  # "default", "50", "a": unique per sign
    value: Text | None = None  # the value shown, for signs with a variable part ("50")
    file: ImageFile
    source: AssetSource
    source_url: HttpsUrl | None = None  # required unless the drawing is our own
    author: NonEmpty | None = None
    license: NonEmpty  # an SPDX identifier ("CC0-1.0", "CC-BY-SA-4.0") or "public-domain"
    license_url: HttpsUrl | None = None

    @model_validator(mode="after")
    def _check(self) -> SignImageEntry:
        if self.source is not AssetSource.OWN and self.source_url is None:
            raise ValueError("an image that isn't our own needs source_url")
        return self


class SignEntry(LawContentModel):
    """One sign, in the act's order. Its slug and position are derived."""

    code: SignCode
    family: SignCode | None = None
    shape: SignShape | None = None
    value_kind: SignValueKind | None = None
    regions: Regions = []
    valid_from: date | None = None
    valid_until: date | None = None
    verified: bool = False  # only the owner sets this to true (D9)
    name: OptionalTranslated = {}  # the official name in FR and NL, ours in EN
    meaning: OptionalTranslated = {}  # our explanation (Markdown)
    defined_in: ProvisionKey | None = None
    cited_in: list[ProvisionKey] = []
    transitional_in: list[ProvisionKey] = []
    ends: list[SignCode] = []
    composed_of: list[SignCode] = []
    similar_to: list[SignCode] = []
    panel_for: list[PanelTarget] = []
    images: list[SignImageEntry] = []  # the first is the one shown in lists

    @model_validator(mode="after")
    def _check(self) -> SignEntry:
        for name in ("cited_in", "transitional_in", "ends", "composed_of", "similar_to"):
            _no_repeats(getattr(self, name), name)
        _no_repeats([image.variant for image in self.images], "images (variant)")
        _no_repeats([image.file for image in self.images], "images (file)")
        if (
            self.valid_from is not None
            and self.valid_until is not None
            and self.valid_until <= self.valid_from
        ):
            raise ValueError("valid_until must be after valid_from")
        if set(self.meaning) - set(self.name):
            raise ValueError("meaning has a language without a name")
        if self.code in {*self.ends, *self.composed_of, *self.similar_to}:
            raise ValueError("a sign cannot refer to itself")
        if self.verified and (
            {Language.EN, Language.FR, Language.NL} - set(self.name) or self.defined_in is None
        ):
            raise ValueError("a verified sign needs a name in en, fr and nl, and defined_in")
        return self
