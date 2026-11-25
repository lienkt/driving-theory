"""Build status/index.html, the project status page that refreshes itself.

Usage (from backend/):
    uv run python -m scripts.build_status [--root REPO] [--out FILE]

Measured: git (branch, commits, unpushed, uncommitted), the last test runs
(status/.data/, written by `make test-backend`, `make test-frontend`, `make check-build`),
the pre-rendered build, content/ counts and the pinned versions. Hand-written:
status/phases.yaml and status/open-items.yaml. Rebuilt by `make status`, the
post-commit hook and every test target. The page reloads itself every 30 s.
"""

import argparse
import html
import json
import os
import platform
import re
import subprocess
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from string import Template
from typing import Any

import yaml

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = Path(__file__).with_name("status_page.html")
DATA_DIR = Path("status/.data")
PYTEST_FILE = "pytest.xml"
VITEST_FILE = "vitest.json"
CHECK_BUILD_FILE = "check-build.json"
RELOAD_SECONDS = 30

BACKEND_STACK = (
    "fastapi",
    "pydantic",
    "sqlalchemy",
    "alembic",
    "psycopg",
    "pyyaml",
    "python-frontmatter",
    "pytest",
    "ruff",
    "mypy",
)
FRONTEND_STACK = (
    "react",
    "react-router",
    "vite",
    "typescript",
    "tailwindcss",
    "i18next",
    "react-i18next",
    "openapi-fetch",
    "vitest",
)
KIND_LABELS = {"blocked": "Blocked", "yours": "Your call", "setup": "Setup", "later": "Later"}
KIND_BADGES = {"blocked": "sev-hard", "yours": "st-open", "setup": "layer-setup", "later": ""}
STATUS_LABELS = {
    "done": "Done",
    "partial": "Content waiting",
    "blocked": "Blocked",
    "planned": "Planned",
}
STATUS_BADGES = {"done": "st-done", "partial": "sev-soft", "blocked": "sev-hard", "planned": ""}


# --- Measured data ----------------------------------------------------------------------


@dataclass(frozen=True)
class FileResult:
    name: str
    passed: int
    failed: int
    skipped: int

    @property
    def total(self) -> int:
        return self.passed + self.failed + self.skipped


@dataclass(frozen=True)
class TestRun:
    files: tuple[FileResult, ...]
    failures: tuple[str, ...]
    when: datetime

    @property
    def passed(self) -> int:
        return sum(f.passed for f in self.files)

    @property
    def failed(self) -> int:
        return sum(f.failed for f in self.files)

    @property
    def total(self) -> int:
        return sum(f.total for f in self.files)


def _mtime(path: Path) -> datetime:
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone()


def _test_file(classname: str) -> str:
    """pytest's classname ("tests.db.test_x" or "tests.db.test_x.TestY") as a file path."""
    parts = classname.split(".")
    for index, part in enumerate(parts):
        if part.startswith("test_") or part == "conftest":
            return "/".join(parts[: index + 1]) + ".py"
    return classname


def parse_pytest(path: Path) -> TestRun | None:
    """Read a JUnit XML report written by `pytest --junitxml`."""
    if not path.is_file():
        return None
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    counts: dict[str, list[int]] = {}
    failures: list[str] = []
    when: datetime | None = None
    for suite in suites:
        stamp = suite.get("timestamp")
        if stamp:
            when = datetime.fromisoformat(stamp).astimezone()
        for case in suite.iter("testcase"):
            name = _test_file(case.get("classname", ""))
            tally = counts.setdefault(name, [0, 0, 0])
            if case.find("failure") is not None or case.find("error") is not None:
                tally[1] += 1
                failures.append(f"{name}::{case.get('name', '')}")
            elif case.find("skipped") is not None:
                tally[2] += 1
            else:
                tally[0] += 1
    files = tuple(FileResult(n, *c) for n, c in sorted(counts.items()))
    return TestRun(files, tuple(failures), when or _mtime(path))


