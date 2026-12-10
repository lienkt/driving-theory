"""A small law outline and sign catalogue for importer tests (ADR-004).

Placeholder data: codes and keys look like the real ones; nothing else is legal content.
"""

from datetime import date
from typing import Any

from tests.content_samples import Files, lesson_page

ACT = "code-test"


def act_file(**overrides: Any) -> dict[str, Any]:
    act: dict[str, Any] = {
        "signed_on": date(2024, 6, 3),
        "numac": "2024005817",
        "in_force_from": date(2027, 6, 1),
        "title": {"en": "Test code", "fr": "Code test", "nl": "Testcode"},
        "official_url": {"fr": "https://example.invalid/fr", "nl": "https://example.invalid/nl"},
    }
    return act | overrides


def structure() -> list[dict[str, Any]]:
    """Keys in document order: ch-1, ch-1.s-1, art-1, art-2, art-2.g-i, ch-2, art-66,
    art-66.p-1, art-66.p-1.pt-3, art-72, annex-1."""
    return [
        {
            "kind": "chapter",
            "number": 1,
            "heading": {"en": "Intro", "fr": "Intro (fr)"},
            "children": [
                {
                    "kind": "section",
                    "number": 1,
                    "heading": {"en": "Scope"},
                    "children": [{"kind": "article", "number": 1, "heading": {"en": "Scope"}}],
                },
                {
                    "kind": "article",
                    "number": 2,
                    "heading": {"en": "Definitions"},
                    "children": [{"kind": "group", "number": "I", "heading": {"en": "Roads"}}],
                },
            ],
        },
        {
            "kind": "chapter",
            "number": 2,
            "heading": {"en": "Signs"},
            "children": [
                {
                    "kind": "article",
                    "number": 66,
                    "heading": {"en": "Prohibition signs"},
                    "children": [
                        {
                            "kind": "paragraph",
                            "number": 1,
                            "children": [{"kind": "point", "number": 3}],
                        }
                    ],
                },
                {"kind": "article", "number": 72, "heading": {"en": "Panels"}},
            ],
        },
        {"kind": "annex", "number": 1, "heading": {"en": "Panel symbols"}},
    ]


def categories() -> list[dict[str, Any]]:
    return [
        {"code": "C", "kind": "prohibition", "name": {"en": "Prohibition signs"}},
        {"code": "M", "kind": "supplementary_panel", "name": {"en": "Panels"}},
        {"code": "P", "kind": "panel_symbol", "name": {"en": "Panel symbols"}},
        {"code": "traffic-light", "kind": "traffic_light", "name": {"en": "Traffic lights"}},
    ]


def law_sign_files() -> Files:
    """Signs in position order: C3, C43, C45, M63, M33-P.2, P.2, traffic-light-red."""
    return {
        f"law/{ACT}/act.yaml": act_file(),
        f"law/{ACT}/structure.yaml": structure(),
        "signs/categories.yaml": categories(),
        f"signs/{ACT}/C.yaml": [
            {"code": "C3", "defined_in": "art-66"},
            {
                "code": "C43",
                "value_kind": "speed",
                "defined_in": "art-66",
                "cited_in": ["art-66.p-1.pt-3"],
            },
            {"code": "C45", "defined_in": "art-66", "ends": ["C43"], "similar_to": ["C43"]},
        ],
        f"signs/{ACT}/M.yaml": [
            {
                "code": "M63",
                "defined_in": "art-72",
                "panel_for": [{"sign": "C3", "effect": "label"}],
            },
            {
                "code": "M33-P.2",
                "composed_of": ["P.2"],
                "panel_for": [{"category": "C", "effect": "vehicle_category"}],
            },
        ],
        f"signs/{ACT}/P.yaml": [{"code": "P.2", "defined_in": "annex-1"}],
        f"signs/{ACT}/traffic-light.yaml": [
            {"code": "traffic-light-red", "name": {"en": "Red light"}},
        ],
    }


def lesson_link_files() -> Files:
    """A lesson that explains art-66 (category C), and lesson-links.yaml pointing at it (8f).
    Its pages have an "## Art. 66 — …" section in en and fr; nl is not translated."""
    return {
        "gamma/_chapter.yaml": {
            "position": 3,
            "title": {"en": "Gamma"},
            "lessons": [{"slug": "road-signs", "provisions": [f"{ACT}:art-1", f"{ACT}:art-66"]}],
        },
        "gamma/road-signs.en.md": lesson_page(
            "Signs (test)", "## Art. 1 — Scope\n\nText.\n\n## Art. 66 — Prohibition (test)\n\nText."
        ),
        "gamma/road-signs.fr.md": lesson_page(
            "Signaux (test)", "## Art. 66 — Interdiction (test)\n\nTexte."
        ),
        "signs/lesson-links.yaml": [
            {
                "category": "C",
                "chapter": "gamma",
                "lesson": "road-signs",
                "provision": f"{ACT}:art-66",
            }
        ],
    }
