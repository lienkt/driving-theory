"""T2.2 and T2.3: reading a content folder and the checks across files."""

from pathlib import Path

import pytest

from app.importer import ContentValidationError, load_content
from app.models import Language, Region
from tests.content_samples import Files, lesson_page, question, sample_files, write_content


def errors_for(tmp_path: Path, files: Files) -> list[str]:
    with pytest.raises(ContentValidationError) as info:
        load_content(write_content(tmp_path, files))
    return [str(error) for error in info.value.errors]


def test_reads_the_sample_tree(tmp_path: Path) -> None:
    tree = load_content(write_content(tmp_path, sample_files()))

    assert [chapter.slug for chapter in tree.chapters] == ["alpha", "beta"]
    alpha = tree.chapters[0]
    assert [(lesson.slug, lesson.position) for lesson in alpha.lessons] == [
        ("first", 1),
        ("second", 2),
    ]
    first = alpha.lessons[0]
    assert set(first.pages) == {Language.EN, Language.FR}
    assert first.pages[Language.FR].title == "Premier"
    assert first.pages[Language.EN].body_md == "Placeholder body."
    assert alpha.lessons[1].regions == [Region.BRUSSELS]
    assert [q.key for q in alpha.questions] == ["alpha-q1", "alpha-q2"]
    assert tree.chapters[1].lessons == []


def test_chapters_are_ordered_by_position(tmp_path: Path) -> None:
    files = sample_files()
    files["alpha/_chapter.yaml"]["position"] = 3
    tree = load_content(write_content(tmp_path, files))
    assert [chapter.slug for chapter in tree.chapters] == ["beta", "alpha"]


def test_ignores_hidden_files(tmp_path: Path) -> None:
    files = sample_files() | {".DS_Store": "x", "alpha/.DS_Store": "x"}
    load_content(write_content(tmp_path, files))


def test_signs_folder_needs_its_categories(tmp_path: Path) -> None:
    """Since Phase 8c, signs/ is read (ADR-004), no longer ignored."""
    files = sample_files() | {"signs/signs.yaml": []}
    assert "content/signs/categories.yaml: file is missing" in errors_for(tmp_path, files)


def test_missing_content_folder(tmp_path: Path) -> None:
    with pytest.raises(ContentValidationError, match="content folder not found"):
        load_content(tmp_path / "nope")


def test_a_leftover_law_references_file_is_an_error(tmp_path: Path) -> None:
    """law-references.yaml was replaced by content/law/ in Phase 8b (ADR-004)."""
    files = sample_files() | {"law-references.yaml": []}
    assert "content/law-references.yaml: unexpected file (expected folders only)" in errors_for(
        tmp_path, files
    )


def test_missing_chapter_file(tmp_path: Path) -> None:
    files = sample_files()
    del files["beta/_chapter.yaml"]
    files["beta/notes.en.md"] = lesson_page("Stray")
    assert "content/beta/_chapter.yaml: file is missing" in errors_for(tmp_path, files)


def test_bad_chapter_folder_name(tmp_path: Path) -> None:
    files = sample_files() | {"Bad_Name/_chapter.yaml": {"position": 9, "title": {"en": "B"}}}
    assert any("content/Bad_Name: folder name" in e for e in errors_for(tmp_path, files))


def test_yaml_syntax_error_names_file_and_line(tmp_path: Path) -> None:
    files = sample_files() | {"beta/_chapter.yaml": "position: 2\ntitle: [unclosed\n"}
    [error] = errors_for(tmp_path, files)
    assert error.startswith("content/beta/_chapter.yaml: not valid YAML: line ")


def test_field_errors_name_the_field(tmp_path: Path) -> None:
    files = sample_files()
    files["alpha/questions.yaml"][1]["options"][0]["text"] = {"fr": "x"}
    errors = errors_for(tmp_path, files)
    assert any(
        e.startswith("content/alpha/questions.yaml: #2 > options > #1 > text") for e in errors
    )


def test_lesson_needs_an_english_file(tmp_path: Path) -> None:
    files = sample_files()
    del files["alpha/second.en.md"]
    assert errors_for(tmp_path, files) == [
        "content/alpha/second.en.md: file is missing (English is required)"
    ]


