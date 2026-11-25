"""The one error body used by every endpoint (SPEC_BOUNDARIES.md §1)."""

from typing import Any

from app.schemas.base import ApiModel


class ErrorDetail(ApiModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(ApiModel):
    error: ErrorDetail
