"""Small builders for valid rows. Each one adds the row and flushes it, so ids exist."""

from datetime import date

from sqlalchemy.orm import Session

from app.models import (
    AssetSource,
    Chapter,
    LawReference,
    LegalAct,
    LegalProvision,
    Lesson,
    Option,
    ProvisionKind,
    Question,
    Sign,
    SignAsset,
    SignCategory,
    SignKind,
)


def make_chapter(session: Session, slug: str = "speed", position: int = 1) -> Chapter:
    chapter = Chapter(slug=slug, position=position)
    session.add(chapter)
    session.flush()
    return chapter


def make_lesson(
    session: Session, chapter: Chapter, slug: str = "speed-limits", position: int = 1
) -> Lesson:
    lesson = Lesson(chapter=chapter, slug=slug, position=position)
    session.add(lesson)
    session.flush()
    return lesson


def make_law_reference(session: Session, key: str = "speed-built-up-area") -> LawReference:
    law = LawReference(
        key=key,
        act="TODO: verify",
        article="TODO: verify",
        url_fr="https://example.invalid/fr",
        url_nl="https://example.invalid/nl",
    )
    session.add(law)
    session.flush()
    return law


def make_question(
    session: Session,
    lesson: Lesson,
    law: LawReference,
    key: str = "speed-q1",
    position: int = 1,
) -> Question:
    question = Question(
        key=key, chapter=lesson.chapter, lesson=lesson, law_reference=law, position=position
    )
    session.add(question)
    session.flush()
    return question


def make_option(
    session: Session, question: Question, key: str, position: int, is_correct: bool = False
) -> Option:
    option = Option(question=question, key=key, position=position, is_correct=is_correct)
    session.add(option)
    session.flush()
    return option


# --- law and signs (ADR-004). Placeholder data, not real legal content. ------------------


def make_act(session: Session, key: str = "code-2024") -> LegalAct:
    act = LegalAct(key=key, signed_on=date(2024, 6, 3))
    session.add(act)
    session.flush()
    return act


def make_provision(
    session: Session,
    act: LegalAct,
    key: str = "art-10",
    position: int = 1,
    kind: ProvisionKind = ProvisionKind.ARTICLE,
    number: str = "10",
    parent: LegalProvision | None = None,
) -> LegalProvision:
    provision = LegalProvision(
        act_id=act.id,
        key=key,
        position=position,
        kind=kind,
        number=number,
        parent_id=parent.id if parent else None,
    )
    session.add(provision)
    session.flush()
    return provision


def make_category(
    session: Session, code: str = "C", kind: SignKind = SignKind.PROHIBITION, position: int = 3
) -> SignCategory:
    category = SignCategory(code=code, kind=kind, position=position)
    session.add(category)
    session.flush()
    return category


def make_sign(
    session: Session,
    act: LegalAct,
    category: SignCategory,
    code: str = "C43",
    slug: str = "c43",
    position: int = 1,
) -> Sign:
    sign = Sign(act_id=act.id, category_id=category.id, code=code, slug=slug, position=position)
    session.add(sign)
    session.flush()
    return sign


def make_asset(session: Session, sign: Sign, variant: str = "default") -> SignAsset:
    asset = SignAsset(
        sign=sign,
        variant=variant,
        file_path=f"signs/test/{sign.slug}-{variant}.svg",
        media_type="image/svg+xml",
        source=AssetSource.OWN,
        license="CC0-1.0",
        sha256="0" * 64,
    )
    session.add(asset)
    session.flush()
    return asset
