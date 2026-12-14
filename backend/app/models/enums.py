"""Postgres enum types shared by several tables (CONTEXT.md §3)."""

from enum import StrEnum

from sqlalchemy import Enum
from sqlalchemy.dialects.postgresql import ARRAY


class Language(StrEnum):
    """Site languages. Must match ``frontend/app/i18n/languages.ts`` (ADR-001)."""

    EN = "en"
    FR = "fr"
    NL = "nl"
    VI = "vi"  # a study translation, like English: the law exists only in FR and NL


class Region(StrEnum):
    """Belgian regions a rule can be specific to (decision D5)."""

    BRUSSELS = "brussels"
    FLANDERS = "flanders"
    WALLONIA = "wallonia"


class ProvisionKind(StrEnum):
    """Levels of a legal act's outline (ADR-004)."""

    CHAPTER = "chapter"
    SECTION = "section"
    ARTICLE = "article"
    GROUP = "group"  # numbered groups inside an article, such as Art. 2 I to III
    PARAGRAPH = "paragraph"  # §
    POINT = "point"  # 1°
    LETTER = "letter"  # a)
    ANNEX = "annex"


class SignKind(StrEnum):
    """What a sign category is for. Logic uses the kind, never the category letter."""

    DANGER = "danger"
    PRIORITY = "priority"
    PROHIBITION = "prohibition"
    MANDATORY = "mandatory"
    STOPPING_PARKING = "stopping_parking"
    INFORMATION = "information"
    SPECIAL_RULES = "special_rules"
    ZONAL = "zonal"
    SUPPLEMENTARY_PANEL = "supplementary_panel"
    PANEL_SYMBOL = "panel_symbol"
    INFORMATION_SYMBOL = "information_symbol"
    VEHICLE_SIGN = "vehicle_sign"
    TRAFFIC_LIGHT = "traffic_light"
    ROAD_MARKING = "road_marking"


class SignShape(StrEnum):
    TRIANGLE = "triangle"
    INVERTED_TRIANGLE = "inverted_triangle"
    CIRCLE = "circle"
    OCTAGON = "octagon"
    SQUARE = "square"
    RECTANGLE = "rectangle"
    DIAMOND = "diamond"
    OTHER = "other"


class SignValueKind(StrEnum):
    """What the variable part of a sign shows (C43: a speed, A3: a gradient)."""

    SPEED = "speed"
    MASS = "mass"
    AXLE_LOAD = "axle_load"
    LENGTH = "length"
    WIDTH = "width"
    HEIGHT = "height"
    GRADIENT = "gradient"
    DISTANCE = "distance"
    TIME = "time"
    COUNT = "count"
    TEXT = "text"


class SignRelationKind(StrEnum):
    ENDS = "ends"  # C45 ends C43
    COMPOSED_OF = "composed_of"  # Z1-C43 is composed of Z1 and C43
    EQUIVALENT_TO = "equivalent_to"  # a 1975 sign that counts as a 2024 sign until a date
    SIMILAR_TO = "similar_to"  # easily confused (ours, not the law's): quiz distractors


class PanelEffect(StrEnum):
    """What a supplementary panel (category M) does to the sign above it."""

    DISTANCE = "distance"
    TIME_PERIOD = "time_period"
    VEHICLE_CATEGORY = "vehicle_category"
    EXCEPTION = "exception"
    SCOPE = "scope"
    PRIORITY_ROUTE = "priority_route"
    LABEL = "label"
    REPETITION = "repetition"


class SignProvisionRole(StrEnum):
    DEFINES = "defines"  # the provision that lists the sign and its meaning
    CITED = "cited"  # another provision that mentions it
    TRANSITIONAL = "transitional"  # a transitional rule about it (Art. 85)


class LessonSignRole(StrEnum):
    TEACHES = "teaches"  # shown in the lesson's sign gallery
    MENTIONS = "mentions"  # only referred to in the text


class AssetSource(StrEnum):
    """Where a sign image comes from (D7)."""

    OWN = "own"
    WIKIMEDIA_COMMONS = "wikimedia_commons"


def _values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


# Store the lowercase values ("en"), not the member names ("EN").
language_type = Enum(Language, name="language", values_callable=_values)
region_type = Enum(Region, name="region", values_callable=_values)
provision_kind_type = Enum(ProvisionKind, name="provision_kind", values_callable=_values)
sign_kind_type = Enum(SignKind, name="sign_kind", values_callable=_values)
sign_shape_type = Enum(SignShape, name="sign_shape", values_callable=_values)
sign_value_kind_type = Enum(SignValueKind, name="sign_value_kind", values_callable=_values)
sign_relation_kind_type = Enum(SignRelationKind, name="sign_relation_kind", values_callable=_values)
panel_effect_type = Enum(PanelEffect, name="panel_effect", values_callable=_values)
sign_provision_role_type = Enum(
    SignProvisionRole, name="sign_provision_role", values_callable=_values
)
lesson_sign_role_type = Enum(LessonSignRole, name="lesson_sign_role", values_callable=_values)
asset_source_type = Enum(AssetSource, name="asset_source", values_callable=_values)

# D5: an empty list means "applies everywhere". Sorted, no duplicates and never all
# three regions: the importer enforces that, the database can't.
regions_type = ARRAY(region_type)
