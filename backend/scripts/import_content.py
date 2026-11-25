"""Validate content/ and upsert it into the database (ADR-002).

Usage (from backend/):
    uv run python -m scripts.import_content [CONTENT_DIR] [--check]

Exit codes: 0 success, 1 invalid or removed content (nothing written).
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.session import get_engine
from app.importer import ContentValidationError, RemovedContentError, load_content
from app.repositories.content_import import ContentImportRepository

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"


def main(
    argv: Sequence[str] | None = None,
    session_factory: Callable[[], Session] | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("content_dir", nargs="?", type=Path, default=DEFAULT_CONTENT_DIR)
    parser.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = parser.parse_args(argv)

    try:
        tree = load_content(args.content_dir)
    except ContentValidationError as error:
        print(f"{len(error.errors)} content error(s); nothing was imported:", file=sys.stderr)
        for item in error.errors:
            print(f"  {item}", file=sys.stderr)
        return 1

    lessons = sum(len(chapter.lessons) for chapter in tree.chapters)
    questions = sum(len(chapter.questions) for chapter in tree.chapters)
    print(
        f"Content is valid: {len(tree.chapters)} chapters, {lessons} lessons, "
        f"{questions} questions, {len(tree.law_references)} law references."
    )
    unverified = [law.key for law in tree.law_references if not law.verified]
    if unverified:
        print(f"Law references still to verify (TODO: verify): {', '.join(unverified)}")
    if tree.acts or tree.signs:
        provisions = [p for act in tree.acts for p in act.provisions]
        print(
            f"Law and signs (ADR-004): {len(tree.acts)} acts, {len(provisions)} provisions, "
            f"{len(tree.sign_categories)} sign categories, {len(tree.signs)} signs."
        )
        to_check = (
            sum(not act.act.verified for act in tree.acts),
            sum(not p.verified for p in provisions),
            sum(not sign.entry.verified for sign in tree.signs),
        )
        if any(to_check):
            print(
                "Not yet verified against the Moniteur belge (D9): "
                f"{to_check[0]} acts, {to_check[1]} provisions, {to_check[2]} signs."
            )
    if args.check:
        return 0

    factory = session_factory or (lambda: Session(get_engine()))
    try:
        with factory() as session, session.begin():
            report = ContentImportRepository(session).sync(tree)
    except RemovedContentError as error:
        print(f"{error}\nNothing was imported.", file=sys.stderr)
        return 1
    print(report.summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
