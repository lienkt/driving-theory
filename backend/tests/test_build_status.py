"""The status page builder (scripts/build_status.py, make status)."""

import json
import stat
from datetime import datetime
from pathlib import Path

import yaml

from scripts import build_status as bs

REPO = Path(__file__).resolve().parents[2]

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" timestamp="2026-11-25T13:05:12.000000+01:00">
  <testcase classname="tests.db.test_constraints" name="test_a"/>
  <testcase classname="tests.db.test_constraints" name="test_b"><failure message="x"/></testcase>
  <testcase classname="tests.api.test_content_api.TestQuiz" name="test_c"/>
  <testcase classname="tests.api.test_content_api.TestQuiz" name="test_d"><skipped/></testcase>
</testsuite></testsuites>
"""


def vitest_report(base: Path) -> str:
    return json.dumps(
        {
            "startTime": 1795608000000,
            "testResults": [
                {
                    "name": str(base / "tests" / "paths.test.ts"),
                    "assertionResults": [
                        {"status": "passed", "fullName": "paths a"},
                        {"status": "failed", "fullName": "paths b"},
                    ],
                },
                {
                    "name": str(base / "tests" / "seo.test.ts"),
                    "assertionResults": [{"status": "passed"}, {"status": "skipped"}],
                },
            ],
        }
    )


def test_reads_pytest_junit_per_file(tmp_path: Path) -> None:
    report = tmp_path / "pytest.xml"
    report.write_text(JUNIT)

    run = bs.parse_pytest(report)

    assert run is not None
    files = {f.name: f for f in run.files}
    assert files["tests/db/test_constraints.py"] == bs.FileResult(
        "tests/db/test_constraints.py", 1, 1, 0
    )
    assert files["tests/api/test_content_api.py"].skipped == 1
    assert (run.passed, run.failed, run.total) == (2, 1, 4)
    assert run.failures == ("tests/db/test_constraints.py::test_b",)
    assert run.when == datetime.fromisoformat("2026-11-25T12:05:12+00:00")


def test_reads_vitest_json_with_paths_relative_to_the_frontend(tmp_path: Path) -> None:
    frontend = tmp_path / "frontend"
    report = tmp_path / "vitest.json"
    report.write_text(vitest_report(frontend))

    run = bs.parse_vitest(report, frontend)

    assert run is not None
    assert [f.name for f in run.files] == ["tests/paths.test.ts", "tests/seo.test.ts"]
    assert (run.passed, run.failed, run.total) == (2, 1, 4)
    assert run.failures == ("tests/paths.test.ts::paths b",)


def test_missing_reports_mean_not_run_yet(tmp_path: Path) -> None:
    assert bs.parse_pytest(tmp_path / "none.xml") is None
    assert bs.parse_vitest(tmp_path / "none.json", tmp_path) is None


def test_counts_content_from_the_files(tmp_path: Path) -> None:
    content = tmp_path / "content"
    (content / "speed").mkdir(parents=True)
    (content / "speed" / "_chapter.yaml").write_text("lessons: [{slug: a}, {slug: b}]\n")
    (content / "speed" / "questions.yaml").write_text("- {id: 1}\n- {id: 2}\n- {id: 3}\n")
    (content / "roads").mkdir()
    (content / "roads" / "_chapter.yaml").write_text("lessons: []\n")
    (content / "law").mkdir()  # not a chapter: no _chapter.yaml

    assert bs.count_content(content) == bs.ContentCounts(2, 2, 3)


def test_escapes_text_and_turns_backticks_into_code() -> None:
    assert bs.rich("run `make <x>` & <b>") == "run <code>make &lt;x&gt;</code> &amp; &lt;b&gt;"


def test_open_items_are_escaped_and_mark_the_recommendation() -> None:
    items = [
        {
            "kind": "yours",
            "area": "SEO",
            "title": "<script>alert(1)</script>",
            "body": ["Plain `code`"],
            "options": [{"title": "Keep", "text": "ok", "recommended": True}, {"title": "Drop"}],
        }
    ]

    rendered = bs.render_items(items)

    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert 'data-kind="yours"' in rendered
    assert rendered.count('class="option recommended"') == 1
    assert "<code>code</code>" in rendered


def test_writes_a_complete_page_even_without_git_or_results(tmp_path: Path) -> None:
    (tmp_path / "status").mkdir()
    (tmp_path / "status" / "phases.yaml").write_text(
        "headline: Almost there\nphases:\n  - {id: '1', name: One, kind: phase, status: done}\n"
        "  - {id: '2', name: Two, kind: phase, status: blocked}\n"
    )
    (tmp_path / "status" / "open-items.yaml").write_text(
        "- {kind: blocked, area: Content, title: Law text}\n"
    )
    out = tmp_path / "status" / "index.html"

    assert bs.main(["--root", str(tmp_path)]) == 0

    page = out.read_text()
    assert page.startswith("<!doctype html>")
    assert "$" not in page.split("<script>")[0]  # every template field was filled
    assert "Almost there" in page
    assert "not run yet" in page
    assert '1<span class="of">/ 2</span>' in page  # one of two phases done
    assert "Law text" in page
    assert stat.S_IMODE(out.stat().st_mode) == 0o644
    assert not list((tmp_path / "status").glob(".index-*"))  # no temp file left behind


def test_the_hand_written_status_files_are_valid() -> None:
    plan = yaml.safe_load((REPO / "status" / "phases.yaml").read_text(encoding="utf-8"))
    items = yaml.safe_load((REPO / "status" / "open-items.yaml").read_text(encoding="utf-8"))

    assert plan["headline"]
    for phase in plan["phases"]:
        assert phase["status"] in bs.STATUS_LABELS, phase
        assert phase.get("kind", "phase") in ("phase", "extra"), phase
    for item in items:
        assert item["kind"] in bs.KIND_LABELS, item
        assert item["title"] and item["area"], item
        assert sum(bool(o.get("recommended")) for o in item.get("options", [])) <= 1, item
