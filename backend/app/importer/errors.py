"""Content errors: every message names the file and, where possible, the field."""

from dataclasses import dataclass

from pydantic import ValidationError


@dataclass(frozen=True, order=True)
class ContentError:
    path: str  # relative to the content root, e.g. "speed/questions.yaml"
    message: str

    def __str__(self) -> str:
        return f"content/{self.path}: {self.message}"


class ContentValidationError(Exception):
    """Raised when content/ is invalid. Nothing has been written to the database."""

    def __init__(self, errors: list[ContentError]) -> None:
        self.errors = sorted(errors)
        super().__init__("\n".join(str(error) for error in self.errors))


class RemovedContentError(Exception):
    """Raised when the database holds content that content/ no longer has.

    Ids must stay stable (CONTEXT.md §3), so the importer never deletes chapters,
    lessons, questions, options or law references. Nothing has been written.
    """

    def __init__(self, removed: list[str]) -> None:
        self.removed = sorted(removed)
        lines = [f"  - {item}" for item in self.removed]
        super().__init__(
            "content/ no longer contains these items, which are in the database:\n"
            + "\n".join(lines)
            + "\nRestore them, or ask the owner how to retire them (removing a lesson"
            " also breaks its published URL)."
        )


def _location(loc: tuple[int | str, ...]) -> str:
    """(2, "options", 0, "text") -> "#3 > options > #1 > text" (numbered from 1)."""
    return " > ".join(f"#{part + 1}" if isinstance(part, int) else part for part in loc)


def from_validation_error(path: str, error: ValidationError) -> list[ContentError]:
    errors = []
    for detail in error.errors(include_url=False):
        where = _location(detail["loc"])
        message = detail["msg"].removeprefix("Value error, ")
        errors.append(ContentError(path, f"{where}: {message}" if where else message))
    return errors
