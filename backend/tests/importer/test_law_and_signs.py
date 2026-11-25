"""Phase 8c: reading content/law/ and content/signs/ and checking them (ADR-004)."""

from pathlib import Path
from typing import Any

import pytest

from app.importer import ContentValidationError, load_content
from app.models import Language, ProvisionKind
from scripts import import_content
from tests.content_samples import Files, sample_files, write_content
from tests.law_sign_samples import ACT, act_file, law_sign_files, structure


def files_with(**changes: Any) -> Files:
    files = sample_files() | law_sign_files()
    for path, data in changes.items():
        files[path.replace("__", "/")] = data
    return files


def errors_for(tmp_path: Path, files: Files) -> list[str]:
    with pytest.raises(ContentValidationError) as info:
        load_content(write_content(tmp_path, files))
    return [str(error) for error in info.value.errors]


def test_reads_the_outline_with_derived_keys_and_document_order(tmp_path: Path) -> None:
    tree = load_content(write_content(tmp_path, sample_files() | law_sign_files()))

    [act] = tree.acts
    assert act.key == ACT
    assert act.act.numac == "2024005817"
    provisions = {p.key: p for p in act.provisions}
    assert list(provisions) == [
        "ch-1",
        "ch-1.s-1",
        "art-1",
        "art-2",
        "art-2.g-i",
        "ch-2",
        "art-66",
        "art-66.p-1",
        "art-66.p-1.pt-3",
        "art-72",
        "annex-1",
    ]
    assert [p.position for p in act.provisions] == list(range(1, 12))
    assert provisions["art-1"].parent_key == "ch-1.s-1"
    assert provisions["art-66.p-1.pt-3"].parent_key == "art-66.p-1"
    assert provisions["art-66.p-1.pt-3"].kind is ProvisionKind.POINT
    assert provisions["art-66.p-1.pt-3"].number == "3"
    assert provisions["ch-1"].heading == {Language.EN: "Intro", Language.FR: "Intro (fr)"}


def test_reads_signs_in_category_order_then_list_order(tmp_path: Path) -> None:
    tree = load_content(write_content(tmp_path, sample_files() | law_sign_files()))

    assert [c.code for c in tree.sign_categories] == ["C", "M", "P", "traffic-light"]
    assert [(s.entry.code, s.position, s.slug) for s in tree.signs] == [
        ("C3", 1, "c3"),
        ("C43", 2, "c43"),
        ("C45", 3, "c45"),
        ("M63", 4, "m63"),
        ("M33-P.2", 5, "m33-p-2"),
        ("P.2", 6, "p-2"),
        ("traffic-light-red", 7, "traffic-light-red"),
    ]


def test_numac_and_numbers_may_be_written_as_numbers(tmp_path: Path) -> None:
    files = files_with(**{f"law__{ACT}__act.yaml": act_file(numac=2024005817)})
    tree = load_content(write_content(tmp_path, files))
    assert tree.acts[0].act.numac == "2024005817"


@pytest.mark.parametrize("numac", ["123", "2024-005817", 20240058170])
def test_numac_has_ten_digits(tmp_path: Path, numac: object) -> None:
    files = files_with(**{f"law__{ACT}__act.yaml": act_file(numac=numac)})
    assert any("numac" in error for error in errors_for(tmp_path, files))


def test_outline_nodes_must_sit_in_an_allowed_parent(tmp_path: Path) -> None:
    outline = structure()
    outline[1]["children"][0]["children"][0]["children"] = [{"kind": "article", "number": 5}]
    files = files_with(**{f"law__{ACT}__structure.yaml": outline})
    assert f'content/law/{ACT}/structure.yaml: "art-5" (article) cannot be inside ' in "\n".join(
        errors_for(tmp_path, files)
    )


def test_an_article_number_is_used_once(tmp_path: Path) -> None:
    outline = [*structure(), {"kind": "article", "number": 1}]
    files = files_with(**{f"law__{ACT}__structure.yaml": outline})
    assert f'content/law/{ACT}/structure.yaml: "art-1" is listed twice' in errors_for(
        tmp_path, files
    )


def test_replaced_by_must_be_another_act(tmp_path: Path) -> None:
    files = files_with(**{f"law__{ACT}__act.yaml": act_file(replaced_by="nowhere")})
    assert (
        f'content/law/{ACT}/act.yaml: replaced_by "nowhere" must be another act in law/'
        in errors_for(tmp_path, files)
    )


def test_signs_need_an_act_with_a_law_folder(tmp_path: Path) -> None:
    files = sample_files() | law_sign_files() | {"signs/other/C.yaml": [{"code": "C1"}]}
    assert 'content/signs/other/C.yaml: act "other" has no folder in law/' in errors_for(
        tmp_path, files
    )


def test_a_sign_file_must_name_a_known_category(tmp_path: Path) -> None:
    files = sample_files() | law_sign_files() | {f"signs/{ACT}/X.yaml": [{"code": "X1"}]}
    assert any(
        error.startswith(f"content/signs/{ACT}/X.yaml: unexpected file")
        for error in errors_for(tmp_path, files)
    )


def test_official_codes_start_with_their_category(tmp_path: Path) -> None:
    files = files_with(**{f"signs__{ACT}__P.yaml": [{"code": "P.2"}, {"code": "Q.1"}]})
    assert f'content/signs/{ACT}/P.yaml: sign "Q.1" must start with "P"' in errors_for(
        tmp_path, files
    )


def test_a_code_is_listed_once_per_act(tmp_path: Path) -> None:
    files = files_with(**{f"signs__{ACT}__P.yaml": [{"code": "P.2"}, {"code": "P.2"}]})
    assert f'content/signs/{ACT}/P.yaml: sign "P.2" is listed twice for this act' in errors_for(
        tmp_path, files
    )


def test_references_must_exist(tmp_path: Path) -> None:
    signs = [
        {"code": "C3", "defined_in": "art-99"},
        {"code": "C43", "ends": ["C99"]},
        {"code": "C45", "panel_for": [{"sign": "C3", "effect": "label"}]},
    ]
    errors = errors_for(tmp_path, files_with(**{f"signs__{ACT}__C.yaml": signs}))
    path = f"content/signs/{ACT}/C.yaml"
    assert f'{path}: sign "C3": provision "art-99" is not in law/{ACT}/structure.yaml' in errors
    assert f'{path}: sign "C43": ends "C99" is not a sign of this act' in errors
    assert f'{path}: sign "C45": panel_for is only for supplementary panels' in errors


def test_a_verified_sign_needs_all_names_and_its_article(tmp_path: Path) -> None:
    files = files_with(**{f"signs__{ACT}__P.yaml": [{"code": "P.2", "verified": True}]})
    assert any("a verified sign needs a name" in error for error in errors_for(tmp_path, files))


def test_check_prints_law_and_sign_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_content(tmp_path, sample_files() | law_sign_files())
    assert import_content.main([str(tmp_path), "--check"]) == 0
    out = capsys.readouterr().out
    assert "Law and signs (ADR-004): 1 acts, 11 provisions, 4 sign categories, 7 signs." in out
    assert (
        "Not yet verified against the Moniteur belge (D9): 1 acts, 11 provisions, 7 signs." in out
    )
