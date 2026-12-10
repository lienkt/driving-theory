"""Write a validated content tree to the database (ADR-002, ADR-004).

- Rows are matched by slug or key, so ids stay stable across imports.
- Only values that differ are written: a second run issues no UPDATE at all.
- Chapters, lessons, questions and options are never deleted. If content/ lost one,
  RemovedContentError is raised before anything is written.
- Translations and lesson ↔ provision links follow the files: a removed ``fr`` file
  deletes that translation (the site then falls back to English).
- The law outline and the sign catalogue follow the same rules; they are written first,
  by ``law_sign_import.py``, so lessons and questions can cite their provisions.
- The lesson section of each sign category (8f) is written last: it points at a lesson's
  provision link, so that link must exist first. These rows follow lesson-links.yaml.

The caller owns the transaction: on any exception, roll back.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.importer.errors import RemovedContentError
from app.importer.law_schemas import CategoryLessonEntry
from app.importer.reader import ChapterContent, ContentTree, LessonContent
from app.importer.schemas import QuestionEntry
from app.models import (
    Chapter,
    ChapterTranslation,
    LegalProvision,
    Lesson,
    LessonProvision,
    LessonTranslation,
    Option,
    OptionTranslation,
    Question,
    QuestionTranslation,
    SignCategory,
    SignCategoryLesson,
)
from app.repositories.import_base import ImportReport, RowWriter
from app.repositories.law_sign_import import LawAndSignImport

__all__ = ["ContentImportRepository", "ImportReport"]

Provisions = Mapping[str, LegalProvision]  # by "<act key>:<provision key>"


class ContentImportRepository(RowWriter):
    def __init__(self, session: Session) -> None:
        super().__init__(session, ImportReport())

    def sync(self, tree: ContentTree) -> ImportReport:
        law_and_signs = LawAndSignImport(self.session, self.report)
        self._refuse_removals(tree, law_and_signs.removed(tree))
        provisions = law_and_signs.sync(tree)
        chapters = self._sync_chapters(tree.chapters)
        lessons: dict[tuple[str, str], Lesson] = {}
        for content in tree.chapters:
            lessons |= self._sync_lessons(chapters[content.slug], content.lessons, provisions)
        self._sync_questions(tree.chapters, chapters, lessons, provisions)
        self._sync_category_lessons(tree.category_lessons, lessons, provisions)
        self.session.flush()
        return self.report

    # --- removals -----------------------------------------------------------------

    def _refuse_removals(self, tree: ContentTree, also_removed: Sequence[str]) -> None:
        chapters = {chapter.slug for chapter in tree.chapters}
        lessons = {(c.slug, lesson.slug) for c in tree.chapters for lesson in c.lessons}
        questions = {q.key: q for c in tree.chapters for q in c.questions}

        removed = list(also_removed)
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
        self, chapter: Chapter, contents: Sequence[LessonContent], provisions: Provisions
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
            self._sync_lesson_provisions(lesson, content.provisions, provisions)
        return {(chapter.slug, slug): lesson for slug, lesson in existing.items()}

    def _sync_lesson_provisions(
        self, lesson: Lesson, refs: Sequence[str], provisions: Provisions
    ) -> None:
        links = {link.provision_id: link for link in lesson.provisions}
        wanted = {provisions[ref].id: position for position, ref in enumerate(refs, start=1)}
        removed = [link for pid, link in links.items() if pid not in wanted]
        for link in removed:
            lesson.provisions.remove(link)
            self.report.deleted["lesson provisions"] += 1
        # (lesson_id, position) is unique: delete the links that go and move reordered
        # ones out of the way before any new link takes a position.
        moving = [
            link for pid, link in links.items() if pid in wanted and link.position != wanted[pid]
        ]
        for index, link in enumerate(moving, start=1):
            link.position = -index
        if removed or moving:
            self.session.flush()
        for provision_id, position in wanted.items():
            current = links.get(provision_id)
            if current is None:
                new = LessonProvision(lesson=lesson, provision_id=provision_id, position=position)
                self._create(new, "lesson provisions")
            elif current in moving:
                current.position = position
                self.report.updated["lesson provisions"] += 1
            else:
                self._assign(current, {"position": position}, "lesson provisions")

    # --- the lesson section of each sign category (8f) ---------------------------------

    def _sync_category_lessons(
        self,
        entries: Sequence[CategoryLessonEntry],
        lessons: Mapping[tuple[str, str], Lesson],
        provisions: Provisions,
    ) -> None:
        self.session.flush()  # the lesson provision links they point at must exist
        categories = {c.code: c for c in self.session.scalars(select(SignCategory))}
        current = {row.category_id: row for row in self.session.scalars(select(SignCategoryLesson))}
        wanted = {
            categories[entry.category].id: {
                "lesson_id": lessons[(entry.chapter, entry.lesson)].id,
                "provision_id": provisions[entry.provision].id,
            }
            for entry in entries
        }
        for category_id, old in current.items():
            if category_id not in wanted:
                self.session.delete(old)
                self.report.deleted["sign category lessons"] += 1
        for category_id, values in wanted.items():
            row = current.get(category_id)
            if row is None:
                new = SignCategoryLesson(category_id=category_id, **values)
                self._create(new, "sign category lessons")
            else:
                self._assign(row, values, "sign category lessons")

    # --- questions and options ------------------------------------------------------

    def _sync_questions(
        self,
        contents: Sequence[ChapterContent],
        chapters: Mapping[str, Chapter],
        lessons: Mapping[tuple[str, str], Lesson],
        provisions: Provisions,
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
                "provision": provisions[entry.provision],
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
