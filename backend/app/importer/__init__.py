"""Content importer (ADR-002): read content/, validate it, then upsert it.

Reading and validation live here and never touch the database. The upsert lives in
``app/repositories/content_import.py``.
"""

from app.importer.errors import ContentError, ContentValidationError, RemovedContentError
from app.importer.reader import ChapterContent, ContentTree, LessonContent, load_content

__all__ = [
    "ChapterContent",
    "ContentError",
    "ContentTree",
    "ContentValidationError",
    "LessonContent",
    "RemovedContentError",
    "load_content",
]
