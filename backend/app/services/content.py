"""Turn database rows into API responses, applying the English fallback and law links."""

from collections.abc import Iterable, Sequence
from datetime import datetime
from itertools import chain
from typing import Protocol

from app.models import Chapter, Language, Lesson, Question
from app.models.mixins import TimestampMixin
from app.repositories.content import ContentRepository
from app.schemas.content import (
    ChapterDetail,
    ChapterListResponse,
    ChapterRef,
    ChapterSummary,
    LessonDetail,
    LessonRef,
    LessonSummary,
    PageEntry,
    PageKind,
    PagesResponse,
    QuizOption,
    QuizQuestion,
    QuizResponse,
)
from app.services.errors import NotFoundError
from app.services.law_links import law_link
from app.services.translation import available_langs, pick, serve_lang


class _HasLang(Protocol):
    @property
    def lang(self) -> Language: ...


def _by_lang[T: _HasLang](translations: Iterable[T]) -> dict[Language, T]:
    return {translation.lang: translation for translation in translations}


def _quiz_langs(questions: Sequence[Question]) -> list[Language]:
    """Languages every question is translated into (options follow their question)."""
    sets = [{t.lang for t in question.translations} for question in questions]
    return available_langs(set.intersection(*sets)) if sets else []


def _stamps(rows: Iterable[TimestampMixin]) -> Iterable[datetime]:
    return (row.updated_at for row in rows)


