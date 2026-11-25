"""Shared by the content importers (ADR-002, ADR-004): the report, and row writing that
issues no INSERT, UPDATE or DELETE at all when a second run finds nothing changed.

The caller owns the transaction: on any exception, roll back.
"""

from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    Chapter,
    ChapterTranslation,
    Language,
    LegalActTranslation,
    LegalProvision,
    LegalProvisionText,
    Lesson,
    LessonTranslation,
    Option,
    OptionTranslation,
    Question,
    QuestionTranslation,
    Sign,
    SignCategory,
    SignCategoryTranslation,
    SignTranslation,
)

Positioned = Chapter | Lesson | Question | Option | LegalProvision | SignCategory | Sign
Translation = (
    ChapterTranslation
    | LessonTranslation
    | QuestionTranslation
    | OptionTranslation
    | LegalActTranslation
    | LegalProvisionText
    | SignCategoryTranslation
    | SignTranslation
)


@dataclass
class ImportReport:
    created: Counter[str] = field(default_factory=Counter)
    updated: Counter[str] = field(default_factory=Counter)
    deleted: Counter[str] = field(default_factory=Counter)

    @property
    def changed(self) -> bool:
        return bool(self.created or self.updated or self.deleted)

    def summary(self) -> str:
        if not self.changed:
            return "Content is already up to date: nothing changed."
        parts = []
        for verb, counts in (
            ("created", self.created),
            ("updated", self.updated),
            ("deleted", self.deleted),
        ):
            if counts:
                items = ", ".join(f"{count} {kind}" for kind, count in sorted(counts.items()))
                parts.append(f"{verb}: {items}")
        return "Imported content. " + "; ".join(parts) + "."


class RowWriter:
    """Writes rows and counts what changed in a shared ImportReport."""

    def __init__(self, session: Session, report: ImportReport) -> None:
        self.session = session
        self.report = report

    def _park(self, moves: Sequence[tuple[Positioned, int]]) -> None:
        """Move rows whose position changes to a free temporary position first, so
        swapping two positions never hits a unique constraint halfway."""
        moving = [row for row, position in moves if row.position != position]
        for row in moving:
            row.position = -row.id
        if moving:
            self.session.flush()

    def _create[T](self, row: T, kind: str) -> T:
        self.session.add(row)
        self.session.flush()
        self.report.created[kind] += 1
        return row

    def _assign(self, row: object, values: Mapping[str, Any], kind: str | None) -> None:
        """Set only the values that differ, and count the row as updated if any did."""
        changed = False
        for name, value in values.items():
            if getattr(row, name) != value:
                setattr(row, name, value)
                changed = True
        if changed and kind is not None:
            self.report.updated[kind] += 1

    def _sync_translations[T: Translation](
        self,
        current: list[T],
        texts: Mapping[Language, Mapping[str, Any]],
        model: type[T],
        parent: Mapping[str, object],
        kind: str,
    ) -> None:
        by_lang = {translation.lang: translation for translation in current}
        for lang, values in texts.items():
            translation = by_lang.get(lang)
            if translation is None:
                self._create(model(lang=lang, **parent, **values), kind)
            else:
                self._assign(translation, values, kind)
        for lang, translation in by_lang.items():
            if lang not in texts:
                current.remove(translation)
                self.report.deleted[kind] += 1

    def _sync_links[R](
        self,
        current: Mapping[tuple[Any, ...], R],
        wanted: Iterable[tuple[Any, ...]],
        make: Callable[..., R],
        fields: Sequence[str],
        fixed: Mapping[str, Any],
        kind: str,
    ) -> None:
        """Link rows follow the files: create the missing ones and delete the extra ones.
        ``current`` and ``wanted`` are keyed by the values of ``fields``."""
        wanted_keys = set(wanted)
        for key in sorted(wanted_keys - current.keys(), key=repr):
            self._create(make(**fixed, **dict(zip(fields, key, strict=True))), kind)
        for key in sorted(current.keys() - wanted_keys, key=repr):
            self.session.delete(current[key])
            self.report.deleted[kind] += 1