def parse_vitest(path: Path, base: Path) -> TestRun | None:
    """Read a JSON report written by Vitest's json reporter; file names relative to base."""
    if not path.is_file():
        return None
    report: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    files: list[FileResult] = []
    failures: list[str] = []
    for result in report.get("testResults", []):
        raw = Path(str(result.get("name", "")))
        name = raw.relative_to(base).as_posix() if raw.is_relative_to(base) else raw.name
        statuses = [str(a.get("status")) for a in result.get("assertionResults", [])]
        failed = [a for a in result.get("assertionResults", []) if a.get("status") == "failed"]
        failures += [f"{name}::{a.get('fullName', a.get('title', ''))}" for a in failed]
        if not statuses and result.get("status") == "failed":
            failures.append(f"{name}: {result.get('message', 'failed to run')}")
            files.append(FileResult(name, 0, 1, 0))
            continue
        files.append(
            FileResult(
                name,
                statuses.count("passed"),
                len(failed),
                sum(s in ("skipped", "pending", "todo") for s in statuses),
            )
        )
    start = report.get("startTime")
    when = (
        datetime.fromtimestamp(start / 1000, tz=UTC).astimezone()
        if isinstance(start, int | float)
        else _mtime(path)
    )
    return TestRun(tuple(sorted(files, key=lambda f: f.name)), tuple(failures), when)


@dataclass(frozen=True)
class Commit:
    sha: str
    subject: str
    when: datetime


@dataclass(frozen=True)
class GitInfo:
    branch: str
    commits: tuple[Commit, ...]
    total: int
    has_remote: bool
    unpushed: int
    changed_files: int


def _git(root: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, check=False, timeout=10
        )
    except OSError, subprocess.TimeoutExpired:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def read_git(root: Path, limit: int = 12) -> GitInfo | None:
    branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
    if branch is None:
        return None
    log = _git(root, "log", f"-n{limit}", "--format=%h%x1f%s%x1f%cI") or ""
    commits = tuple(
        Commit(sha, subject, datetime.fromisoformat(stamp).astimezone())
        for sha, subject, stamp in (line.split("\x1f") for line in log.splitlines() if line)
    )
    remotes = _git(root, "remote") or ""
    unpushed = _git(root, "rev-list", "--count", "HEAD", "--not", "--remotes") or "0"
    changed = _git(root, "status", "--porcelain") or ""
    return GitInfo(
        branch=branch,
        commits=commits,
        total=int(_git(root, "rev-list", "--count", "HEAD") or "0"),
        has_remote=bool(remotes),
        unpushed=int(unpushed),
        changed_files=len([line for line in changed.splitlines() if line]),
    )


@dataclass(frozen=True)
class ContentCounts:
    chapters: int
    lessons: int
    questions: int
    law_references: int


def _load_yaml(path: Path) -> Any:
    if not path.is_file():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def count_content(content: Path) -> ContentCounts:
    """Counts straight from the files (no database), as listed, not validated."""
    chapters = lessons = questions = 0
    if content.is_dir():
        for folder in sorted(p for p in content.iterdir() if (p / "_chapter.yaml").is_file()):
            chapters += 1
            chapter = _load_yaml(folder / "_chapter.yaml") or {}
            lessons += len(chapter.get("lessons") or [])
            questions += len(_load_yaml(folder / "questions.yaml") or [])
    law = _load_yaml(content / "law-references.yaml") or []
    return ContentCounts(chapters, lessons, questions, len(law))


@dataclass(frozen=True)
class BuildOutput:
    pages: int
    when: datetime


def read_build(client: Path) -> BuildOutput | None:
    """Pre-rendered pages in frontend/build/client (the SPA fallback is not a page)."""
    pages = list(client.rglob("index.html")) if client.is_dir() else []
    if not pages:
        return None
    return BuildOutput(len(pages), max(_mtime(p) for p in pages))


def _count(pattern: str, files: Sequence[Path]) -> int:
    regex = re.compile(pattern)
    return sum(len(regex.findall(f.read_text(encoding="utf-8"))) for f in files)


@dataclass(frozen=True)
class Stack:
    backend: tuple[tuple[str, str], ...]
    frontend: tuple[tuple[str, str], ...]


