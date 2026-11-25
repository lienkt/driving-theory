"""Response models for the read-only content API (CONTEXT.md §2, Phase 3 design)."""

from datetime import datetime
from enum import StrEnum

from app.models.enums import Language, Region
from app.schemas.base import ApiModel


class LawLink(ApiModel):
    """A link to the official text, which exists only in French and Dutch."""

    key: str
    act: str
    article: str  # "TODO: verify" until the owner confirms it
    verified: bool
    url: str
    url_lang: Language  # fr or nl; differs from the page language on English pages


class LessonSummary(ApiModel):
    slug: str
    position: int
    title: str
    regions: list[Region]  # [] = applies everywhere (D5)
    content_lang: Language
    available_langs: list[Language]


class ChapterRef(ApiModel):
    slug: str
    title: str


class LessonRef(ApiModel):
    slug: str
    title: str


# --- GET /chapters --------------------------------------------------------------------


class ChapterSummary(ApiModel):
    slug: str
    position: int
    title: str
    content_lang: Language
    question_count: int
    lessons: list[LessonSummary]


class ChapterListResponse(ApiModel):
    chapters: list[ChapterSummary]


# --- GET /chapters/{chapter} ----------------------------------------------------------


class ChapterDetail(ApiModel):
    slug: str
    position: int
    title: str
    description: str | None
    content_lang: Language
    available_langs: list[Language]
    question_count: int
    lessons: list[LessonSummary]


# --- GET /chapters/{chapter}/lessons/{lesson} -----------------------------------------


class LessonDetail(ApiModel):
    slug: str
    position: int
    title: str
    meta_description: str
    body_md: str
    regions: list[Region]
    content_lang: Language
    available_langs: list[Language]
    chapter: ChapterRef
    law_references: list[LawLink]


# --- GET /chapters/{chapter}/quiz -----------------------------------------------------


class QuizOption(ApiModel):
    key: str
    text: str


class QuizQuestion(ApiModel):
    key: str
    position: int
    prompt: str
    explanation: str
    is_serious_fault: bool
    regions: list[Region]
    options: list[QuizOption]
    correct_option_key: str
    lesson: LessonRef
    law_reference: LawLink


class QuizResponse(ApiModel):
    """The whole quiz is in one language: ``lang`` if every question has it, else English."""

    chapter: ChapterRef
    content_lang: Language
    available_langs: list[Language]
    questions: list[QuizQuestion]


# --- GET /pages -----------------------------------------------------------------------


class PageKind(StrEnum):
    HOME = "home"
    CHAPTER = "chapter"
    LESSON = "lesson"
    QUIZ = "quiz"


class PageEntry(ApiModel):
    """One page, in every language. The frontend builds the /{lang}/... URL."""

    kind: PageKind
    chapter_slug: str | None = None
    lesson_slug: str | None = None
    available_langs: list[Language]
    updated_at: datetime


class PagesResponse(ApiModel):
    pages: list[PageEntry]
