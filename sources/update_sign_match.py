"""Build sign/source crosswalk and visual-review progress JSON files."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SIGN_ROOT = ROOT / "content/signs/code-2024"
SOURCE_ROOT = ROOT / "sources/sign_images"
MATCH_PATH = ROOT / "sources/match_name_sign.json"
RESULT_PATH = ROOT / "sources/matching_and_correct_result.json"

# These were compared visually with their official PNG references and redrawn
# as vector paths. Other assets remain unreviewed until a visual comparison.
FIXED = {
    "A/A1a.svg": "Moved the arrowhead to the upper-left end of the bend.",
    "A/A1b.svg": "Moved the arrowhead to the upper-right end of the bend.",
    "A/A1c.svg": "Moved the arrowhead to the top of the first bend.",
    "A/A1d.svg": "Moved the arrowhead to the top of the first bend.",
}


def source_candidates(stem: str, available: set[str]) -> list[str]:
    if stem in available:
        return [stem]

    # YAML sometimes names a drawing variant (for example A3-10 or M15-left),
    # while the source table stores the code in its first column and uses
    # numbered suffixes when one row contains several images.
    base = stem.split("-", maxsplit=1)[0]
    candidates: set[str] = set()
    for candidate in available:
        remainder = candidate[len(base) :] if candidate.startswith(base) else "!"
        if not remainder or re.fullmatch(r"(?:_[0-9]+|[a-z].*)", remainder, re.IGNORECASE):
            candidates.add(candidate)
    return sorted(candidates)


def read_signs() -> list[tuple[str, str, str]]:
    assets: list[tuple[str, str, str]] = []
    for yaml_path in sorted(SIGN_ROOT.glob("*.yaml")):
        text = yaml_path.read_text(encoding="utf-8")
        blocks = re.split(r"(?m)^- code: ", text)[1:]
        for block in blocks:
            code = block.splitlines()[0].strip()
            for filename in re.findall(r"file:\s*[\"']?([^\"'}\s]+\.svg)", block):
                assets.append((yaml_path.stem, code, filename))
    return assets


def main() -> None:
    available = {path.stem for path in SOURCE_ROOT.glob("*.png")}
    grouped_matches: dict[str, dict[str, dict[str, object]]] = defaultdict(dict)
    progress: dict[str, list[dict[str, object]]] = {
        "fixed": [],
        "no_need_to_fix": [],
        "source_match_pending_visual_review": [],
        "ambiguous_source_match": [],
        "cannot_find_source": [],
    }

    for group, code, filename in read_signs():
        stem = Path(filename).stem
        relative_file = f"content/signs/code-2024/{group}/{filename}"
        candidates = source_candidates(stem, available)
        candidate_paths = [f"sources/sign_images/{candidate}.png" for candidate in candidates]
        key = f"{group}/{filename}"
        if key in FIXED:
            status = "fixed"
            progress[status].append(
                {
                    "file": relative_file,
                    "sourceImages": candidate_paths,
                    "change": FIXED[key],
                }
            )
        elif not candidates:
            status = "cannot_find_source"
            progress[status].append({"file": relative_file, "code": code})
        elif stem not in available or len(candidates) > 1:
            status = "ambiguous_source_match"
            progress[status].append(
                {"file": relative_file, "code": code, "sourceImages": candidate_paths}
            )
        else:
            status = "source_match_pending_visual_review"
            progress[status].append(
                {"file": relative_file, "code": code, "sourceImages": candidate_paths}
            )

        grouped_matches[group][filename] = {
            "code": code,
            "sourceImages": candidate_paths,
            "status": status,
        }

    MATCH_PATH.write_text(
        json.dumps(dict(sorted(grouped_matches.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    summary = {status: len(entries) for status, entries in progress.items()}
    summary["total"] = sum(summary.values())
    result = {"summary": summary, **progress}
    RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Mapped {summary['total']} SVG assets.")
    print(f"Review status counts: {summary}")


if __name__ == "__main__":
    main()
