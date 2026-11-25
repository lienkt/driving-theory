"""The law as published: acts, their outline and wording, defined terms (ADR-004).

Outline from trafficrules.be / wegcode.be / codedelaroute.be; wording from the Moniteur
belge, which also corrects the outline (D9). The official wording exists in FR and NL only.
"""

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.chapter import SLUG_PATTERN
from app.models.enums import (
    Language,
    ProvisionKind,
    Region,
    language_type,
    provision_kind_type,
    region_type,
)
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.lesson import Lesson

# Citation key of a provision, unique within its act: kebab-case segments joined by dots,
# from the article down ("art-10", "art-10.p-1.pt-3", "art-2.g-i.pt-14", "ch-8.s-3").
PROVISION_KEY_PATTERN = "^[a-z0-9]+(-[a-z0-9]+)*([.][a-z0-9]+(-[a-z0-9]+)*)*$"


class LegalAct(TimestampMixin, Base):
    """One act: the 2024 code, the 1975 decree, later the regional codes (D8)."""

    __tablename__ = "legal_act"
    __table_args__ = (
        CheckConstraint(f"key ~ '{SLUG_PATTERN}'", name="key_kebab_case"),
        # The Belgian Official Gazette number: 10 digits, such as 2024005817.
        CheckConstraint("numac ~ '^[0-9]{10}$'", name="numac_format"),
        CheckConstraint("in_force_until > in_force_from", name="in_force_period"),
        CheckConstraint("replaced_by_id <> id", name="not_replaced_by_itself"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    key: Mapped[str] = mapped_column(Text, unique=True)
    # NULL for a federal act; otherwise the region whose code it is.
    region: Mapped[Region | None] = mapped_column(region_type)
    signed_on: Mapped[date]
    numac: Mapped[str | None] = mapped_column(Text, unique=True)
    published_on: Mapped[date | None]
    in_force_from: Mapped[date | None]
    in_force_until: Mapped[date | None]
    # RESTRICT: an act that another act replaces can't be deleted.
    replaced_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("legal_act.id", ondelete="RESTRICT")
    )
    # False until checked against the Moniteur belge (D9).
    verified: Mapped[bool] = mapped_column(server_default=false())

    translations: Mapped[list[LegalActTranslation]] = relationship(
        back_populates="act", cascade="all, delete-orphan", passive_deletes=True
    )


class LegalActTranslation(TimestampMixin, Base):
    __tablename__ = "legal_act_translation"

    act_id: Mapped[int] = mapped_column(
        ForeignKey("legal_act.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    # The official text (Moniteur belge / Justel) in this language, if it exists.
    official_url: Mapped[str | None] = mapped_column(Text)
    # Where the outline was taken from (D9).
    structure_url: Mapped[str | None] = mapped_column(Text)

    act: Mapped[LegalAct] = relationship(back_populates="translations")


class LegalProvision(TimestampMixin, Base):
    """One node of an act's outline: chapter, section, article, §, point, letter, annex."""

    __tablename__ = "legal_provision"
    __table_args__ = (
        # Target of the same-act parent key below.
        UniqueConstraint("act_id", "id"),
        UniqueConstraint("act_id", "key"),
        # Document order, so a whole act reads back with one ORDER BY.
        UniqueConstraint("act_id", "position"),
        # A parent always belongs to the same act.
        ForeignKeyConstraint(
            ["act_id", "parent_id"],
            ["legal_provision.act_id", "legal_provision.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(f"key ~ '{PROVISION_KEY_PATTERN}'", name="key_format"),
        CheckConstraint("number <> ''", name="number_not_empty"),
        CheckConstraint("parent_id <> id", name="not_its_own_parent"),
        CheckConstraint("in_force_until > in_force_from", name="in_force_period"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    act_id: Mapped[int] = mapped_column(ForeignKey("legal_act.id", ondelete="CASCADE"))
    # NULL at the top of the outline. The foreign key is the composite one above.
    parent_id: Mapped[int | None]
    kind: Mapped[ProvisionKind] = mapped_column(provision_kind_type)
    # As printed, without its symbol: "10", "2" (for § 2 or 2°), "a", "I", "72.5".
    number: Mapped[str] = mapped_column(Text)
    key: Mapped[str] = mapped_column(Text)
    position: Mapped[int]
    in_force_from: Mapped[date | None]
    in_force_until: Mapped[date | None]
    # False until checked against the Moniteur belge (D9).
    verified: Mapped[bool] = mapped_column(server_default=false())

    act: Mapped[LegalAct] = relationship()
    texts: Mapped[list[LegalProvisionText]] = relationship(
        back_populates="provision", cascade="all, delete-orphan", passive_deletes=True
    )


class LegalProvisionText(TimestampMixin, Base):
    """A provision's heading and its own official wording (children excluded), per language."""

    __tablename__ = "legal_provision_text"
    __table_args__ = (
        CheckConstraint("heading IS NOT NULL OR body IS NOT NULL", name="heading_or_body"),
        # The official wording exists in FR and NL only; English has our headings.
        CheckConstraint("lang <> 'en' OR body IS NULL", name="no_official_body_in_en"),
        CheckConstraint("body IS NULL OR source_url IS NOT NULL", name="body_has_source"),
    )

    provision_id: Mapped[int] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    heading: Mapped[str | None] = mapped_column(Text)
    body: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    retrieved_on: Mapped[date | None]

    provision: Mapped[LegalProvision] = relationship(back_populates="texts")


class ProvisionReference(TimestampMixin, Base):
    """A provision citing another provision, or another act as a whole."""

    __tablename__ = "provision_reference"
    __table_args__ = (
        UniqueConstraint("from_provision_id", "to_provision_id"),
        UniqueConstraint("from_provision_id", "to_act_id"),
        CheckConstraint("num_nonnulls(to_provision_id, to_act_id) = 1", name="one_target"),
        CheckConstraint("to_provision_id <> from_provision_id", name="not_to_itself"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    from_provision_id: Mapped[int] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="CASCADE")
    )
    to_provision_id: Mapped[int | None] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="CASCADE"), index=True
    )
    to_act_id: Mapped[int | None] = mapped_column(
        ForeignKey("legal_act.id", ondelete="CASCADE"), index=True
    )


class Term(TimestampMixin, Base):
    """A defined term, such as the 60 definitions of the 2024 code's Art. 2."""

    __tablename__ = "term"
    __table_args__ = (CheckConstraint(f"key ~ '{SLUG_PATTERN}'", name="key_kebab_case"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    key: Mapped[str] = mapped_column(Text, unique=True)
    # RESTRICT: a provision that defines a term can't be deleted.
    provision_id: Mapped[int] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="RESTRICT"), index=True
    )

    translations: Mapped[list[TermTranslation]] = relationship(
        back_populates="term", cascade="all, delete-orphan", passive_deletes=True
    )


class TermTranslation(TimestampMixin, Base):
    __tablename__ = "term_translation"

    term_id: Mapped[int] = mapped_column(
        ForeignKey("term.id", ondelete="CASCADE"), primary_key=True
    )
    lang: Mapped[Language] = mapped_column(language_type, primary_key=True)
    # The official term in FR and NL; our translation in EN.
    label: Mapped[str] = mapped_column(Text)
    # Our explanation, written from the official definition.
    definition_md: Mapped[str | None] = mapped_column(Text)

    term: Mapped[Term] = relationship(back_populates="translations")


class LessonProvision(TimestampMixin, Base):
    """A lesson citing a provision, in display order (replaced lesson_law_reference, 8b)."""

    __tablename__ = "lesson_provision"
    __table_args__ = (UniqueConstraint("lesson_id", "position"),)

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lesson.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: a provision cited by a lesson can't be deleted.
    provision_id: Mapped[int] = mapped_column(
        ForeignKey("legal_provision.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
    position: Mapped[int]

    lesson: Mapped[Lesson] = relationship(back_populates="provisions")
    provision: Mapped[LegalProvision] = relationship()


class LessonTerm(TimestampMixin, Base):
    """A defined term that a lesson explains or links to."""

    __tablename__ = "lesson_term"

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lesson.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: a term used by a lesson can't be deleted.
    term_id: Mapped[int] = mapped_column(
        ForeignKey("term.id", ondelete="RESTRICT"), primary_key=True, index=True
    )
