"""Postgres enum types shared by several tables (CONTEXT.md §3)."""

from enum import StrEnum

from sqlalchemy import Enum
from sqlalchemy.dialects.postgresql import ARRAY


class Language(StrEnum):
    """Site languages. Must match ``frontend/app/i18n/languages.ts`` (ADR-001)."""

    EN = "en"
    FR = "fr"
    NL = "nl"


class Region(StrEnum):
    """Belgian regions a rule can be specific to (decision D5)."""

    BRUSSELS = "brussels"
    FLANDERS = "flanders"
    WALLONIA = "wallonia"


def _values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


# Store the lowercase values ("en"), not the member names ("EN").
language_type = Enum(Language, name="language", values_callable=_values)
region_type = Enum(Region, name="region", values_callable=_values)

# D5: an empty list means "applies everywhere". Sorted, no duplicates and never all
# three regions: the importer enforces that, the database can't.
regions_type = ARRAY(region_type)
