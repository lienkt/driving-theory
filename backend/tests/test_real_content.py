"""The real content/ folder is always valid (T2.6). No database needed."""

from pathlib import Path

import pytest

from app.importer import ContentTree, load_content
from app.models import Language

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"

# CONTEXT.md §1, Scope: the sidebar order is fixed.
CHAPTERS = [
    ("public-roads", "Public roads"),
    ("road-users", "Road users"),
    ("speed", "Speed"),
    ("crossing-passing-and-overtaking", "Crossing, passing and overtaking"),
    ("priority", "Priority \u2013 right of way"),
    ("positioning-and-parking", "Positioning and parking"),
    ("miscellanea", "Miscellanea"),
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
