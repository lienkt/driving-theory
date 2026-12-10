"""The road-sign catalogue and its links to the law, lessons and questions (ADR-004).

One row per code, composed codes included (Z1-C43, M33-P.2). A sign belongs to the act
that defines it, because a code can mean different things in two acts. Lights and road
markings have no official codes: they get our own (is_official_code = false).
"""

from datetime import date

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.chapter import SLUG_PATTERN
from app.models.enums import (
    AssetSource,
    Language,
    LessonSignRole,
    PanelEffect,
    Region,
    SignKind,
    SignProvisionRole,
    SignRelationKind,
    SignShape,
    SignValueKind,
    asset_source_type,
    language_type,
    lesson_sign_role_type,
    panel_effect_type,
    regions_type,
    sign_kind_type,
    sign_provision_role_type,
    sign_relation_kind_type,
    sign_shape_type,
    sign_value_kind_type,
)
from app.models.mixins import TimestampMixin

# A sign code as the act writes it: "C43", "F34b.1", "Z1-C43", "M33-P.2", "P.8".
# Our own codes for lights and markings follow it too ("traffic-light-red").
SIGN_CODE_PATTERN = "^[A-Za-z0-9]+([.-][A-Za-z0-9]+)*$"
# A category letter ("A", "R", "M") or our own key ("traffic-light", "road-marking").
CATEGORY_CODE_PATTERN = "^([A-Z]|[a-z]+(-[a-z]+)*)$"


