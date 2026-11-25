"""Pydantic models for the files in content/ (ADR-002). Field names follow the data
model in CONTEXT.md §3. Positions are not written by hand: they come from list order.
"""

from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.models.chapter import SLUG_PATTERN
from app.models.enums import Language, Region
from app.models.legal import PROVISION_KEY_PATTERN

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Slug = Annotated[str, StringConstraints(pattern=SLUG_PATTERN)]
HttpsUrl = Annotated[str, StringConstraints(pattern=r"^https://\S+$")]

RESERVED_LESSON_SLUGS = frozenset({"quiz"})


def _lesson_slug(slug: str) -> str:
    if slug in RESERVED_LESSON_SLUGS:
        raise ValueError(f'"{slug}" is reserved for the chapter quiz page')
    return slug


def _require_english(texts: dict[Language, str]) -> dict[Language, str]:
    if Language.EN not in texts:
        raise ValueError("an English (en) text is required")
    return texts


def _english_if_any(texts: dict[Language, str]) -> dict[Language, str]:
    return _require_english(texts) if texts else texts


def _regions(regions: list[Region]) -> list[Region]:
    """D5: [] means everywhere; otherwise only the specific regions, sorted."""
    if len(set(regions)) != len(regions):
        raise ValueError("a region is listed twice")
    if set(regions) == set(Region):
        raise ValueError("all three regions listed: use [] for a rule that applies everywhere")
    return sorted(regions)


LessonSlug = Annotated[Slug, AfterValidator(_lesson_slug)]
Key = Slug  # stable keys use the same kebab-case as slugs
Translated = Annotated[dict[Language, NonEmpty], AfterValidator(_require_english)]
OptionalTranslated = Annotated[dict[Language, NonEmpty], AfterValidator(_english_if_any)]
Regions = Annotated[list[Region], AfterValidator(_regions)]


class ContentModel(BaseModel):
    # Unknown fields are errors, so a typo never disappears silently.
    model_config = ConfigDict(extra="forbid", frozen=True)


# A provision of an act in content/law/ (ADR-004): "<act key>:<provision key>",
# such as "code-2024:art-10" or "code-2024:art-2.g-i".
ProvisionRef = Annotated[
    str,
    StringConstraints(pattern=f"^{SLUG_PATTERN[1:-1]}:{PROVISION_KEY_PATTERN[1:-1]}$"),
]


# --- content/<chapter>/_chapter.yaml ------------------------------------------------


class LessonEntry(ContentModel):
    slug: LessonSlug
    regions: Regions = []
    provisions: list[ProvisionRef] = []  # display order

    @model_validator(mode="after")
    def _provisions_once(self) -> LessonEntry:
        if len(set(self.provisions)) != len(self.provisions):
            raise ValueError("provisions lists a provision twice")
        return self


class ChapterFile(ContentModel):
    position: Annotated[int, Field(ge=1)]
    title: Translated
    description: OptionalTranslated = {}
    lessons: list[LessonEntry] = []  # sidebar order


# --- content/<chapter>/<lesson>.<lang>.md (front matter + Markdown body) ------------


class LessonPage(ContentModel):
    title: NonEmpty
    meta_description: NonEmpty
    body_md: NonEmpty


# --- content/<chapter>/questions.yaml -----------------------------------------------


class OptionEntry(ContentModel):
    key: Key
    correct: bool = False
    text: Translated


class QuestionEntry(ContentModel):
    key: Key  # stable forever: never reuse or rename
    lesson: LessonSlug
    provision: ProvisionRef
    regions: Regions = []
    is_serious_fault: bool = False
    prompt: Translated
    explanation: Translated
    options: Annotated[list[OptionEntry], Field(min_length=2)]  # display order

    @model_validator(mode="after")
    def _check_options(self) -> QuestionEntry:
        correct = sum(option.correct for option in self.options)
        if correct != 1:
            raise ValueError(f"needs exactly one correct option, found {correct}")
        keys = [option.key for option in self.options]
        if len(set(keys)) != len(keys):
            raise ValueError("two options share a key")
        return self

    @model_validator(mode="after")
    def _same_languages(self) -> QuestionEntry:
        """A translation is all or nothing: prompt, explanation and every option."""
        languages = set(self.prompt)
        parts = [("explanation", set(self.explanation))]
        parts += [(f"option {o.key}", set(o.text)) for o in self.options]
        for name, langs in parts:
            if langs != languages:
                expected = ", ".join(sorted(languages))
                raise ValueError(
                    f"{name} has languages {', '.join(sorted(langs))}, "
                    f"but the prompt has {expected}"
                )
        return self
