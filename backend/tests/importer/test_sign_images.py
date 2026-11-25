"""Phase 8e: sign images in content/signs/<act>/<category>/ (D7, ADR-004)."""

import hashlib
from pathlib import Path
from typing import Any

import pytest

from app.importer import ContentValidationError, load_content
from app.importer.images import image_problem
from tests.content_samples import Files, sample_files, write_content
from tests.law_sign_samples import ACT, law_sign_files

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle r="5"/></svg>'
OWN = {"file": "C43-50.svg", "variant": "50", "value": "50", "source": "own", "license": "CC0-1.0"}


def with_image(image: dict[str, Any] | None = None, **files: Any) -> Files:
    content = sample_files() | law_sign_files()
    content[f"signs/{ACT}/C.yaml"][1]["images"] = [image or OWN]
    content[f"signs/{ACT}/C/C43-50.svg"] = SVG
    for path, data in files.items():
        content[path.replace("__", "/")] = data
    return content


def errors_for(tmp_path: Path, files: Files) -> list[str]:
    with pytest.raises(ContentValidationError) as info:
        load_content(write_content(tmp_path, files))
    return [str(error) for error in info.value.errors]


def test_reads_an_image_with_its_hash(tmp_path: Path) -> None:
    tree = load_content(write_content(tmp_path, with_image()))

    c43 = next(sign for sign in tree.signs if sign.entry.code == "C43")
    [image] = c43.images
    assert (image.file_path, image.media_type) == (f"signs/{ACT}/C/C43-50.svg", "image/svg+xml")
    assert image.data == SVG.encode()
    assert image.sha256 == hashlib.sha256(SVG.encode()).hexdigest()
    assert (image.entry.variant, image.entry.value) == ("50", "50")


def test_an_image_must_exist(tmp_path: Path) -> None:
    files = with_image()
    del files[f"signs/{ACT}/C/C43-50.svg"]
    files[f"signs/{ACT}/C/other.svg"] = SVG
    assert errors_for(tmp_path, files) == [
        f"content/signs/{ACT}/C/C43-50.svg: file is missing",
        f"content/signs/{ACT}/C/other.svg: unexpected file (no sign in C.yaml uses it)",
    ]


def test_an_image_not_drawn_by_us_needs_its_source(tmp_path: Path) -> None:
    image = OWN | {"source": "wikimedia_commons"}
    [error] = errors_for(tmp_path, with_image(image))
    assert "an image that isn't our own needs source_url" in error


@pytest.mark.parametrize(
    ("svg", "problem"),
    [
        ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script/></svg>', "<script>"),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" onload="x()"/>',
            "event handlers (onload on <svg>)",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">'
            '<use href="https://example.invalid/a.svg#x"/></svg>',
            "only link inside the file",
        ),
        (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">'
            '<rect fill="url(https://example.invalid/x)"/></svg>',
            "only use url(#...)",
        ),
        ('<!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>', "DOCTYPE"),
        ('<svg xmlns="http://www.w3.org/2000/svg"/>', "needs a viewBox"),
        ("<svg viewBox='0 0 1 1'/>", "must start with <svg"),
        ("<svg", "is not valid SVG"),
    ],
)
def test_unsafe_or_broken_svgs_are_refused(svg: str, problem: str) -> None:
    assert problem in (image_problem("x.svg", svg.encode()) or "")


def test_a_plain_drawing_with_internal_references_is_fine() -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><defs><g id="a"/></defs>'
        '<use href="#a"/><rect fill="url(#a)"/></svg>'
    )
    assert image_problem("x.svg", svg.encode()) is None


def test_the_reader_reports_an_unsafe_image(tmp_path: Path) -> None:
    files = with_image(**{f"signs__{ACT}__C__C43-50.svg": SVG.replace("<circle", "<script/><c")})
    assert errors_for(tmp_path, files) == [
        f"content/signs/{ACT}/C/C43-50.svg: must not contain <script>"
    ]
