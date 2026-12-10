"""Read queries for the road-sign pages (ADR-004, Phase 8d)."""

from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    LegalAct,
    LegalProvision,
    Lesson,
    PanelUse,
    Sign,
    SignAsset,
    SignCategory,
    SignCategoryLesson,
    SignProvision,
    SignProvisionRole,
    SignRelation,
)

_ROLE_ORDER = list(SignProvisionRole)


class SignRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def current_act(self) -> LegalAct | None:
        """The federal act in force: no region, not replaced. None before any is imported."""
        acts = self.session.scalars(
            select(LegalAct).where(LegalAct.region.is_(None), LegalAct.replaced_by_id.is_(None))
        ).all()
        if len(acts) > 1:
            keys = ", ".join(sorted(act.key for act in acts))
            raise LookupError(f"several federal acts are in force ({keys}): set replaced_by")
        return acts[0] if acts else None

    def categories(self) -> Sequence[SignCategory]:
        query = (
            select(SignCategory)
            .options(selectinload(SignCategory.translations))
            .order_by(SignCategory.position)
        )
        return self.session.scalars(query.execution_options(populate_existing=True)).all()

    def signs(self, act_id: int, category_id: int | None = None) -> Sequence[Sign]:
        """The act's signs in its order, with their names."""
        query = (
            select(Sign)
            .options(
                selectinload(Sign.translations),
                # The image files themselves are only read by image_file().
                selectinload(Sign.assets).defer(SignAsset.data),
            )
            .where(Sign.act_id == act_id)
        )
        if category_id is not None:
            query = query.where(Sign.category_id == category_id)
        query = query.order_by(Sign.position)
        return self.session.scalars(query.execution_options(populate_existing=True)).all()

    def relations(self, sign_id: int) -> Sequence[SignRelation]:
        """Edges from and to the sign."""
        query = select(SignRelation).where(
            or_(SignRelation.sign_id == sign_id, SignRelation.related_sign_id == sign_id)
        )
        return self.session.scalars(query).all()

    def panel_uses(self, sign_id: int | None, category_id: int | None) -> Sequence[PanelUse]:
        """Rules where the sign is the panel or the main sign, or that cover the category."""
        conditions = []
        if sign_id is not None:
            conditions += [PanelUse.panel_sign_id == sign_id, PanelUse.main_sign_id == sign_id]
        if category_id is not None:
            conditions.append(PanelUse.main_category_id == category_id)
        return self.session.scalars(select(PanelUse).where(or_(*conditions))).all()

    def provisions(self, sign_id: int) -> list[tuple[SignProvisionRole, LegalProvision]]:
        """Provisions about the sign: by role (defines, cited, transitional), in act order."""
        query = (
            select(SignProvision.role, LegalProvision)
            .join(LegalProvision, LegalProvision.id == SignProvision.provision_id)
            .options(
                selectinload(LegalProvision.act).selectinload(LegalAct.translations),
                selectinload(LegalProvision.texts),
            )
            .where(SignProvision.sign_id == sign_id)
        )
        rows = [(role, provision) for role, provision in self.session.execute(query)]
        return sorted(rows, key=lambda row: (_ROLE_ORDER.index(row[0]), row[1].position))

    def category_lesson(self, category_id: int) -> tuple[Lesson, LegalProvision] | None:
        """The lesson that explains the category, with its translations and chapter, and the
        provision whose section covers it (8f)."""
        query = (
            select(Lesson, LegalProvision)
            .join(SignCategoryLesson, SignCategoryLesson.lesson_id == Lesson.id)
            .join(LegalProvision, LegalProvision.id == SignCategoryLesson.provision_id)
            .options(selectinload(Lesson.translations), selectinload(Lesson.chapter))
            .where(SignCategoryLesson.category_id == category_id)
        )
        row = self.session.execute(query).one_or_none()
        return (row[0], row[1]) if row else None

    def image_files(self) -> Sequence[tuple[str, str, str]]:
        """(file path, media type, sha256) of every image, by path."""
        query = select(SignAsset.file_path, SignAsset.media_type, SignAsset.sha256).order_by(
            SignAsset.file_path
        )
        return [
            (path, media_type, sha256) for path, media_type, sha256 in self.session.execute(query)
        ]

    def image_file(self, file_path: str) -> tuple[bytes, str] | None:
        """The file's bytes and media type."""
        row = self.session.execute(
            select(SignAsset.data, SignAsset.media_type).where(SignAsset.file_path == file_path)
        ).one_or_none()
        return (row[0], row[1]) if row else None
