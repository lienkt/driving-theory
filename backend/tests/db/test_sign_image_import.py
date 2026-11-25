"""Phase 8e: importing sign images into sign_asset. Needs Postgres."""

import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.importer import load_content
from app.models import AssetSource, SignAsset
from app.repositories.content_import import ContentImportRepository, ImportReport
from tests.content_samples import Files, write_content
from tests.importer.test_sign_images import OWN, SVG, with_image
from tests.law_sign_samples import ACT

PATH = f"signs/{ACT}/C/C43-50.svg"


def run_import(session: Session, root: Path, files: Files) -> ImportReport:
    write_content(root, files)
    session.expire_all()
    return ContentImportRepository(session).sync(load_content(root))


def assets(session: Session) -> list[SignAsset]:
    return list(session.scalars(select(SignAsset).order_by(SignAsset.id)))


def test_imports_the_file_into_the_database(db_session: Session, tmp_path: Path) -> None:
    report = run_import(db_session, tmp_path, with_image())

    assert report.created["sign images"] == 1
    [asset] = assets(db_session)
    assert (asset.variant, asset.value, asset.file_path, asset.media_type) == (
        "50",
        "50",
        PATH,
        "image/svg+xml",
    )
    assert (asset.source, asset.license, asset.source_url) == (AssetSource.OWN, "CC0-1.0", None)
    assert asset.data == SVG.encode()
    assert asset.sha256 == hashlib.sha256(SVG.encode()).hexdigest()

    assert not run_import(db_session, tmp_path, with_image()).changed


def test_a_changed_file_replaces_the_stored_one(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, with_image())
    changed = SVG.replace('r="5"', 'r="4"')

    report = run_import(db_session, tmp_path, with_image(**{PATH.replace("/", "__"): changed}))

    assert report.updated["sign images"] == 1
    [asset] = assets(db_session)
    assert (asset.data, asset.sha256) == (
        changed.encode(),
        hashlib.sha256(changed.encode()).hexdigest(),
    )


def test_images_follow_the_files(db_session: Session, tmp_path: Path) -> None:
    run_import(db_session, tmp_path, with_image())
    files = with_image(OWN | {"variant": "70", "value": "70", "file": "C43-70.svg"})
    del files[PATH]
    files[f"signs/{ACT}/C/C43-70.svg"] = SVG

    report = run_import(db_session, tmp_path, files)

    assert (report.created["sign images"], report.deleted["sign images"]) == (1, 1)
    assert [(a.variant, a.file_path) for a in assets(db_session)] == [
        ("70", f"signs/{ACT}/C/C43-70.svg")
    ]
