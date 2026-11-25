"""Base class for API schemas: snake_case in Python, camelCase in JSON."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    """All request and response models inherit from this (SPEC_BOUNDARIES.md §1)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, frozen=True)
