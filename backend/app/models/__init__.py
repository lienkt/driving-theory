"""SQLAlchemy models (protected). Every model module is imported here so Alembic sees it."""

from app.models.chapter import Chapter, ChapterTranslation
from app.models.enums import Language, Region
from app.models.law import LawReference, LessonLawReference
from app.models.lesson import Lesson, LessonTranslation
from app.models.quiz import Option, OptionTranslation, Question, QuestionTranslation

__all__ = [
    "Chapter",
    "ChapterTranslation",
    "Language",
    "LawReference",
    "Lesson",
    "LessonLawReference",
    "LessonTranslation",
    "Option",
    "OptionTranslation",
    "Question",
    "QuestionTranslation",
    "Region",
]