def read_stack(root: Path) -> Stack:
    backend: list[tuple[str, str]] = [("python", platform.python_version())]
    pyproject = root / "backend" / "pyproject.toml"
    if pyproject.is_file():
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        specs = list(data.get("project", {}).get("dependencies", []))
        for group in data.get("dependency-groups", {}).values():
            specs += [s for s in group if isinstance(s, str)]
        pins: dict[str, str] = {}
        for spec in specs:
            match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]*\])?==([^;\s]+)", spec)
            if match:
                pins[match.group(1).lower()] = match.group(2)
        backend += [(name, pins[name]) for name in BACKEND_STACK if name in pins]
    compose = root / "docker-compose.yml"
    if compose.is_file():
        match = re.search(r"image:\s*postgres:([\w.]+)", compose.read_text(encoding="utf-8"))
        if match:
            backend.append(("postgresql", match.group(1)))

    frontend: list[tuple[str, str]] = []
    node = root / ".node-version"
    if node.is_file():
        frontend.append(("node.js", node.read_text(encoding="utf-8").strip()))
    package = root / "frontend" / "package.json"
    if package.is_file():
        data = json.loads(package.read_text(encoding="utf-8"))
        manager = str(data.get("packageManager", ""))
        if manager.startswith("pnpm@"):
            frontend.append(("pnpm", manager.removeprefix("pnpm@")))
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        frontend += [(name, str(deps[name])) for name in FRONTEND_STACK if name in deps]
    return Stack(tuple(backend), tuple(frontend))


@dataclass(frozen=True)
class Status:
    generated: datetime
    git: GitInfo | None
    backend_tests: TestRun | None
    frontend_tests: TestRun | None
    check_build: TestRun | None
    build: BuildOutput | None
    content: ContentCounts
    tables: int
    endpoints: int
    stack: Stack
    plan: dict[str, Any]
    items: list[dict[str, Any]]


def collect(root: Path) -> Status:
    data = root / DATA_DIR
    models = sorted((root / "backend" / "app" / "models").glob("*.py"))
    api = sorted((root / "backend" / "app" / "api").glob("*.py"))
    return Status(
        generated=datetime.now().astimezone(),
        git=read_git(root),
        backend_tests=parse_pytest(data / PYTEST_FILE),
        frontend_tests=parse_vitest(data / VITEST_FILE, root / "frontend"),
        check_build=parse_vitest(data / CHECK_BUILD_FILE, root / "frontend"),
        build=read_build(root / "frontend" / "build" / "client"),
        content=count_content(root / "content"),
        tables=_count(r"__tablename__\s*=", models),
        endpoints=_count(r"@router\.(?:get|post|put|patch|delete)\(", api),
        stack=read_stack(root),
        plan=_load_yaml(root / "status" / "phases.yaml") or {},
        items=_load_yaml(root / "status" / "open-items.yaml") or [],
    )


# --- Rendering ----------------------------------------------------------------------------


def rich(text: object) -> str:
    """Escape text; `backticks` become <code>."""
    parts = re.split(r"`([^`]+)`", str(text))
    return "".join(
        f"<code>{html.escape(p)}</code>" if i % 2 else html.escape(p) for i, p in enumerate(parts)
    )


def stamp(when: datetime, now: datetime) -> str:
    return when.strftime("%H:%M") if when.date() == now.date() else when.strftime("%d %b %H:%M")


def _kpi(tone: str, label: str, value: str, note: str, attrs: str = "") -> str:
    tag = "button" if attrs else "div"
    kind = ' type="button"' if attrs else ""
    return (
        f'<{tag} class="kpi {tone}"{kind}{attrs}><span class="kpi-label">{label}</span>'
        f'<span class="kpi-value">{value}</span><span class="kpi-note">{note}</span></{tag}>'
    )


def _run_kpi(label: str, run: TestRun | None, now: datetime, command: str) -> str:
    if run is None:
        return _kpi("", label, "&ndash;", f"not run yet: <code>{command}</code>")
    tone = "hard" if run.failed else "good"
    value = f'{run.passed}<span class="of">/ {run.total}</span>'
    note = f"{run.failed} failing · " if run.failed else ""
    return _kpi(tone, label, value, f"{note}{stamp(run.when, now)}")