class ContentService:
    def __init__(self, repository: ContentRepository) -> None:
        self.repository = repository

    # --- responses ----------------------------------------------------------------

    def list_chapters(self, lang: Language) -> ChapterListResponse:
        counts = self.repository.question_counts()
        chapters = []
        for chapter in self.repository.chapters():
            title, content_lang = self._chapter_title(chapter, lang)
            chapters.append(
                ChapterSummary(
                    slug=chapter.slug,
                    position=chapter.position,
                    title=title,
                    content_lang=content_lang,
                    question_count=counts.get(chapter.id, 0),
                    lessons=[self._lesson_summary(lesson, lang) for lesson in chapter.lessons],
                )
            )
        return ChapterListResponse(chapters=chapters)

    def get_chapter(self, slug: str, lang: Language) -> ChapterDetail:
        chapter = self.repository.chapter(slug)
        if chapter is None:
            raise NotFoundError("Chapter not found")
        translation, content_lang = pick(_by_lang(chapter.translations), lang)
        return ChapterDetail(
            slug=chapter.slug,
            position=chapter.position,
            title=translation.title,
            description=translation.description,
            content_lang=content_lang,
            available_langs=available_langs(t.lang for t in chapter.translations),
            question_count=self.repository.question_counts().get(chapter.id, 0),
            lessons=[self._lesson_summary(lesson, lang) for lesson in chapter.lessons],
        )

    def get_lesson(self, chapter_slug: str, lesson_slug: str, lang: Language) -> LessonDetail:
        chapter = self.repository.chapter(chapter_slug)
        lesson = (
            next((le for le in chapter.lessons if le.slug == lesson_slug), None)
            if chapter
            else None
        )
        if chapter is None or lesson is None:
            raise NotFoundError("Lesson not found")
        page, content_lang = pick(_by_lang(lesson.translations), lang)
        return LessonDetail(
            slug=lesson.slug,
            position=lesson.position,
            title=page.title,
            meta_description=page.meta_description,
            body_md=page.body_md,
            regions=lesson.regions,
            content_lang=content_lang,
            available_langs=available_langs(t.lang for t in lesson.translations),
            chapter=ChapterRef(slug=chapter.slug, title=self._chapter_title(chapter, lang)[0]),
            # The page's language decides the law text, even when the lesson falls back.
            law_references=[law_link(link.law_reference, lang) for link in lesson.law_references],
        )

    def get_quiz(self, chapter_slug: str, lang: Language) -> QuizResponse:
        chapter = self.repository.chapter(chapter_slug)
        questions = self.repository.questions(chapter.id) if chapter else []
        if chapter is None or not questions:
            raise NotFoundError("Quiz not found")
        langs = _quiz_langs(questions)
        content_lang = serve_lang(lang, langs)
        return QuizResponse(
            chapter=ChapterRef(slug=chapter.slug, title=self._chapter_title(chapter, lang)[0]),
            content_lang=content_lang,
            available_langs=langs,
            questions=[self._quiz_question(q, content_lang, lang) for q in questions],
        )

    def list_pages(self) -> PagesResponse:
        all_langs = list(Language)
        questions_by_chapter: dict[int, list[Question]] = {}
        for question in self.repository.questions():
            questions_by_chapter.setdefault(question.chapter_id, []).append(question)

        pages: list[PageEntry] = []
        for chapter in self.repository.chapters():
            pages.append(
                PageEntry(
                    kind=PageKind.CHAPTER,
                    chapter_slug=chapter.slug,
                    available_langs=available_langs(t.lang for t in chapter.translations),
                    updated_at=self._chapter_updated(chapter),
                )
            )
            for lesson in chapter.lessons:
                pages.append(
                    PageEntry(
                        kind=PageKind.LESSON,
                        chapter_slug=chapter.slug,
                        lesson_slug=lesson.slug,
                        available_langs=available_langs(t.lang for t in lesson.translations),
                        updated_at=self._lesson_updated(chapter, lesson),
                    )
                )
            questions = questions_by_chapter.get(chapter.id, [])
            if questions:
                pages.append(
                    PageEntry(
                        kind=PageKind.QUIZ,
                        chapter_slug=chapter.slug,
                        available_langs=_quiz_langs(questions),
                        updated_at=self._quiz_updated(questions),
                    )
                )

        home_updated = max(
            (page.updated_at for page in pages if page.kind is PageKind.CHAPTER),
            default=datetime.min,
        )
        home = PageEntry(kind=PageKind.HOME, available_langs=all_langs, updated_at=home_updated)
        return PagesResponse(pages=[home, *pages])

    # --- helpers ----------------------------------------------------------------------

    @staticmethod
    def _chapter_title(chapter: Chapter, lang: Language) -> tuple[str, Language]:
        translation, content_lang = pick(_by_lang(chapter.translations), lang)
        return translation.title, content_lang

    @staticmethod
    def _lesson_summary(lesson: Lesson, lang: Language) -> LessonSummary:
        page, content_lang = pick(_by_lang(lesson.translations), lang)
        return LessonSummary(
            slug=lesson.slug,
            position=lesson.position,
            title=page.title,
            regions=lesson.regions,
            content_lang=content_lang,
            available_langs=available_langs(t.lang for t in lesson.translations),
        )

    @staticmethod
    def _quiz_question(question: Question, content_lang: Language, lang: Language) -> QuizQuestion:
        text = _by_lang(question.translations)[content_lang]
        lesson_page, _ = pick(_by_lang(question.lesson.translations), content_lang)
        return QuizQuestion(
            key=question.key,
            position=question.position,
            prompt=text.prompt,
            explanation=text.explanation,
            is_serious_fault=question.is_serious_fault,
            regions=question.regions,
            options=[
                QuizOption(key=option.key, text=_by_lang(option.translations)[content_lang].text)
                for option in question.options
            ],
            correct_option_key=next(o.key for o in question.options if o.is_correct),
            lesson=LessonRef(slug=question.lesson.slug, title=lesson_page.title),
            law_reference=law_link(question.law_reference, lang),
        )

    @staticmethod
    def _chapter_updated(chapter: Chapter) -> datetime:
        lessons = chapter.lessons
        return max(
            _stamps(
                chain(
                    [chapter],
                    chapter.translations,
                    lessons,
                    chain.from_iterable(lesson.translations for lesson in lessons),
                )
            )
        )

    @staticmethod
    def _lesson_updated(chapter: Chapter, lesson: Lesson) -> datetime:
        links = lesson.law_references
        return max(
            _stamps(
                chain(
                    [lesson],
                    lesson.translations,
                    links,
                    (link.law_reference for link in links),
                    chapter.translations,
                )
            )
        )

    @staticmethod
    def _quiz_updated(questions: Sequence[Question]) -> datetime:
        return max(
            _stamps(
                chain.from_iterable(
                    chain(
                        [q, q.law_reference],
                        q.translations,
                        q.lesson.translations,
                        q.options,
                        chain.from_iterable(o.translations for o in q.options),
                    )
                    for q in questions
                )
            )
        )
