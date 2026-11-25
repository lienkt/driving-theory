"""law_structure_and_sign_catalogue: the law as a structure and a road-sign catalogue (ADR-004)

Revision ID: 10ad45fe0a4d
Revises: 3485a01b453b
Create Date: 2026-11-25 15:53:13.306866

Phase 8a, purely additive: 19 new tables, and two optional columns
(question.provision_id, option.sign_asset_id). Existing tables and rows are unchanged.

Reviewed by hand after autogenerate: the nine new enum types are created once up front
(columns use create_type=False) and dropped at the end of downgrade(). The existing
`language` and `region` types are reused, never created again.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "10ad45fe0a4d"
down_revision: str | Sequence[str] | None = "3485a01b453b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Created by 3485a01b453b: reused here, never created again.
LANGUAGE = postgresql.ENUM("en", "fr", "nl", name="language", create_type=False)
REGION = postgresql.ENUM("brussels", "flanders", "wallonia", name="region", create_type=False)

# New in this revision (values as in app/models/enums.py): created once in upgrade(),
# dropped at the end of downgrade().
NEW_ENUMS: dict[str, tuple[str, ...]] = {
    "provision_kind": (
        "chapter",
        "section",
        "article",
        "group",
        "paragraph",
        "point",
        "letter",
        "annex",
    ),
    "sign_kind": (
        "danger",
        "priority",
        "prohibition",
        "mandatory",
        "stopping_parking",
        "information",
        "special_rules",
        "zonal",
        "supplementary_panel",
        "panel_symbol",
        "information_symbol",
        "vehicle_sign",
        "traffic_light",
        "road_marking",
    ),
    "sign_shape": (
        "triangle",
        "inverted_triangle",
        "circle",
        "octagon",
        "square",
        "rectangle",
        "diamond",
        "other",
    ),
    "sign_value_kind": (
        "speed",
        "mass",
        "axle_load",
        "length",
        "width",
        "height",
        "gradient",
        "distance",
        "time",
        "count",
        "text",
    ),
    "sign_relation_kind": ("ends", "composed_of", "equivalent_to", "similar_to"),
    "panel_effect": (
        "distance",
        "time_period",
        "vehicle_category",
        "exception",
        "scope",
        "priority_route",
        "label",
        "repetition",
    ),
    "sign_provision_role": ("defines", "cited", "transitional"),
    "lesson_sign_role": ("teaches", "mentions"),
    "asset_source": ("own", "wikimedia_commons"),
}


def _enum(name: str) -> postgresql.ENUM:
    return postgresql.ENUM(*NEW_ENUMS[name], name=name, create_type=False)


def upgrade() -> None:
    """Upgrade schema."""
    for name, values in NEW_ENUMS.items():
        labels = ", ".join(f"'{value}'" for value in values)
        op.execute(f"CREATE TYPE {name} AS ENUM ({labels})")
    op.create_table(
        "legal_act",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("region", REGION, nullable=True),
        sa.Column("signed_on", sa.Date(), nullable=False),
        sa.Column("numac", sa.Text(), nullable=True),
        sa.Column("published_on", sa.Date(), nullable=True),
        sa.Column("in_force_from", sa.Date(), nullable=True),
        sa.Column("in_force_until", sa.Date(), nullable=True),
        sa.Column("replaced_by_id", sa.Integer(), nullable=True),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "key ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_legal_act_key_kebab_case")
        ),
        sa.CheckConstraint("numac ~ '^[0-9]{10}$'", name=op.f("ck_legal_act_numac_format")),
        sa.CheckConstraint(
            "in_force_until > in_force_from", name=op.f("ck_legal_act_in_force_period")
        ),
        sa.CheckConstraint(
            "replaced_by_id <> id", name=op.f("ck_legal_act_not_replaced_by_itself")
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_id"],
            ["legal_act.id"],
            name=op.f("fk_legal_act_replaced_by_id_legal_act"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_legal_act")),
        sa.UniqueConstraint("key", name=op.f("uq_legal_act_key")),
        sa.UniqueConstraint("numac", name=op.f("uq_legal_act_numac")),
    )
    op.create_table(
        "sign_category",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column(
            "kind",
            _enum("sign_kind"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "code ~ '^([A-Z]|[a-z]+(-[a-z]+)*)$'", name=op.f("ck_sign_category_code_format")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sign_category")),
        sa.UniqueConstraint("code", name=op.f("uq_sign_category_code")),
        sa.UniqueConstraint("kind", name=op.f("uq_sign_category_kind")),
        sa.UniqueConstraint("position", name=op.f("uq_sign_category_position")),
    )
    op.create_table(
        "legal_act_translation",
        sa.Column("act_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("official_url", sa.Text(), nullable=True),
        sa.Column("structure_url", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["act_id"],
            ["legal_act.id"],
            name=op.f("fk_legal_act_translation_act_id_legal_act"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("act_id", "lang", name=op.f("pk_legal_act_translation")),
    )
    op.create_table(
        "legal_provision",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("act_id", sa.Integer(), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column(
            "kind",
            _enum("provision_kind"),
            nullable=False,
        ),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("in_force_from", sa.Date(), nullable=True),
        sa.Column("in_force_until", sa.Date(), nullable=True),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "key ~ '^[a-z0-9]+(-[a-z0-9]+)*([.][a-z0-9]+(-[a-z0-9]+)*)*$'",
            name=op.f("ck_legal_provision_key_format"),
        ),
        sa.CheckConstraint("number <> ''", name=op.f("ck_legal_provision_number_not_empty")),
        sa.CheckConstraint(
            "in_force_until > in_force_from", name=op.f("ck_legal_provision_in_force_period")
        ),
        sa.CheckConstraint("parent_id <> id", name=op.f("ck_legal_provision_not_its_own_parent")),
        sa.ForeignKeyConstraint(
            ["act_id", "parent_id"],
            ["legal_provision.act_id", "legal_provision.id"],
            name=op.f("fk_legal_provision_act_id_legal_provision"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["act_id"],
            ["legal_act.id"],
            name=op.f("fk_legal_provision_act_id_legal_act"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_legal_provision")),
        sa.UniqueConstraint("act_id", "id", name=op.f("uq_legal_provision_act_id_id")),
        sa.UniqueConstraint("act_id", "key", name=op.f("uq_legal_provision_act_id_key")),
        sa.UniqueConstraint("act_id", "position", name=op.f("uq_legal_provision_act_id_position")),
    )
    op.create_table(
        "sign",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("act_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False),
        sa.Column("family", sa.Text(), nullable=True),
        sa.Column(
            "shape",
            _enum("sign_shape"),
            nullable=True,
        ),
        sa.Column(
            "value_kind",
            _enum("sign_value_kind"),
            nullable=True,
        ),
        sa.Column("is_official_code", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "regions",
            postgresql.ARRAY(REGION),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "code ~ '^[A-Za-z0-9]+([.-][A-Za-z0-9]+)*$'", name=op.f("ck_sign_code_format")
        ),
        sa.CheckConstraint(
            "family ~ '^[A-Za-z0-9]+([.-][A-Za-z0-9]+)*$'", name=op.f("ck_sign_family_format")
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_sign_slug_kebab_case")
        ),
        sa.CheckConstraint("valid_until > valid_from", name=op.f("ck_sign_valid_period")),
        sa.ForeignKeyConstraint(
            ["act_id"], ["legal_act.id"], name=op.f("fk_sign_act_id_legal_act"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["sign_category.id"],
            name=op.f("fk_sign_category_id_sign_category"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sign")),
        sa.UniqueConstraint("act_id", "code", name=op.f("uq_sign_act_id_code")),
        sa.UniqueConstraint("act_id", "position", name=op.f("uq_sign_act_id_position")),
        sa.UniqueConstraint("act_id", "slug", name=op.f("uq_sign_act_id_slug")),
    )
    op.create_index(op.f("ix_sign_category_id"), "sign", ["category_id"], unique=False)
    op.create_table(
        "sign_category_translation",
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["sign_category.id"],
            name=op.f("fk_sign_category_translation_category_id_sign_category"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("category_id", "lang", name=op.f("pk_sign_category_translation")),
    )
    op.create_table(
        "legal_provision_text",
        sa.Column("provision_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("heading", sa.Text(), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("retrieved_on", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "lang <> 'en' OR body IS NULL",
            name=op.f("ck_legal_provision_text_no_official_body_in_en"),
        ),
        sa.CheckConstraint(
            "body IS NULL OR source_url IS NOT NULL",
            name=op.f("ck_legal_provision_text_body_has_source"),
        ),
        sa.CheckConstraint(
            "heading IS NOT NULL OR body IS NOT NULL",
            name=op.f("ck_legal_provision_text_heading_or_body"),
        ),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_legal_provision_text_provision_id_legal_provision"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("provision_id", "lang", name=op.f("pk_legal_provision_text")),
    )
    op.create_table(
        "lesson_provision",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("provision_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_lesson_provision_lesson_id_lesson"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_lesson_provision_provision_id_legal_provision"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("lesson_id", "provision_id", name=op.f("pk_lesson_provision")),
        sa.UniqueConstraint(
            "lesson_id", "position", name=op.f("uq_lesson_provision_lesson_id_position")
        ),
    )
    op.create_index(
        op.f("ix_lesson_provision_provision_id"), "lesson_provision", ["provision_id"], unique=False
    )
    op.create_table(
        "lesson_sign",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column(
            "role",
            _enum("lesson_sign_role"),
            server_default="teaches",
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_lesson_sign_lesson_id_lesson"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"], ["sign.id"], name=op.f("fk_lesson_sign_sign_id_sign"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("lesson_id", "sign_id", name=op.f("pk_lesson_sign")),
        sa.UniqueConstraint(
            "lesson_id", "position", name=op.f("uq_lesson_sign_lesson_id_position")
        ),
    )
    op.create_index(op.f("ix_lesson_sign_sign_id"), "lesson_sign", ["sign_id"], unique=False)
    op.create_table(
        "panel_use",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("panel_sign_id", sa.Integer(), nullable=False),
        sa.Column("main_sign_id", sa.Integer(), nullable=True),
        sa.Column("main_category_id", sa.Integer(), nullable=True),
        sa.Column(
            "effect",
            _enum("panel_effect"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "num_nonnulls(main_sign_id, main_category_id) = 1", name=op.f("ck_panel_use_one_target")
        ),
        sa.CheckConstraint(
            "panel_sign_id <> main_sign_id", name=op.f("ck_panel_use_not_under_itself")
        ),
        sa.ForeignKeyConstraint(
            ["main_category_id"],
            ["sign_category.id"],
            name=op.f("fk_panel_use_main_category_id_sign_category"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["main_sign_id"],
            ["sign.id"],
            name=op.f("fk_panel_use_main_sign_id_sign"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["panel_sign_id"],
            ["sign.id"],
            name=op.f("fk_panel_use_panel_sign_id_sign"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_panel_use")),
        sa.UniqueConstraint(
            "panel_sign_id",
            "main_category_id",
            "effect",
            name=op.f("uq_panel_use_panel_sign_id_main_category_id_effect"),
        ),
        sa.UniqueConstraint(
            "panel_sign_id",
            "main_sign_id",
            "effect",
            name=op.f("uq_panel_use_panel_sign_id_main_sign_id_effect"),
        ),
    )
    op.create_index(
        op.f("ix_panel_use_main_category_id"), "panel_use", ["main_category_id"], unique=False
    )
    op.create_index(op.f("ix_panel_use_main_sign_id"), "panel_use", ["main_sign_id"], unique=False)
    op.create_table(
        "provision_reference",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("from_provision_id", sa.Integer(), nullable=False),
        sa.Column("to_provision_id", sa.Integer(), nullable=True),
        sa.Column("to_act_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "num_nonnulls(to_provision_id, to_act_id) = 1",
            name=op.f("ck_provision_reference_one_target"),
        ),
        sa.CheckConstraint(
            "to_provision_id <> from_provision_id",
            name=op.f("ck_provision_reference_not_to_itself"),
        ),
        sa.ForeignKeyConstraint(
            ["from_provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_provision_reference_from_provision_id_legal_provision"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["to_act_id"],
            ["legal_act.id"],
            name=op.f("fk_provision_reference_to_act_id_legal_act"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["to_provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_provision_reference_to_provision_id_legal_provision"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_provision_reference")),
        sa.UniqueConstraint(
            "from_provision_id",
            "to_act_id",
            name=op.f("uq_provision_reference_from_provision_id_to_act_id"),
        ),
        sa.UniqueConstraint(
            "from_provision_id",
            "to_provision_id",
            name=op.f("uq_provision_reference_from_provision_id_to_provision_id"),
        ),
    )
    op.create_index(
        op.f("ix_provision_reference_to_act_id"), "provision_reference", ["to_act_id"], unique=False
    )
    op.create_index(
        op.f("ix_provision_reference_to_provision_id"),
        "provision_reference",
        ["to_provision_id"],
        unique=False,
    )
    op.create_table(
        "sign_asset",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column("variant", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("media_type", sa.Text(), nullable=False),
        sa.Column("source", _enum("asset_source"), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("author", sa.Text(), nullable=True),
        sa.Column("license", sa.Text(), nullable=False),
        sa.Column("license_url", sa.Text(), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("license <> ''", name=op.f("ck_sign_asset_license_not_empty")),
        sa.CheckConstraint(
            "media_type IN ('image/svg+xml', 'image/png')",
            name=op.f("ck_sign_asset_media_type_allowed"),
        ),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name=op.f("ck_sign_asset_sha256_format")),
        sa.CheckConstraint(
            "source = 'own' OR source_url IS NOT NULL", name=op.f("ck_sign_asset_external_has_url")
        ),
        sa.CheckConstraint(
            "variant ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_sign_asset_variant_kebab_case")
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"], ["sign.id"], name=op.f("fk_sign_asset_sign_id_sign"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sign_asset")),
        sa.UniqueConstraint("file_path", name=op.f("uq_sign_asset_file_path")),
        sa.UniqueConstraint("sign_id", "id", name=op.f("uq_sign_asset_sign_id_id")),
        sa.UniqueConstraint("sign_id", "variant", name=op.f("uq_sign_asset_sign_id_variant")),
    )
    op.create_table(
        "sign_provision",
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column("provision_id", sa.Integer(), nullable=False),
        sa.Column(
            "role",
            _enum("sign_provision_role"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_sign_provision_provision_id_legal_provision"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"],
            ["sign.id"],
            name=op.f("fk_sign_provision_sign_id_sign"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sign_id", "provision_id", "role", name=op.f("pk_sign_provision")),
    )
    op.create_index(
        op.f("ix_sign_provision_provision_id"), "sign_provision", ["provision_id"], unique=False
    )
    op.create_table(
        "sign_relation",
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column("related_sign_id", sa.Integer(), nullable=False),
        sa.Column(
            "kind",
            _enum("sign_relation_kind"),
            nullable=False,
        ),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "valid_until IS NULL OR kind = 'equivalent_to'",
            name=op.f("ck_sign_relation_valid_until_only_equivalence"),
        ),
        sa.CheckConstraint(
            "sign_id <> related_sign_id", name=op.f("ck_sign_relation_not_to_itself")
        ),
        sa.ForeignKeyConstraint(
            ["related_sign_id"],
            ["sign.id"],
            name=op.f("fk_sign_relation_related_sign_id_sign"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"], ["sign.id"], name=op.f("fk_sign_relation_sign_id_sign"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint(
            "sign_id", "related_sign_id", "kind", name=op.f("pk_sign_relation")
        ),
    )
    op.create_index(
        "ix_sign_relation_related_sign_id",
        "sign_relation",
        ["related_sign_id", "kind"],
        unique=False,
    )
    op.create_table(
        "sign_translation",
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("meaning_md", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"],
            ["sign.id"],
            name=op.f("fk_sign_translation_sign_id_sign"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sign_id", "lang", name=op.f("pk_sign_translation")),
    )
    op.create_table(
        "term",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("provision_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("key ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_term_key_kebab_case")),
        sa.ForeignKeyConstraint(
            ["provision_id"],
            ["legal_provision.id"],
            name=op.f("fk_term_provision_id_legal_provision"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_term")),
        sa.UniqueConstraint("key", name=op.f("uq_term_key")),
    )
    op.create_index(op.f("ix_term_provision_id"), "term", ["provision_id"], unique=False)
    op.create_table(
        "lesson_term",
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("term_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["lesson_id"],
            ["lesson.id"],
            name=op.f("fk_lesson_term_lesson_id_lesson"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"], ["term.id"], name=op.f("fk_lesson_term_term_id_term"), ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("lesson_id", "term_id", name=op.f("pk_lesson_term")),
    )
    op.create_index(op.f("ix_lesson_term_term_id"), "lesson_term", ["term_id"], unique=False)
    op.create_table(
        "question_sign",
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("sign_id", sa.Integer(), nullable=False),
        sa.Column("asset_id", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["question.id"],
            name=op.f("fk_question_sign_question_id_question"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sign_id", "asset_id"],
            ["sign_asset.sign_id", "sign_asset.id"],
            name=op.f("fk_question_sign_sign_id_sign_asset"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sign_id"],
            ["sign.id"],
            name=op.f("fk_question_sign_sign_id_sign"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("question_id", "sign_id", name=op.f("pk_question_sign")),
        sa.UniqueConstraint(
            "question_id", "position", name=op.f("uq_question_sign_question_id_position")
        ),
    )
    op.create_index(op.f("ix_question_sign_sign_id"), "question_sign", ["sign_id"], unique=False)
    op.create_table(
        "term_translation",
        sa.Column("term_id", sa.Integer(), nullable=False),
        sa.Column("lang", LANGUAGE, nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("definition_md", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            name=op.f("fk_term_translation_term_id_term"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("term_id", "lang", name=op.f("pk_term_translation")),
    )
    op.add_column("option", sa.Column("sign_asset_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_option_sign_asset_id"), "option", ["sign_asset_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_option_sign_asset_id_sign_asset"),
        "option",
        "sign_asset",
        ["sign_asset_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.add_column("question", sa.Column("provision_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_question_provision_id"), "question", ["provision_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_question_provision_id_legal_provision"),
        "question",
        "legal_provision",
        ["provision_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        op.f("fk_question_provision_id_legal_provision"), "question", type_="foreignkey"
    )
    op.drop_index(op.f("ix_question_provision_id"), table_name="question")
    op.drop_column("question", "provision_id")
    op.drop_constraint(op.f("fk_option_sign_asset_id_sign_asset"), "option", type_="foreignkey")
    op.drop_index(op.f("ix_option_sign_asset_id"), table_name="option")
    op.drop_column("option", "sign_asset_id")
    op.drop_table("term_translation")
    op.drop_index(op.f("ix_question_sign_sign_id"), table_name="question_sign")
    op.drop_table("question_sign")
    op.drop_index(op.f("ix_lesson_term_term_id"), table_name="lesson_term")
    op.drop_table("lesson_term")
    op.drop_index(op.f("ix_term_provision_id"), table_name="term")
    op.drop_table("term")
    op.drop_table("sign_translation")
    op.drop_index("ix_sign_relation_related_sign_id", table_name="sign_relation")
    op.drop_table("sign_relation")
    op.drop_index(op.f("ix_sign_provision_provision_id"), table_name="sign_provision")
    op.drop_table("sign_provision")
    op.drop_table("sign_asset")
    op.drop_index(op.f("ix_provision_reference_to_provision_id"), table_name="provision_reference")
    op.drop_index(op.f("ix_provision_reference_to_act_id"), table_name="provision_reference")
    op.drop_table("provision_reference")
    op.drop_index(op.f("ix_panel_use_main_sign_id"), table_name="panel_use")
    op.drop_index(op.f("ix_panel_use_main_category_id"), table_name="panel_use")
    op.drop_table("panel_use")
    op.drop_index(op.f("ix_lesson_sign_sign_id"), table_name="lesson_sign")
    op.drop_table("lesson_sign")
    op.drop_index(op.f("ix_lesson_provision_provision_id"), table_name="lesson_provision")
    op.drop_table("lesson_provision")
    op.drop_table("legal_provision_text")
    op.drop_table("sign_category_translation")
    op.drop_index(op.f("ix_sign_category_id"), table_name="sign")
    op.drop_table("sign")
    op.drop_table("legal_provision")
    op.drop_table("legal_act_translation")
    op.drop_table("sign_category")
    op.drop_table("legal_act")
    for name in reversed(NEW_ENUMS):
        op.execute(f"DROP TYPE {name}")