class SignCategory(TimestampMixin, Base):
    __tablename__ = "sign_category"
    __table_args__ = (CheckConstraint(f"code ~ '{CATEGORY_CODE_PATTERN}'", name="code_format"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    code: Mapped[str] = mapped_column(Text, unique=True)
    kind: Mapped[SignKind] = mapped_column(sign_kind_type, unique=True)
    position: Mapped[int] = mapped_column(unique=True)

    translations: Mapped[list[SignCategoryTranslation]] = relationship(
        back_populates="category", cascade="all, delete-orphan", passive_deletes=True
    )


class SignCategoryTranslation(TimestampMixin, Base):
    __tablename__ = "sign_category_translation"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("sign_category.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)

    category: Mapped[SignCategory] = relationship(back_populates="translations")


class Sign(TimestampMixin, Base):
    __tablename__ = "sign"
    __table_args__ = (
        UniqueConstraint("act_id", "code"),
        UniqueConstraint("act_id", "slug"),
        # Order in the act (our codes come after the official ones).
        UniqueConstraint("act_id", "position"),
        CheckConstraint(f"code ~ '{SIGN_CODE_PATTERN}'", name="code_format"),
        CheckConstraint(f"family ~ '{SIGN_CODE_PATTERN}'", name="family_format"),
        CheckConstraint(f"slug ~ '{SLUG_PATTERN}'", name="slug_kebab_case"),
        CheckConstraint("valid_until > valid_from", name="valid_period"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    act_id: Mapped[int] = mapped_column(ForeignKey("legal_act.id", ondelete="CASCADE"))
    # RESTRICT: a category that still has signs can't be deleted.
    category_id: Mapped[int] = mapped_column(
        ForeignKey("sign_category.id", ondelete="RESTRICT"), index=True
    )
    code: Mapped[str] = mapped_column(Text)
    # The code in URLs: "c43", "f34b-1", "z1-c43", "m33-p-2".
    slug: Mapped[str] = mapped_column(Text)
    # Shared by variants: "A1" for A1a to A1d, "F34b" for F34b.1 and F34b.2.
    family: Mapped[str | None] = mapped_column(Text)
    shape: Mapped[SignShape | None] = mapped_column(sign_shape_type)
    # What the variable part shows, if any: C43 a speed, C21 a mass, A3 a gradient.
    value_kind: Mapped[SignValueKind | None] = mapped_column(sign_value_kind_type)
    is_official_code: Mapped[bool] = mapped_column(server_default=true())
    position: Mapped[int]
    # D5: an empty list means "applies everywhere".
    regions: Mapped[list[Region]] = mapped_column(regions_type, server_default=text("'{}'"))
    valid_from: Mapped[date | None]
    valid_until: Mapped[date | None]
    # False until checked against the Moniteur belge (D9).
    verified: Mapped[bool] = mapped_column(server_default=false())

    translations: Mapped[list[SignTranslation]] = relationship(
        back_populates="sign", cascade="all, delete-orphan", passive_deletes=True
    )
    assets: Mapped[list[SignAsset]] = relationship(
        back_populates="sign", cascade="all, delete-orphan", passive_deletes=True
    )


class SignTranslation(TimestampMixin, Base):
    __tablename__ = "sign_translation"

    sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    # The official name in FR and NL; our translation in EN.
    name: Mapped[str] = mapped_column(Text)
    # Our explanation, written from the official text.
    meaning_md: Mapped[str | None] = mapped_column(Text)

    sign: Mapped[Sign] = relationship(back_populates="translations")


class SignAsset(TimestampMixin, Base):
    """One image of a sign: our own SVG or a Wikimedia Commons file (D7)."""

    __tablename__ = "sign_asset"
    __table_args__ = (
        UniqueConstraint("sign_id", "variant"),
        # Target of question_sign's composite key: an asset of that very sign.
        UniqueConstraint("sign_id", "id"),
        CheckConstraint(f"variant ~ '{SLUG_PATTERN}'", name="variant_kebab_case"),
        CheckConstraint("media_type IN ('image/svg+xml', 'image/png')", name="media_type_allowed"),
        CheckConstraint("source = 'own' OR source_url IS NOT NULL", name="external_has_url"),
        CheckConstraint("license <> ''", name="license_not_empty"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_format"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    sign_id: Mapped[int] = mapped_column(ForeignKey("sign.id", ondelete="CASCADE"))
    # "default", "70", "a": unique per sign.
    variant: Mapped[str] = mapped_column(Text)
    # The value shown, for signs with a variable part: "70", "3,5 t".
    value: Mapped[str | None] = mapped_column(Text)
    # Relative to content/: "signs/code-2024/C/C43-70.svg".
    file_path: Mapped[str] = mapped_column(Text, unique=True)
    media_type: Mapped[str] = mapped_column(Text)
    source: Mapped[AssetSource] = mapped_column(asset_source_type)
    source_url: Mapped[str | None] = mapped_column(Text)
    author: Mapped[str | None] = mapped_column(Text)
    # An SPDX identifier ("CC-BY-SA-4.0") or "public-domain".
    license: Mapped[str] = mapped_column(Text)
    license_url: Mapped[str | None] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(Text)
    # The file itself: the database is the single source of truth (D1), and the static
    # build copies images out of it (Phase 8e). sha256 is the hash of these bytes.
    data: Mapped[bytes] = mapped_column(LargeBinary)

    sign: Mapped[Sign] = relationship(back_populates="assets")


class SignRelation(TimestampMixin, Base):
    """A typed edge between two signs: ends, composed_of, equivalent_to, similar_to."""

    __tablename__ = "sign_relation"
    __table_args__ = (
        CheckConstraint("sign_id <> related_sign_id", name="not_to_itself"),
        CheckConstraint(
            "valid_until IS NULL OR kind = 'equivalent_to'", name="valid_until_only_equivalence"
        ),
        # Reverse lookups: "which sign ends C43?", "what is Z1-C43 made of?"
        Index("ix_sign_relation_related_sign_id", "related_sign_id", "kind"),
    )

    sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="CASCADE"), primary_key=True
    )
    related_sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="CASCADE"), primary_key=True
    )
    kind: Mapped[SignRelationKind] = mapped_column(sign_relation_kind_type, primary_key=True)
    # equivalent_to only: the last day the old sign still counts (Art. 85).
    valid_until: Mapped[date | None]


class PanelUse(TimestampMixin, Base):
    """A supplementary panel allowed under one sign or under a whole category."""

    __tablename__ = "panel_use"
    __table_args__ = (
        UniqueConstraint("panel_sign_id", "main_sign_id", "effect"),
        UniqueConstraint("panel_sign_id", "main_category_id", "effect"),
        CheckConstraint("num_nonnulls(main_sign_id, main_category_id) = 1", name="one_target"),
        CheckConstraint("panel_sign_id <> main_sign_id", name="not_under_itself"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    panel_sign_id: Mapped[int] = mapped_column(ForeignKey("sign.id", ondelete="CASCADE"))
    main_sign_id: Mapped[int | None] = mapped_column(
        ForeignKey("sign.id", ondelete="CASCADE"), index=True
    )
    main_category_id: Mapped[int | None] = mapped_column(
        ForeignKey("sign_category.id", ondelete="CASCADE"), index=True
    )
    effect: Mapped[PanelEffect] = mapped_column(panel_effect_type)


class SignProvision(TimestampMixin, Base):
    """A provision that defines a sign, cites it, or has a transitional rule about it."""

    __tablename__ = "sign_provision"

    sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="CASCADE"), primary_key=True
    )
    provision_id: Mapped[int] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    role: Mapped[SignProvisionRole] = mapped_column(sign_provision_role_type, primary_key=True)


class SignCategoryLesson(TimestampMixin, Base):
    """The lesson section that explains a sign category (8f).

    The catalogue follows the 2024 code while the lessons still follow the 1975 code (D8),
    so a category points at the lesson and at the article it explains (code-1975:art-66 for
    danger signs). The lesson must cite that article: the key goes through lesson_provision.
    """

    __tablename__ = "sign_category_lesson"
    __table_args__ = (
        ForeignKeyConstraint(
            ["lesson_id", "provision_id"],
            ["lesson_provision.lesson_id", "lesson_provision.provision_id"],
            ondelete="CASCADE",
        ),
        Index("ix_sign_category_lesson_lesson_provision", "lesson_id", "provision_id"),
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("sign_category.id", ondelete="CASCADE"), primary_key=True
    )
    lesson_id: Mapped[int]
    provision_id: Mapped[int]


class LessonSign(TimestampMixin, Base):
    """A sign a lesson teaches (its gallery, in order) or only mentions."""

    __tablename__ = "lesson_sign"
    __table_args__ = (UniqueConstraint("lesson_id", "position"),)

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lesson.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: a sign used by a lesson can't be deleted.
    sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    role: Mapped[LessonSignRole] = mapped_column(
        lesson_sign_role_type, server_default=LessonSignRole.TEACHES.value
    )
    position: Mapped[int]


class QuestionSign(TimestampMixin, Base):
    """A sign shown in a question's prompt, optionally as one specific image."""

    __tablename__ = "question_sign"
    __table_args__ = (
        UniqueConstraint("question_id", "position"),
        # The chosen image must be an image of this very sign.
        ForeignKeyConstraint(
            ["sign_id", "asset_id"], ["sign_asset.sign_id", "sign_asset.id"], ondelete="RESTRICT"
        ),
    )

    question_id: Mapped[int] = mapped_column(
        ForeignKey("question.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: a sign used by a question can't be deleted.
    sign_id: Mapped[int] = mapped_column(
        ForeignKey("sign.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    asset_id: Mapped[int | None]
    position: Mapped[int]