def test_lesson_file_not_listed_in_chapter(tmp_path: Path) -> None:
    files = sample_files() | {"alpha/third.en.md": lesson_page("Third")}
    assert errors_for(tmp_path, files) == [
        'content/alpha/third.en.md: lesson "third" is not listed in _chapter.yaml'
    ]


@pytest.mark.parametrize("name", ["first.de.md", "first.md", "notes.txt"])
def test_unexpected_files(tmp_path: Path, name: str) -> None:
    files = sample_files() | {f"alpha/{name}": "x"}
    assert any(f"content/alpha/{name}: unexpected file" in e for e in errors_for(tmp_path, files))


def test_front_matter_needs_title_and_meta_description(tmp_path: Path) -> None:
    files = sample_files() | {"alpha/first.fr.md": "---\ntitle: Premier\n---\nBody\n"}
    errors = errors_for(tmp_path, files)
    assert errors == ["content/alpha/first.fr.md: meta_description: Field required"]


def test_reports_every_error_at_once(tmp_path: Path) -> None:
    files = sample_files()
    del files["alpha/second.en.md"]
    files["beta/_chapter.yaml"]["title"] = {"fr": "Bêta"}
    files["alpha/first.fr.md"] = "---\ntitle: x\n---\n"
    assert errors_for(tmp_path, files) == [
        "content/alpha/first.fr.md: body_md: String should have at least 1 character",
        "content/alpha/first.fr.md: meta_description: Field required",
        "content/alpha/second.en.md: file is missing (English is required)",
        "content/beta/_chapter.yaml: title: an English (en) text is required",
    ]


# --- T2.3: across files -----------------------------------------------------------


def test_duplicate_chapter_position(tmp_path: Path) -> None:
    files = sample_files()
    files["beta/_chapter.yaml"]["position"] = 1
    assert errors_for(tmp_path, files) == [
        'content/beta/_chapter.yaml: position 1 is also used by chapter "alpha"'
    ]


def test_duplicate_lesson_slug(tmp_path: Path) -> None:
    files = sample_files()
    files["alpha/_chapter.yaml"]["lessons"].append({"slug": "first"})
    assert errors_for(tmp_path, files) == [
        'content/alpha/_chapter.yaml: lesson "first" is listed 2 times'
    ]


def test_lesson_provisions_must_exist(tmp_path: Path) -> None:
    files = sample_files()
    files["alpha/_chapter.yaml"]["lessons"][0]["provisions"] = ["code-test:art-9", "other:art-1"]
    assert errors_for(tmp_path, files) == [
        'content/alpha/_chapter.yaml: lesson "first": provision "code-test:art-9": "art-9" is '
        "not in law/code-test/structure.yaml",
        'content/alpha/_chapter.yaml: lesson "first": provision "other:art-1": act "other" has '
        "no outline in law/",
    ]


def test_question_provision_must_exist(tmp_path: Path) -> None:
    files = sample_files()
    files["alpha/questions.yaml"][0]["provision"] = "code-test:art-9"
    assert errors_for(tmp_path, files) == [
        'content/alpha/questions.yaml: question "alpha-q1": provision "code-test:art-9": '
        '"art-9" is not in law/code-test/structure.yaml'
    ]


def test_question_lesson_must_be_in_the_same_chapter(tmp_path: Path) -> None:
    files = sample_files()
    files["beta/_chapter.yaml"]["lessons"] = [{"slug": "elsewhere"}]
    files["beta/elsewhere.en.md"] = lesson_page("Elsewhere")
    files["alpha/questions.yaml"][0]["lesson"] = "elsewhere"
    assert errors_for(tmp_path, files) == [
        'content/alpha/questions.yaml: question "alpha-q1": lesson "elsewhere" is not a '
        'lesson of chapter "alpha"'
    ]


def test_question_keys_are_unique_across_chapters(tmp_path: Path) -> None:
    files = sample_files()
    files["beta/_chapter.yaml"]["lessons"] = [{"slug": "b-lesson"}]
    files["beta/b-lesson.en.md"] = lesson_page("B")
    files["beta/questions.yaml"] = [question("alpha-q1", "b-lesson", "code-test:art-1")]
    assert errors_for(tmp_path, files) == [
        'content/beta/questions.yaml: question "alpha-q1": key is also used in alpha/questions.yaml'
    ]
