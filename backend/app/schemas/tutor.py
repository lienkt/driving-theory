"""Request and response contracts for the grounded tutor API."""

from enum import StrEnum

from pydantic import Field

from app.models.enums import Language
from app.schemas.base import ApiModel


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class TutorMessage(ApiModel):
    role: MessageRole
    content: str = Field(min_length=1, max_length=2_000)


class TutorQuestion(ApiModel):
    question: str = Field(min_length=3, max_length=1_000)
    language: Language
    history: list[TutorMessage] = Field(default_factory=list, max_length=8)


class TutorSource(ApiModel):
    title: str
    source_type: str
    legal_article: str | None = None
    legal_article_verified: bool
    content_id: str
    section_id: str | None = None
    source_url: str | None = None
    navigation_url: str | None = None
    language: Language


class TutorConfidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TutorAnswer(ApiModel):
    answer: str
    language: Language
    sources: list[TutorSource]
    confidence: TutorConfidence
    has_sufficient_context: bool
