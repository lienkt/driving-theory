"""Read-only content endpoints under /api/v1 (CONTEXT.md §2, Phase 3 design)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.models import Language
from app.repositories.content import ContentRepository
from app.repositories.signs import SignRepository
from app.schemas.content import (
    ChapterDetail,
    ChapterListResponse,
    LessonDetail,
    PagesResponse,
    QuizResponse,
)
from app.schemas.error import ErrorResponse
from app.services.content import ContentService
from app.services.signs import SignService

router = APIRouter(tags=["content"])

Lang = Annotated[
    Language,
    Query(description="Page language. Untranslated content is served in English (contentLang)."),
]


def get_content_service(session: Annotated[Session, Depends(get_session)]) -> ContentService:
    return ContentService(ContentRepository(session))


Service = Annotated[ContentService, Depends(get_content_service)]

INVALID: dict[int | str, dict[str, Any]] = {
    422: {"model": ErrorResponse, "description": "Missing or unknown lang"}
}
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Not found"},
    **INVALID,
}


@router.get("/chapters", operation_id="listChapters", responses=INVALID)
def list_chapters(lang: Lang, service: Service) -> ChapterListResponse:
    """Sidebar: every chapter in order, with its lessons."""
    return service.list_chapters(lang)


@router.get("/chapters/{chapter}", operation_id="getChapter", responses=NOT_FOUND)
def get_chapter(chapter: str, lang: Lang, service: Service) -> ChapterDetail:
    """Chapter overview page."""
    return service.get_chapter(chapter, lang)


@router.get("/chapters/{chapter}/lessons/{lesson}", operation_id="getLesson", responses=NOT_FOUND)
def get_lesson(chapter: str, lesson: str, lang: Lang, service: Service) -> LessonDetail:
    """Lesson page: Markdown body, regions and law links."""
    return service.get_lesson(chapter, lesson, lang)


@router.get("/chapters/{chapter}/quiz", operation_id="getQuiz", responses=NOT_FOUND)
def get_quiz(chapter: str, lang: Lang, service: Service) -> QuizResponse:
    """Chapter quiz, with the correct option and explanation (checked in the browser)."""
    return service.get_quiz(chapter, lang)


@router.get("/pages", operation_id="listPages")
def list_pages(
    service: Service, session: Annotated[Session, Depends(get_session)]
) -> PagesResponse:
    """Every page, for the pre-render list and the sitemap: content, then road signs."""
    content = service.list_pages().pages
    return PagesResponse(pages=[*content, *SignService(SignRepository(session)).pages()])
