"""Write a validated content tree to the database (ADR-002).

- Rows are matched by slug or key, so ids stay stable across imports.
- Only values that differ are written: a second run issues no UPDATE at all.
- Chapters, lessons, questions, options and law references are never deleted.
  If content/ lost one, RemovedContentError is raised before anything is written.
- Translations and lesson ↔ law links follow the files: a removed ``fr`` file deletes
  that translation (the site then falls back to English).

The caller owns the transaction: on any exception, roll back.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.importer.errors import RemovedContentError
from app.importer.reader import ChapterContent, ContentTree, LessonContent
from app.importer.schemas import QuestionEntry
from app.models import (
    Chapter,
    ChapterTranslation,
    Language,
    LawReference,
    Lesson,
    LessonLawReference,
    LessonTranslation,
    Option,
    OptionTranslation,
    Question,
    QuestionTranslation,
)

Positioned = Chapter | Lesson | Question | Option
Translation = ChapterTranslation | LessonTranslation | QuestionTranslation | OptionTranslation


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


class ContentImportRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.report = ImportReport()

    def sync(self, tree: ContentTree) -> ImportReport:
        self._refuse_removals(tree)
        laws = self._sync_law_references(tree)
        chapters = self._sync_chapters(tree.chapters)
        lessons: dict[tuple[str, str], Lesson] = {}
        for content in tree.chapters:
            lessons |= self._sync_lessons(chapters[content.slug], content.lessons, laws)
        self._sync_questions(tree.chapters, chapters, lessons, laws)
        self.session.flush()
        return self.report

    # --- removals -----------------------------------------------------------------

    def _refuse_removals(self, tree: ContentTree) -> None:
        laws = {law.key for law in tree.law_references}
        chapters = {chapter.slug for chapter in tree.chapters}
        lessons = {(c.slug, lesson.slug) for c in tree.chapters for lesson in c.lessons}
        questions = {q.key: q for c in tree.chapters for q in c.questions}

        removed = [
            f"law reference {key}"
            for key in self.session.scalars(select(LawReference.key))
            if key not in laws
        ]
        removed += [
            f"chapter {slug}"
            for slug in self.session.scalars(select(Chapter.slug))
            if slug not in chapters
        ]
        lesson_rows = self.session.execute(select(Chapter.slug, Lesson.slug).join(Lesson.chapter))
        removed += [
            f"lesson {chapter}/{lesson}"
            for chapter, lesson in lesson_rows
            if (chapter, lesson) not in lessons
        ]
        option_rows = self.session.execute(
            select(Question.key, Option.key).outerjoin(Question.options)
        )
        for question_key, option_key in option_rows:
            question = questions.get(question_key)
            if question is None:
                removed.append(f"question {question_key}")
            elif option_key is not None and option_key not in {o.key for o in question.options}:
                removed.append(f"option {option_key} of question {question_key}")
        if removed:
            raise RemovedContentError(sorted(set(removed)))

    # --- law references -------------------------------------------------------------

    def _sync_law_references(self, tree: ContentTree) -> dict[str, LawReference]:
        existing = {law.key: law for law in self.session.scalars(select(LawReference))}
        for entry in tree.law_references:
            values = entry.model_dump()
            law = existing.get(entry.key)
            if law is None:
                existing[entry.key] = self._create(LawReference(**values), "law references")
            else:
                self._assign(law, values, "law references")
        return existing

    # --- chapters ---------------------------------------------------------------------

    def _sync_chapters(self, contents: Sequence[ChapterContent]) -> dict[str, Chapter]:
        existing = {chapter.slug: chapter for chapter in self.session.scalars(select(Chapter))}
        self._park([(existing[c.slug], c.position) for c in contents if c.slug in existing])
        for content in contents:
            chapter = existing.get(content.slug)
            if chapter is None:
                chapter = Chapter(slug=content.slug, position=content.position)
                existing[content.slug] = self._create(chapter, "chapters")
            else:
                self._assign(chapter, {"position": content.position}, "chapters")
            texts = {
                lang: {"title": title, "description": content.description.get(lang)}
                for lang, title in content.title.items()
            }
            self._sync_translations(
                chapter.translations,
                texts,
                ChapterTranslation,
                {"chapter": chapter},
                "chapter translations",
            )
        return existing

    # --- lessons ----------------------------------------------------------------------

    def _sync_lessons(
        self, chapter: Chapter, contents: Sequence[LessonContent], laws: Mapping[str, LawReference]
    ) -> dict[tuple[str, str], Lesson]:
        existing = {lesson.slug: lesson for lesson in chapter.lessons}
        self._park([(existing[c.slug], c.position) for c in contents if c.slug in existing])
        for content in contents:
            lesson = existing.get(content.slug)
            values = {"position": content.position, "regions": content.regions}
            if lesson is None:
                lesson = Lesson(chapter=chapter, slug=content.slug, **values)
                existing[content.slug] = self._create(lesson, "lessons")
            else:
                self._assign(lesson, values, "lessons")
            self._sync_translations(
                lesson.translations,
                {lang: page.model_dump() for lang, page in content.pages.items()},
                LessonTranslation,
                {"lesson": lesson},
                "lesson translations",
            )
            self._sync_lesson_law_references(lesson, content.law_refs, laws)
        return {(chapter.slug, slug): lesson for slug, lesson in existing.items()}

    def _sync_lesson_law_references(
        self, lesson: Lesson, keys: Sequence[str], laws: Mapping[str, LawReference]
    ) -> None:
        links = {link.law_reference.key: link for link in lesson.law_references}
        for position, key in enumerate(keys, start=1):
            link = links.get(key)
            if link is None:
                link = LessonLawReference(lesson=lesson, law_reference=laws[key], position=position)
                self._create(link, "lesson law references")
            else:
                self._assign(link, {"position": position}, "lesson law references")
        for key, link in links.items():
            if key not in keys:
                lesson.law_references.remove(link)
                self.report.deleted["lesson law references"] += 1

    # --- questions and options ------------------------------------------------------

    def _sync_questions(
        self,
        contents: Sequence[ChapterContent],
        chapters: Mapping[str, Chapter],
        lessons: Mapping[tuple[str, str], Lesson],
        laws: Mapping[str, LawReference],
    ) -> None:
        existing = {question.key: question for question in self.session.scalars(select(Question))}
        wanted = [
            (chapter, position, entry)
            for chapter in contents
            for position, entry in enumerate(chapter.questions, start=1)
        ]
        # A question may move to another chapter, so park across all chapters at once.
        self._park([(existing[e.key], p) for _, p, e in wanted if e.key in existing])
        for chapter, position, entry in wanted:
            values: dict[str, Any] = {
                "chapter": chapters[chapter.slug],
                "lesson": lessons[(chapter.slug, entry.lesson)],
                "law_reference": laws[entry.law_ref],
                "position": position,
                "regions": entry.regions,
                "is_serious_fault": entry.is_serious_fault,
            }
            question = existing.get(entry.key)
            if question is None:
                question = self._create(Question(key=entry.key, **values), "questions")
            else:
                self._assign(question, values, "questions")
            texts = {
                lang: {"prompt": prompt, "explanation": entry.explanation[lang]}
                for lang, prompt in entry.prompt.items()
            }
            self._sync_translations(
                question.translations,
                texts,
                QuestionTranslation,
                {"question": question},
                "question translations",
            )
            self._sync_options(question, entry)

    def _sync_options(self, question: Question, entry: QuestionEntry) -> None:
        existing = {option.key: option for option in question.options}
        positions = {option.key: p for p, option in enumerate(entry.options, start=1)}
        self._park([(existing[key], p) for key, p in positions.items() if key in existing])
        # At most one correct option at any moment (partial unique index): clear the
        # old correct option before marking the new one.
        correct = {option.key: option.correct for option in entry.options}
        losing = [o for key, o in existing.items() if o.is_correct and not correct[key]]
        for previous in losing:
            previous.is_correct = False
        if losing:
            self.session.flush()

        for option_entry in entry.options:
            values = {"position": positions[option_entry.key], "is_correct": option_entry.correct}
            option = existing.get(option_entry.key)
            if option is None:
                option = Option(question=question, key=option_entry.key, **values)
                self._create(option, "options")
            elif option in losing:
                self.report.updated["options"] += 1
                self._assign(option, values, None)
            else:
                self._assign(option, values, "options")
            self._sync_translations(
                option.translations,
                {lang: {"text": text} for lang, text in option_entry.text.items()},
                OptionTranslation,
                {"option": option},
                "option translations",
            )

    # --- helpers ----------------------------------------------------------------------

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