def _bars(title: str, tool: str, run: TestRun | None, now: datetime, command: str) -> str:
    head = (
        f'<div class="panel-head"><h2>{title}</h2>'
        f'<span class="muted end">{tool}{f" · {run.total}" if run else ""}</span></div>'
    )
    if run is None:
        return (
            f'<section class="panel">{head}<p class="muted">No result yet. Run '
            f"<code>{command}</code>.</p></section>"
        )
    biggest = max((f.total for f in run.files), default=1) or 1
    rows = []
    for f in sorted(run.files, key=lambda f: (-f.total, f.name)):
        tone = " bad" if f.failed else ""
        width = round(100 * f.total / biggest, 1)
        count = f"{f.passed}/{f.total}" if f.failed else str(f.total)
        label = html.escape(f.name.removeprefix("tests/"))
        rows.append(
            f'<div class="bar-row"><span class="file">{label}</span>'
            f'<div class="bar{tone}" role="img" aria-label="{count} tests">'
            f'<span style="width:{width}%"></span></div>'
            f'<span class="bar-count">{count}</span></div>'
        )
    failures = "".join(f"<li><code>{html.escape(x)}</code></li>" for x in run.failures[:12])
    fail_block = f'<ul class="failures">{failures}</ul>' if failures else ""
    foot = f'<div class="bar-foot muted">Last run {stamp(run.when, now)}</div>'
    return f'<section class="panel">{head}{"".join(rows)}{fail_block}{foot}</section>'


def _unit(css: str, key: str, number: str, note: str) -> str:
    return (
        f'<div class="unit {css}"><span class="k">{key}</span><span class="carnum">{number}</span>'
        f'<span class="d">{note}</span></div>'
    )


def _commits(sha: list[str]) -> str:
    return (
        " ".join(f"<code>{html.escape(s)}</code>" for s in sha)
        or '<span class="muted">&ndash;</span>'
    )


def _badge(css: str, label: str) -> str:
    return f'<span class="badge {css}">{html.escape(label)}</span>'


def render_items(items: list[dict[str, Any]]) -> str:
    out = []
    for index, item in enumerate(items):
        kind = str(item.get("kind", "later"))
        body = "".join(f"<p>{rich(p)}</p>" for p in item.get("body", []))
        options = []
        for option in item.get("options", []):
            rec = bool(option.get("recommended"))
            mark = ' <span class="badge rec">Recommended</span>' if rec else ""
            options.append(
                f'<div class="option{" recommended" if rec else ""}">'
                f"<b>{rich(option.get('title', ''))}{mark}</b>"
                f"<span>{rich(option.get('text', ''))}</span></div>"
            )
        option_block = f'<div class="options">{"".join(options)}</div>' if options else ""
        out.append(
            f'<div class="issue" data-kind="{html.escape(kind)}" data-index="{index}">'
            f'<button type="button" class="issue-head" aria-expanded="false">'
            f"{_badge(KIND_BADGES.get(kind, ''), KIND_LABELS.get(kind, kind))}"
            f"{_badge('layer-area', str(item.get('area', '')))}"
            f'<span class="chev" aria-hidden="true"></span>'
            f'<span class="title">{rich(item.get("title", ""))}</span></button>'
            f'<div class="issue-body" hidden>{body}{option_block}</div></div>'
        )
    return "".join(out)


