"""Grounded retrieval, relevance gating, citations and answer generation."""

import math
import re
from collections.abc import Sequence

from app.core.config import Settings
from app.models.enums import Language
from app.models.tutor import TutorDocument
from app.repositories.tutor import TutorRepository
from app.schemas.tutor import (
    TutorAnswer,
    TutorConfidence,
    TutorQuestion,
    TutorSource,
)
from app.services.tutor_models import TutorModelClient
from app.services.tutor_types import RetrievedChunk

TOP_K = 6
_STOP_WORDS = {
    "en": {
        "a",
        "an",
        "and",
        "are",
        "can",
        "do",
        "does",
        "for",
        "how",
        "i",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "to",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    },
    "fr": {
        "au",
        "aux",
        "avec",
        "comment",
        "dans",
        "de",
        "des",
        "du",
        "en",
        "est",
        "et",
        "la",
        "le",
        "les",
        "ou",
        "pour",
        "que",
        "qui",
        "quoi",
        "sur",
        "un",
        "une",
    },
    "nl": {
        "aan",
        "als",
        "bij",
        "de",
        "den",
        "der",
        "een",
        "en",
        "het",
        "hoe",
        "in",
        "is",
        "met",
        "of",
        "op",
        "wat",
        "wanneer",
        "waar",
        "waarom",
        "welke",
        "wie",
        "zijn",
    },
    # Vietnamese is written in syllables: these are the most common function words.
    "vi": {
        "bao",
        "các",
        "có",
        "cho",
        "của",
        "gì",
        "hay",
        "hoặc",
        "khi",
        "không",
        "là",
        "làm",
        "nào",
        "những",
        "sao",
        "thế",
        "tôi",
        "trong",
        "và",
        "với",
    },
}


class TutorService:
    def __init__(
        self,
        repository: TutorRepository,
        settings: Settings,
        model: TutorModelClient | None = None,
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.model = model

    def ask(self, request: TutorQuestion) -> TutorAnswer:
        language = request.language.value
        documents = self.repository.documents((language,))
        if not documents and language != "en":
            documents = self.repository.documents(("en",))
            language_filter = ("en",)
        else:
            language_filter = (language,)
        if not documents:
            return _not_enough_content(language)

        query_vector: list[float] | None = None
        if (
            self.model is not None
            and self.settings.azure_openai_endpoint
            and self.settings.azure_openai_embedding_deployment
        ):
            query_vector = self.model.embed([request.question])[0]
        retrieved = retrieve(
            request.question,
            documents,
            query_vector,
            language,
            self.settings.tutor_similarity_threshold,
            self.repository.keyword_scores(language_filter, request.question),
        )
        if not retrieved:
            return _not_enough_content(language)
        if self.model is None:
            raise ValueError("Azure AI Foundry agent is not configured")

        history = [(message.role.value, message.content) for message in request.history[-8:]]
        answer = validate_answer(
            self.model.answer(request.question, history, retrieved, language), retrieved, language
        )
        sources = [
            _source_payload(chunk.document, self.repository, language) for chunk in retrieved
        ]
        top_similarity = retrieved[0].similarity
        confidence = (
            TutorConfidence.HIGH
            if top_similarity >= 0.78
            else TutorConfidence.MEDIUM
            if top_similarity >= self.settings.tutor_similarity_threshold
            else TutorConfidence.LOW
        )
        return TutorAnswer(
            answer=answer,
            language=request.language,
            sources=sources,
            confidence=confidence,
            has_sufficient_context=True,
        )


def retrieve(
    query: str,
    documents: Sequence[TutorDocument],
    query_vector: Sequence[float] | None,
    language: str,
    similarity_threshold: float,
    keyword_scores: dict[int, float] | None = None,
) -> list[RetrievedChunk]:
    """Hybrid exact cosine and keyword ranking for the small, authored corpus."""
    query_terms = _terms(query, language)
    ranked: list[RetrievedChunk] = []
    for document in documents:
        body_terms = _terms(f"{document.title} {document.content}", language)
        keyword = len(query_terms & body_terms) / max(len(query_terms), 1)
        if keyword_scores:
            keyword = max(keyword, min(1.0, keyword_scores.get(document.id, 0.0) * 3.0))
        similarity = _cosine(query_vector, document.embedding) if query_vector else 0.0
        # Permit a strong exact keyword hit when an embedding model is unavailable, while
        # keeping low-signal fragments out of the context sent to the model.
        if similarity >= similarity_threshold or keyword >= 0.45:
            ranked.append(
                RetrievedChunk(
                    document=document,
                    similarity=similarity,
                    rank_score=similarity * 0.7 + keyword * 0.3,
                )
            )
    ranked.sort(key=lambda item: (item.rank_score, item.similarity), reverse=True)
    return ranked[:TOP_K]


def validate_answer(answer: str, sources: Sequence[RetrievedChunk], language: str) -> str:
    """Remove unsupported source markers and legal article numbers from model output."""

    def source_marker(match: re.Match[str]) -> str:
        return match.group(0) if 1 <= int(match.group(1)) <= len(sources) else ""

    answer = re.sub(r"\[Source\s+(\d+)\]", source_marker, answer)
    supported_articles = {
        token.casefold()
        for source in sources
        if source.document.legal_article and source.document.legal_article_verified
        for token in re.split(r"[,;\s]+", source.document.legal_article)
        if token
    }
    provision_label = {
        "en": "the cited provision",
        "fr": "la disposition citée",
        "nl": "de vermelde bepaling",
        "vi": "điều khoản được dẫn chiếu",
    }[language]

    def article_reference(match: re.Match[str]) -> str:
        article = match.group("article").casefold()
        if article in supported_articles:
            return match.group(0)
        return provision_label

    return re.sub(
        r"\b(?:article|artikel|art\.?)[\s]+(?P<article>\d+[a-z]*(?:\.\d+)*)\b",
        article_reference,
        answer,
        flags=re.IGNORECASE,
    )


def _source_payload(
    document: TutorDocument, repository: TutorRepository, language: str
) -> TutorSource:
    navigation_url = repository.navigation_url(document, language)
    return TutorSource(
        title=document.title,
        source_type=document.source_type,
        legal_article=document.legal_article,
        legal_article_verified=document.legal_article_verified,
        content_id=document.source_ref,
        section_id=document.section_id,
        source_url=document.source_url,
        navigation_url=navigation_url,
        language=Language(document.language),
    )


def _not_enough_content(language: str) -> TutorAnswer:
    return TutorAnswer(
        answer="",
        language=Language(language),
        sources=[],
        confidence=TutorConfidence.LOW,
        has_sufficient_context=False,
    )


def _terms(text: str, language: str) -> set[str]:
    return {
        term
        for term in re.findall(r"[\w-]+", text.casefold())
        if len(term) > 1 and term not in _STOP_WORDS[language]
    }


def _cosine(left: Sequence[float] | None, right: Sequence[float] | None) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
