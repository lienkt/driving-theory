"""Phase 8c: upserting the law outline and the sign catalogue (ADR-004). Needs Postgres."""

from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.importer import RemovedContentError, load_content
from app.models import (
    LegalAct,
    LegalProvision,
    LegalProvisionText,
    PanelEffect,
    PanelUse,
    Sign,
    SignCategory,
    SignCategoryLesson,
    SignProvision,
    SignProvisionRole,
    SignRelation,
    SignRelationKind,
    SignTranslation,
    SignValueKind,
)
from app.repositories.content_import import ContentImportRepository, ImportReport
from tests.content_samples import Files, sample_files, write_content
from tests.law_sign_samples import ACT, act_file, law_sign_files, lesson_link_files


def run_import(session: Session, root: Path, files: Files) -> ImportReport:
    write_content(root, files)
    session.expire_all()  # like a fresh run: reload everything from the database
    return ContentImportRepository(session).sync(load_content(root))


def all_files() -> Files:
    return sample_files() | law_sign_files()


def count(session: Session, model: type[Any]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def provision(session: Session, key: str) -> LegalProvision:
    return session.scalars(select(LegalProvision).where(LegalProvision.key == key)).one()


def sign(session: Session, code: str) -> Sign:
    return session.scalars(select(Sign).where(Sign.code == code)).one()


def test_first_import_creates_the_outline_and_the_catalogue(
    db_session: Session, tmp_path: Path
) -> None:
    report = run_import(db_session, tmp_path, all_files())

    assert report.created["acts"] == 1
    assert report.created["provisions"] == 11
    assert report.created["provision headings"] == 10
    assert report.created["sign categories"] == 4
    assert report.created["signs"] == 7
    assert report.created["sign relations"] == 3
    assert report.created["panel uses"] == 2
    assert report.created["sign provision links"] == 6

    act = db_session.scalars(select(LegalAct)).one()
    assert (act.key, act.numac, act.verified) == (ACT, "2024005817", False)
    assert provision(db_session, "art-1").parent_id == provision(db_session, "ch-1.s-1").id
    point = provision(db_session, "art-66.p-1.pt-3")
    assert point.parent_id == provision(db_session, "art-66.p-1").id

    c43, c45 = sign(db_session, "C43"), sign(db_session, "C45")
    assert c43.value_kind is SignValueKind.SPEED
    assert (c43.slug, c43.position, c43.is_official_code) == ("c43", 2, True)
    light = sign(db_session, "traffic-light-red")
    assert light.is_official_code is False
    assert db_session.scalars(select(SignTranslation.name)).all() == ["Red light"]

    relations = {
        (r.sign_id, r.related_sign_id, r.kind) for r in db_session.scalars(select(SignRelation))
    }
    assert (c45.id, c43.id, SignRelationKind.ENDS) in relations
    assert (
        sign(db_session, "M33-P.2").id,
        sign(db_session, "P.2").id,
        SignRelationKind.COMPOSED_OF,
    ) in relations

    panels = {
        (p.main_sign_id, p.main_category_id, p.effect) for p in db_session.scalars(select(PanelUse))
    }
    category_c = db_session.scalars(select(SignCategory).where(SignCategory.code == "C")).one()
    assert panels == {
        (sign(db_session, "C3").id, None, PanelEffect.LABEL),
        (None, category_c.id, PanelEffect.VEHICLE_CATEGORY),
    }
    links = {
        (link.sign_id, link.provision_id, link.role)
        for link in db_session.scalars(select(SignProvision))
    }
    assert (c43.id, point.id, SignProvisionRole.CITED) in links


def test_second_import_changes_nothing(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, all_files())
    report = run_import(db_session, tmp_path, all_files())
    assert not report.changed, report.summary()


def test_relations_panels_and_links_follow_the_files(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, all_files())
    files = all_files()
    files[f"signs/{ACT}/C.yaml"][2] = {"code": "C45", "defined_in": "art-66", "ends": ["C43"]}
    files[f"signs/{ACT}/M.yaml"][0]["panel_for"].append({"category": "C", "effect": "scope"})

    report = run_import(db_session, tmp_path, files)

    assert report.deleted["sign relations"] == 1  # similar_to is gone
    assert report.created["panel uses"] == 1
    assert count(db_session, SignRelation) == 2
    assert count(db_session, PanelUse) == 3


def test_reordering_keeps_ids(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, all_files())
    ids = {code: sign(db_session, code).id for code in ("C3", "C43")}
    files = all_files()
    c_signs = files[f"signs/{ACT}/C.yaml"]
    c_signs[0], c_signs[1] = c_signs[1], c_signs[0]

    report = run_import(db_session, tmp_path, files)

    assert report.updated["signs"] == 2
    assert (sign(db_session, "C43").id, sign(db_session, "C43").position) == (ids["C43"], 1)
    assert (sign(db_session, "C3").id, sign(db_session, "C3").position) == (ids["C3"], 2)


def test_changed_heading_updates_only_that_row(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, all_files())
    files = all_files()
    files[f"law/{ACT}/structure.yaml"][2]["heading"] = {"en": "Annex one"}

    report = run_import(db_session, tmp_path, files)

    assert dict(report.updated) == {"provision headings": 1}
    annex = provision(db_session, "annex-1")
    texts = db_session.scalars(
        select(LegalProvisionText.heading).where(LegalProvisionText.provision_id == annex.id)
    ).all()
    assert texts == ["Annex one"]


@pytest.mark.parametrize(
    ("path", "change", "removed"),
    [
        (f"signs/{ACT}/C.yaml", lambda signs: signs.pop(), f"sign {ACT}/C45"),
        (f"law/{ACT}/structure.yaml", lambda outline: outline.pop(), f"provision {ACT}/annex-1"),
        (
            "signs/categories.yaml",
            lambda categories: categories.pop(),
            "sign category traffic-light",
        ),
    ],
)
def test_removed_content_is_refused(
    db_session: Session, tmp_path: Path, path: str, change: Any, removed: str
) -> None:
    run_import(db_session, tmp_path, all_files())
    files = all_files()
    change(files[path])
    if path == "signs/categories.yaml":
        del files[f"signs/{ACT}/traffic-light.yaml"]
    if path.endswith("structure.yaml"):
        files[f"signs/{ACT}/P.yaml"] = [{"code": "P.2"}]  # it was defined in annex-1

    with pytest.raises(RemovedContentError) as info:
        run_import(db_session, tmp_path, files)
    assert removed in info.value.removed


def test_an_act_can_point_to_the_act_that_replaces_it(db_session: Session, tmp_path: Path) -> None:
    files = all_files() | {
        "law/kb-test/act.yaml": act_file(numac="1975120109", replaced_by=ACT),
    }
    report = run_import(db_session, tmp_path, files)

    assert report.created["acts"] == 2
    assert "acts" not in report.updated
    old = db_session.scalars(select(LegalAct).where(LegalAct.key == "kb-test")).one()
    new = db_session.scalars(select(LegalAct).where(LegalAct.key == ACT)).one()
    assert old.replaced_by_id == new.id


# --- signs/lesson-links.yaml (8f) ---------------------------------------------------------


def test_lesson_links_follow_the_file(db_session: Session, tmp_path: Path) -> None:
    files = all_files() | lesson_link_files()
    report = run_import(db_session, tmp_path, files)
    assert report.created["sign category lessons"] == 1
    row = db_session.scalars(select(SignCategoryLesson)).one()
    category = db_session.scalars(select(SignCategory).where(SignCategory.code == "C")).one()
    assert (row.category_id, row.provision_id) == (category.id, provision(db_session, "art-66").id)

    assert not run_import(db_session, tmp_path, files).changed

    del files["signs/lesson-links.yaml"]
    report = run_import(db_session, tmp_path, files)
    assert report.deleted["sign category lessons"] == 1
    assert count(db_session, SignCategoryLesson) == 0
