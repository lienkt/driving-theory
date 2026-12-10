"""Chunk and incrementally embed the app's existing lessons, questions, laws and signs."""

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, cast

from app.repositories.tutor import ContentSource, TutorRepository
from app.services.tutor_models import TutorModelClient

MAX_CHUNK_CHARACTERS = 1_800
EMBEDDING_BATCH_SIZE = 48


@dataclass(frozen=True)
class TextChunk:
    index: int
    content: str
    content_hash: str
    section_id: str | None


def split_content(content: str, max_characters: int = MAX_CHUNK_CHARACTERS) -> list[TextChunk]:
    """Keep Markdown sections together and split long sections at paragraph boundaries."""
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", content) if part.strip()]
    pieces: list[tuple[str, str | None]] = []
    current = ""
    current_section: str | None = None
    heading_counts: dict[str, int] = {}

    def flush() -> None:
        nonlocal current
        if current:
            pieces.append((current, current_section))
            current = ""

    for paragraph in paragraphs:
        heading = re.match(r"^#{2,4}\s+(.+)$", paragraph)
        if heading:
            flush()
            base = _heading_slug(heading.group(1).strip())
            count = heading_counts.get(base, 0) + 1
            heading_counts[base] = count
            current_section = base if count == 1 else f"{base}-{count}"
        if len(paragraph) <= max_characters:
            candidate = f"{current}\n\n{paragraph}" if current else paragraph
            if len(candidate) <= max_characters:
                current = candidate
                continue
            if current:
                pieces.append((current, current_section))
            current = paragraph
            continue
        if current:
            pieces.append((current, current_section))
            current = ""
        pieces.extend(
            (part, current_section) for part in _split_large_paragraph(paragraph, max_characters)
        )
    flush()
    return [
        TextChunk(
            index=index,
            content=piece,
            content_hash=hashlib.sha256(piece.encode("utf-8")).hexdigest(),
            section_id=section_id,
        )
        for index, (piece, section_id) in enumerate(pieces)
    ]


def _heading_slug(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.lower())
    ascii_text = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-") or "section"


def _split_large_paragraph(text: str, limit: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?;])\s+", text)
    result: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > limit:
            if current:
                result.append(current)
                current = ""
            result.extend(
                sentence[offset : offset + limit] for offset in range(0, len(sentence), limit)
            )
            continue
        candidate = f"{current} {sentence}" if current else sentence
        if len(candidate) <= limit:
            current = candidate
        else:
            result.append(current)
            current = sentence
    if current:
        result.append(current)
    return result


def index_content(
    repository: TutorRepository,
    model: TutorModelClient,
    expected_dimensions: int,
) -> tuple[int, int, int]:
    """Upsert current source chunks, embedding only text that changed; return counts."""
    sources = repository.content_sources()
    existing = repository.indexed_chunks()
    all_rows: list[dict[str, Any]] = []
    missing_embeddings: list[tuple[int, str]] = []
    source_keys: set[str] = set()

    for source in sources:
        source_keys.add(source.source_key)
        for chunk in split_content(source.content):
            old = existing.get((source.source_key, chunk.index))
            row = _chunk_row(source, chunk)
            if old is not None and old.content_hash == chunk.content_hash and old.embedding:
                row["embedding"] = old.embedding
            else:
                row["embedding"] = None
                missing_embeddings.append((len(all_rows), f"{source.title}\n{chunk.content}"))
            all_rows.append(row)

    embedded = 0
    for start in range(0, len(missing_embeddings), EMBEDDING_BATCH_SIZE):
        batch = missing_embeddings[start : start + EMBEDDING_BATCH_SIZE]
        vectors = model.embed([text for _, text in batch])
        if len(vectors) != len(batch):
            raise RuntimeError(
                "Embedding service returned a different number of vectors than inputs"
            )
        for (row_index, _), vector in zip(batch, vectors, strict=True):
            if len(vector) != expected_dimensions:
                raise RuntimeError("Embedding dimensions do not match the configured dimension")
            all_rows[row_index]["embedding"] = vector
            embedded += 1

    current_keys = {
        (cast(str, row["source_key"]), cast(int, row["chunk_index"])) for row in all_rows
    }
    repository.save_chunks(all_rows)
    removed = repository.remove_stale_chunks(source_keys, current_keys)
    return len(all_rows), embedded, removed


def _chunk_row(source: ContentSource, chunk: TextChunk) -> dict[str, Any]:
    return {
        "source_key": source.source_key,
        "chunk_index": chunk.index,
        "section_id": chunk.section_id,
        "source_type": source.source_type,
        "source_ref": source.source_ref,
        "title": source.title,
        "content": chunk.content,
        "language": source.language,
        "country": "BE",
        "legal_article": source.legal_article,
        "legal_article_verified": source.legal_article_verified,
        "source_url": source.source_url,
        "chapter_slug": source.chapter_slug,
        "lesson_slug": source.lesson_slug,
        "sign_category_slug": source.sign_category_slug,
        "sign_slug": source.sign_slug,
        "content_hash": chunk.content_hash,
    }
