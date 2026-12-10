"""Internal value types shared by tutor retrieval and model clients."""

from dataclasses import dataclass

from app.models.tutor import TutorDocument


@dataclass(frozen=True)
class RetrievedChunk:
    document: TutorDocument
    similarity: float
    rank_score: float