def render(status: Status) -> str:
    now = status.generated
    plan = status.plan
    phases: list[dict[str, Any]] = list(plan.get("phases", []))
    counted = [p for p in phases if p.get("kind", "phase") == "phase"]
    done = sum(p.get("status") == "done" for p in counted)
    kinds = [str(i.get("kind")) for i in status.items]
    tally = {k: kinds.count(k) for k in KIND_LABELS}
    git = status.git
    backend, frontend, check = status.backend_tests, status.frontend_tests, status.check_build

    # Context bar
    if git is None:
        context = '<div class="ctx"><span class="ctx-label">Git</span>not a repository</div>'
    else:
        head = git.commits[0] if git.commits else None
        last_commit = (
            f"<code>{head.sha}</code> {html.escape(head.subject)}" if head else "no commits"
        )
        if not git.has_remote:
            remote = _badge("", "No remote")
        elif git.unpushed:
            remote = _badge("sev-soft", f"Not pushed · {git.unpushed} commits")
        else:
            remote = _badge("st-done", "Pushed")
        tree = (
            _badge("sev-soft", f"{git.changed_files} uncommitted files")
            if git.changed_files
            else _badge("st-done", "Clean")
        )
        context = (
            f'<div class="ctx"><span class="ctx-label">Branch</span><span class="pill">'
            f"<code>{html.escape(git.branch)}</code></span></div>"
            f'<div class="ctx"><span class="ctx-label">Last commit</span>'
            f'<span class="pill">{last_commit}</span></div>'
            f'<div class="ctx"><span class="ctx-label">Remote</span>{remote}</div>'
            f'<div class="ctx"><span class="ctx-label">Working tree</span>{tree}</div>'
        )

    # Header summary
    tests_passed = sum(r.passed for r in (backend, frontend) if r)
    tests_failed = sum(r.failed for r in (backend, frontend) if r)
    sub = [f"<strong>{tests_passed}</strong> <span class=soft>tests passing</span>"]
    if tests_failed:
        sub.append(f"<strong class=bad>{tests_failed}</strong> <span class=soft>failing</span>")
    if check:
        sub.append(
            f"<strong>{check.passed} / {check.total}</strong> <span class=soft>build checks</span>"
        )
    if status.build:
        sub.append(
            f"<strong>{status.build.pages}</strong> <span class=soft>pages pre-rendered</span>"
        )
    if tally["blocked"]:
        sub.append(
            f"<strong>{tally['blocked']}</strong> <span class=soft>blocked: "
            f"{rich(plan.get('blocker', ''))}</span>"
        )
    subtitle = '<span class="dot">·</span>'.join(f"<span>{s}</span>" for s in sub)

    # Overview
    build_kpi = (
        _kpi("accent", "Pages built", str(status.build.pages), stamp(status.build.when, now))
        if status.build
        else _kpi("", "Pages built", "&ndash;", "not built yet: <code>make build-frontend</code>")
    )
    kpis = "".join(
        [
            _run_kpi("Backend tests", backend, now, "make test-backend"),
            _run_kpi("Frontend tests", frontend, now, "make test-frontend"),
            _run_kpi("Build checks", check, now, "make check-build"),
            build_kpi,
            _kpi(
                "hard",
                "Blocked",
                str(tally["blocked"]),
                "Show in the side panel",
                ' data-filter-kpi="blocked" aria-pressed="false"',
            ),
            _kpi(
                "soft",
                "Your call",
                str(tally["yours"]),
                "Show in the side panel",
                ' data-filter-kpi="yours" aria-pressed="false"',
            ),
        ]
    )
    c = status.content
    pipeline = "".join(
        [
            '<div class="unit loco">BUILD</div>',
            _unit(
                "l-src",
                "content/",
                str(c.chapters),
                f"chapters, {c.lessons} lessons, {c.questions} questions",
            ),
            _unit("l-db", "Postgres", str(status.tables), "tables"),
            _unit("l-api", "FastAPI", str(status.endpoints), "read-only endpoints"),
            _unit(
                "l-build",
                "React Router",
                str(status.build.pages) if status.build else "&ndash;",
                "pages pre-rendered",
            ),
            _unit(
                "l-out",
                "check-build",
                f"{check.passed}/{check.total}" if check else "&ndash;",
                "checks pass" if check and not check.failed else "checks",
            ),
        ]
    )
    commit_rows = (
        "".join(
            f'<tr><td class="nowrap"><code>{x.sha}</code></td><td>{html.escape(x.subject)}</td>'
            f'<td class="nowrap muted">{stamp(x.when, now)}</td></tr>'
            for x in git.commits
        )
        if git
        else ""
    )
    commit_total = f"{git.total} in total" if git else ""

    # Phases
    cars = "".join(
        f'<div class="unit {html.escape(str(p.get("status", "")))}">'
        f'<span class="carnum">{html.escape(str(p.get("id", "")))}</span>'
        f'<span class="d">{html.escape(str(p.get("name", "")))}</span></div>'
        for p in phases
    )

    def phase_status(phase: dict[str, Any]) -> str:
        key = str(phase.get("status"))
        return _badge(STATUS_BADGES.get(key, ""), STATUS_LABELS.get(key, key))

    phase_rows = "".join(
        f'<tr><td class="phase-n">{html.escape(str(p.get("id", "")))}</td>'
        f"<td>{rich(p.get('delivered', ''))}</td>"
        f'<td class="nowrap">{_commits([str(s) for s in p.get("commits", [])])}</td>'
        f"<td>{phase_status(p)}</td></tr>"
        for p in phases
    )
    decision_rows = "".join(
        f'<tr><td class="nowrap">{rich(d.get("when", ""))}</td><td>{rich(d.get("what", ""))}</td>'
        f'<td class="nowrap">{rich(d.get("where", ""))}</td></tr>'
        for d in plan.get("decisions", [])
    )

    # Checks
    def check_row(what: str, command: str, run: TestRun | None) -> str:
        if run is None:
            result = _badge("", "Not run yet")
        elif run.failed:
            result = _badge("sev-hard", f"{run.failed} failing of {run.total}")
        else:
            result = _badge("st-done", f"{run.passed} / {run.total} passed")
        when = stamp(run.when, now) if run else "&ndash;"
        return (
            f"<tr><td>{what}</td><td class=nowrap><code>{command}</code></td><td>{result}</td>"
            f'<td class="nowrap muted">{when}</td></tr>'
        )

    build_row = (
        f"<tr><td>Pre-rendered pages in <code>frontend/build/client</code></td>"
        f"<td class=nowrap><code>make build-frontend</code></td>"
        f"<td>{_badge('st-done', f'{status.build.pages} pages')}</td>"
        f'<td class="nowrap muted">{stamp(status.build.when, now)}</td></tr>'
        if status.build
        else "<tr><td>Pre-rendered pages</td><td class=nowrap><code>make build-frontend</code></td>"
        f"<td>{_badge('', 'Not built yet')}</td><td>&ndash;</td></tr>"
    )
    checks = (
        check_row("Backend tests", "make test-backend", backend)
        + check_row("Frontend tests", "make test-frontend", frontend)
        + check_row("Every pre-rendered page against the API", "make check-build", check)
        + build_row
    )

    def stack_list(rows: tuple[tuple[str, str], ...]) -> str:
        return "".join(
            f"<div><dt>{html.escape(n)}</dt><dd>{html.escape(v)}</dd></div>" for n, v in rows
        )

    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        reload=RELOAD_SECONDS,
        generated=now.strftime("%d %b %Y, %H:%M:%S"),
        context=context,
        headline=rich(plan.get("headline", "Project status")),
        subtitle=subtitle,
        done=done,
        phase_total=len(counted),
        kpis=kpis,
        backend_bars=_bars("Backend tests", "pytest", backend, now, "make test-backend"),
        frontend_bars=_bars("Frontend tests", "Vitest", frontend, now, "make test-frontend"),
        pipeline=pipeline,
        commit_rows=commit_rows,
        commit_total=commit_total,
        cars=cars,
        phase_rows=phase_rows,
        decision_rows=decision_rows,
        checks=checks,
        stack_backend=stack_list(status.stack.backend),
        stack_frontend=stack_list(status.stack.frontend),
        item_count=len(status.items),
        n_blocked=tally["blocked"],
        n_yours=tally["yours"],
        n_setup=tally["setup"],
        n_later=tally["later"],
        items=render_items(status.items),
    )


def write_atomic(path: Path, text: str) -> None:
    """Replace the file in one step, so a reloading browser never reads half a page."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".index-", suffix=".html")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.chmod(tmp, 0o644)  # mkstemp creates 0600
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="repository root")
    parser.add_argument("--out", type=Path, help="default: <root>/status/index.html")
    args = parser.parse_args(argv)
    root: Path = args.root.resolve()
    out: Path = args.out or root / "status" / "index.html"
    write_atomic(out, render(collect(root)))
    print(f"status page: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
