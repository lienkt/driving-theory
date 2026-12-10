"""Database access for tutor ingestion, retrieval and source validation."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Chapter,
    LegalAct,
    LegalActTranslation,
    LegalProvision,
    LegalProvisionText,
    Lesson,
    LessonProvision,
    LessonTranslation,
    Question,
    QuestionTranslation,
    Sign,
    SignCategory,
    SignTranslation,
    TutorDocument,
)


@dataclass(frozen=True)
class ContentSource:
    source_key: str
    source_type: str
    source_ref: str
    title: str
    content: str
    language: str
    legal_article: str | None = None
    legal_article_verified: bool = False
    source_url: str | None = None
    chapter_slug: str | None = None
    lesson_slug: str | None = None
    sign_category_slug: str | None = None
    sign_slug: str | None = None


class TutorRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def content_sources(self) -> list[ContentSource]:
        sources: list[ContentSource] = []
        lesson_refs: dict[int, list[tuple[str, str | None, bool]]] = {}
        ref_rows = self.session.execute(
            select(
                LessonProvision.lesson_id,
                LegalProvision.key,
                LegalProvision.verified,
                LegalProvisionText.source_url,
                LegalActTranslation.official_url,
            )
            .join(LegalProvision, LegalProvision.id == LessonProvision.provision_id)
            .join(LegalAct, LegalAct.id == LegalProvision.act_id)
            .outerjoin(
                LegalProvisionText,
                (LegalProvisionText.provision_id == LegalProvision.id)
                & LegalProvisionText.lang.in_(["fr", "nl"]),
            )
            .outerjoin(
                LegalActTranslation,
                (LegalActTranslation.act_id == LegalAct.id)
                & LegalActTranslation.lang.in_(["fr", "nl"]),
            )
        )
        for lesson_id, key, verified, source_url, official_url in ref_rows:
            article = _article_from_key(key)
            if article:
                lesson_refs.setdefault(lesson_id, []).append(
                    (article, source_url or official_url, verified)
                )

        lesson_rows = self.session.execute(
            select(
                Lesson.id,
                Chapter.slug,
                Lesson.slug,
                LessonTranslation.lang,
                LessonTranslation.title,
                LessonTranslation.body_md,
            )
            .join(Chapter, Chapter.id == Lesson.chapter_id)
            .join(LessonTranslation, LessonTranslation.lesson_id == Lesson.id)
        )
        for lesson_id, chapter, lesson, lang, title, body in lesson_rows:
            refs = lesson_refs.get(lesson_id, [])
            articles = list(dict.fromkeys(article for article, _, _ in refs))
            urls = [url for _, url, _ in refs if url]
            sources.append(
                ContentSource(
                    source_key=f"lesson:{chapter}/{lesson}:{lang.value}",
                    source_type="lesson",
                    source_ref=f"{chapter}/{lesson}",
                    title=title,
                    content=body,
                    language=lang.value,
                    legal_article=", ".join(articles) or None,
                    legal_article_verified=bool(refs) and all(verified for _, _, verified in refs),
                    source_url=urls[0] if urls else None,
                    chapter_slug=chapter,
                    lesson_slug=lesson,
                )
            )

        law_rows = self.session.execute(
            select(
                LegalAct.key,
                LegalProvision.key,
                LegalProvision.verified,
                LegalProvisionText.lang,
                LegalProvisionText.heading,
                LegalProvisionText.body,
                LegalProvisionText.source_url,
            )
            .join(LegalProvision, LegalProvision.act_id == LegalAct.id)
            .join(LegalProvisionText, LegalProvisionText.provision_id == LegalProvision.id)
            .where(LegalProvisionText.body.is_not(None))
        )
        for act_key, provision_key, verified, lang, heading, law_body, source_url in law_rows:
            article = _article_from_key(provision_key)
            title = heading or (f"Article {article}" if article else provision_key)
            sources.append(
                ContentSource(
                    source_key=f"law:{act_key}:{provision_key}:{lang.value}",
                    source_type="law",
                    source_ref=f"{act_key}:{provision_key}",
                    title=title,
                    content=law_body or "",
                    language=lang.value,
                    legal_article=article,
                    legal_article_verified=verified,
                    source_url=source_url,
                )
            )

        question_rows = self.session.execute(
            select(
                Question.key,
                Chapter.slug,
                Lesson.slug,
                QuestionTranslation.lang,
                QuestionTranslation.prompt,
                QuestionTranslation.explanation,
                LegalProvision.key,
                LegalProvision.verified,
                LegalActTranslation.official_url,
            )
            .join(Chapter, Chapter.id == Question.chapter_id)
            .join(Lesson, Lesson.id == Question.lesson_id)
            .join(QuestionTranslation, QuestionTranslation.question_id == Question.id)
            .join(LegalProvision, LegalProvision.id == Question.provision_id)
            .join(LegalAct, LegalAct.id == LegalProvision.act_id)
            .outerjoin(
                LegalActTranslation,
                (LegalActTranslation.act_id == LegalAct.id)
                & (LegalActTranslation.lang == QuestionTranslation.lang),
            )
        )
        for (
            key,
            chapter,
            lesson,
            lang,
            prompt,
            explanation,
            provision_key,
            verified,
            official_url,
        ) in question_rows:
            content = f"Question: {prompt}\n\nExplanation: {explanation}".strip()
            sources.append(
                ContentSource(
                    source_key=f"question:{key}:{lang.value}",
                    source_type="quiz",
                    source_ref=key,
                    title=prompt,
                    content=content,
                    language=lang.value,
                    legal_article=_article_from_key(provision_key),
                    legal_article_verified=verified,
                    source_url=official_url,
                    chapter_slug=chapter,
                    lesson_slug=lesson,
                )
            )

        sign_rows = self.session.execute(
            select(
                Sign.slug,
                Sign.code,
                SignCategory.code,
                SignTranslation.lang,
                SignTranslation.name,
                SignTranslation.meaning_md,
            )
            .join(SignCategory, SignCategory.id == Sign.category_id)
            .join(SignTranslation, SignTranslation.sign_id == Sign.id)
            .where(SignTranslation.meaning_md.is_not(None))
        )
        for slug, code, category_code, lang, name, meaning in sign_rows:
            sources.append(
                ContentSource(
                    source_key=f"sign:{slug}:{lang.value}",
                    source_type="sign",
                    source_ref=code,
                    title=f"{code} — {name}",
                    content=f"{code}: {name}\n\n{meaning}",
                    language=lang.value,
                    sign_category_slug=category_code.lower(),
                    sign_slug=slug,
                )
            )
        return [source for source in sources if source.content.strip()]

    def indexed_chunks(self) -> dict[tuple[str, int], TutorDocument]:
        rows = self.session.scalars(select(TutorDocument)).all()
        return {(row.source_key, row.chunk_index): row for row in rows}

    def save_chunks(self, chunks: list[dict[str, Any]]) -> None:
        for values in chunks:
            existing = self.session.scalar(
                select(TutorDocument).where(
                    TutorDocument.source_key == values["source_key"],
                    TutorDocument.chunk_index == values["chunk_index"],
                )
            )
            if existing is None:
                self.session.add(TutorDocument(**values))
            else:
                for key, value in values.items():
                    setattr(existing, key, value)
        self.session.flush()

    def remove_stale_chunks(self, source_keys: set[str], keys: set[tuple[str, int]]) -> int:
        if not source_keys:
            return 0
        rows = self.session.scalars(select(TutorDocument)).all()
        stale = [
            row
            for row in rows
            if row.source_key not in source_keys or (row.source_key, row.chunk_index) not in keys
        ]
        for row in stale:
            self.session.delete(row)
        return len(stale)

    def documents(self, languages: tuple[str, ...]) -> list[TutorDocument]:
        query = select(TutorDocument).where(
            TutorDocument.country == "BE", TutorDocument.language.in_(languages)
        )
        return list(self.session.scalars(query).all())

    def keyword_scores(self, languages: tuple[str, ...], query_text: str) -> dict[int, float]:
        query = func.websearch_to_tsquery("simple", query_text)
        rank = func.ts_rank_cd(TutorDocument.search_vector, query)
        rows = self.session.execute(
            select(TutorDocument.id, rank)
            .where(
                TutorDocument.country == "BE",
                TutorDocument.language.in_(languages),
                TutorDocument.search_vector.op("@@")(query),
            )
            .order_by(rank.desc())
            .limit(100)
        )
        return {document_id: float(score) for document_id, score in rows}

    def has_internal_target(self, document: TutorDocument) -> bool:
        if document.source_type in {"lesson", "quiz"}:
            if not document.chapter_slug or not document.lesson_slug:
                return False
            query = (
                select(Lesson.id)
                .join(Chapter, Chapter.id == Lesson.chapter_id)
                .where(Chapter.slug == document.chapter_slug, Lesson.slug == document.lesson_slug)
            )
            return self.session.scalar(query) is not None
        if document.source_type == "sign":
            if not document.sign_category_slug or not document.sign_slug:
                return False
            query = (
                select(Sign.id)
                .join(SignCategory, SignCategory.id == Sign.category_id)
                .where(
                    func.lower(SignCategory.code) == document.sign_category_slug,
                    Sign.slug == document.sign_slug,
                )
            )
            return self.session.scalar(query) is not None
        return False

    def navigation_url(self, document: TutorDocument, language: str) -> str | None:
        if document.source_type in {"lesson", "quiz"} and self.has_internal_target(document):
            assert document.chapter_slug and document.lesson_slug
            url = f"/{language}/{document.chapter_slug}/{document.lesson_slug}"
            return f"{url}#{document.section_id}" if document.section_id else url
        if document.source_type == "sign" and self.has_internal_target(document):
            assert document.sign_category_slug and document.sign_slug
            return f"/{language}/signs/{document.sign_category_slug}/{document.sign_slug}"
        if document.source_type == "law":
            act_key, separator, provision_key = document.source_ref.partition(":")
            if not separator:
                return None
            query = (
                select(Chapter.slug, Lesson.slug)
                .join(Lesson, Lesson.chapter_id == Chapter.id)
                .join(LessonProvision, LessonProvision.lesson_id == Lesson.id)
                .join(LegalProvision, LegalProvision.id == LessonProvision.provision_id)
                .join(LegalAct, LegalAct.id == LegalProvision.act_id)
                .where(LegalAct.key == act_key, LegalProvision.key == provision_key)
                .order_by(Chapter.position, Lesson.position)
                .limit(1)
            )
            target = self.session.execute(query).first()
            if target:
                return f"/{language}/{target[0]}/{target[1]}"
        return None

    def count_documents(self) -> int:
        return int(self.session.scalar(select(func.count()).select_from(TutorDocument)) or 0)


def _article_from_key(key: str) -> str | None:
    for part in key.split("."):
        if part.startswith("art-"):
            return part.removeprefix("art-")
    return None
