"""Content importer (ADR-002, ADR-004): read content/, validate it, then upsert it.

Reading and validation live here and never touch the database. The upsert lives in
``app/repositories/content_import.py`` and ``app/repositories/law_sign_import.py``.
"""

from app.importer.errors import ContentError, ContentValidationError, RemovedContentError
from app.importer.reader import (
    ActContent,
    ChapterContent,
    ContentTree,
    LessonContent,
    ProvisionContent,
    SignContent,
    load_content,
)

__all__ = [
    "ActContent",
    "ChapterContent",
    "ContentError",
    "ContentTree",
    "ContentValidationError",
    "LessonContent",
    "ProvisionContent",
    "RemovedContentError",
    "SignContent",
    "load_content",
]
