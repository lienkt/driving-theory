"""The real content/ folder is always valid (T2.6). No database needed."""

from pathlib import Path

import pytest

from app.importer import ContentTree, load_content
from app.models import Language

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"

# D8 (changed 2026-11-27): the chapters follow the Titles of the 1975 Royal Decree.
CHAPTERS = [
    ("title-1", "Title I \u2014 Preliminary provisions"),
    ("title-2", "Title II \u2014 Rules for using the public road"),
    ("title-3", "Title III \u2014 Road signs"),
    ("titles-4-5", "Titles IV and V \u2014 Technical and final provisions"),
]


@pytest.fixture(scope="module")
def tree() -> ContentTree:
    if not CONTENT_DIR.exists():  # e.g. inside the backend Docker image
        pytest.skip(f"{CONTENT_DIR} not available")
    return load_content(CONTENT_DIR)


def test_content_is_valid_and_chapters_are_in_order(tree: ContentTree) -> None:
    assert [(c.slug, c.title[Language.EN]) for c in tree.chapters] == CHAPTERS
    assert [c.position for c in tree.chapters] == list(range(1, len(CHAPTERS) + 1))


def test_nothing_is_marked_verified_without_the_owner(tree: ContentTree) -> None:
    # Only the owner flips verified to true, after checking the Moniteur belge (D9).
    # Update this test when the owner confirms the first act, provision or sign.
    assert not any(act.act.verified for act in tree.acts)
    assert not any(p.verified for act in tree.acts for p in act.provisions)
    assert not any(sign.entry.verified for sign in tree.signs)


def test_every_lesson_cites_a_provision(tree: ContentTree) -> None:
    for chapter in tree.chapters:
        for lesson in chapter.lessons:
            assert lesson.provisions, f"{chapter.slug}/{lesson.slug}"
