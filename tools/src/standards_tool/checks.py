"""Automated checks, one function per requirement identifier.

A check returns a RawResult:
- PASS / FAIL with a short detail;
- NA when the requirement does not apply to this component ("Applies only to ...");
- UNKNOWN when it cannot be decided automatically (manual check, missing data).

Requirements without a registered check are UNKNOWN unless a manual result is recorded.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from packaging.requirements import InvalidRequirement
from packaging.requirements import Requirement as PyRequirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import Version

from standards_tool import remote
from standards_tool.loaders import Targets
from standards_tool.model import Component, RawResult
from standards_tool.workspace import ComponentFiles, read_text


@dataclass
class Context:
    component: Component
    files: ComponentFiles
    targets: Targets
    today: datetime.date
    offline: bool

    @property
    def is_app(self) -> bool:
        return self.component.profile in ("scraper", "platform")

    @property
    def workflows_text(self) -> str:
        return "\n".join(w.text for w in self.files.repo.workflows)


CheckFn = Callable[[Context], RawResult]
CHECKS: dict[str, CheckFn] = {}

# library repository => package name in registries
LIBRARY_PACKAGES = {
    "python-scraperlib": "zimscraperlib",
    "python-libzim": "libzim",
    "python-storagelib": "kiwixstorage",
    "hatch-openzim": "hatch-openzim",
    "node-libzim": "@openzim/libzim",
}


def check(*req_ids: str) -> Callable[[CheckFn], CheckFn]:
    def decorator(func: CheckFn) -> CheckFn:
        for req_id in req_ids:
            CHECKS[req_id] = func
        return func

    return decorator


def needs_remote(ctx: Context) -> RawResult | None:
    return RawResult.unknown("skipped (offline)") if ctx.offline else None


def summarize(items: Iterable[str], limit: int = 4) -> str:
    values = list(dict.fromkeys(items))
    text = ", ".join(values[:limit])
    return text + (f" (+{len(values) - limit})" if len(values) > limit else "")


def months_ago(today: datetime.date, months: int) -> datetime.date:
    year, month = divmod(today.year * 12 + today.month - 1 - months, 12)
    return datetime.date(year, month + 1, min(today.day, 28))


# ---------------------------------------------------------------------------
# COM-: common requirements
# ---------------------------------------------------------------------------


@check("COM-LICENSE")
def com_license(ctx: Context) -> RawResult:
    root = ctx.files.repo.root
    if any(root.glob("LICENSE*")) or any(root.glob("COPYING*")):
        return RawResult.ok()
    return RawResult.ko("no LICENSE file")


@check("COM-README")
def com_readme(ctx: Context) -> RawResult:
    if not ctx.files.repo.file("README.md"):
        return RawResult.ko("no README.md")
    return RawResult.unknown("manual check")


@check("COM-CONTRIBUTING")
def com_contributing(ctx: Context) -> RawResult:
    repo = ctx.files.repo
    if repo.file("CONTRIBUTING.md") or repo.file(".github/CONTRIBUTING.md"):
        return RawResult.ok()
    return RawResult.ko("no CONTRIBUTING.md")


@check("COM-CHANGELOG")
def com_changelog(ctx: Context) -> RawResult:
    if not ctx.component.released:
        return RawResult.na("not released software")
    text = read_text(ctx.files.repo.file("CHANGELOG.md"))
    if not text:
        return RawResult.ko("no CHANGELOG.md")
    problems: list[str] = []
    if "keepachangelog" not in text.lower():
        problems.append("Keep a Changelog not referenced")
    if not re.search(r"^## \[Unreleased\]", text, re.MULTILINE | re.IGNORECASE):
        problems.append("no [Unreleased] section")
    return RawResult.ko(", ".join(problems)) if problems else RawResult.ok()


@check("COM-RELEASE")
def com_release(ctx: Context) -> RawResult:
    if not ctx.component.released:
        return RawResult.na("not released software")
    if skip := needs_remote(ctx):
        return skip
    release = remote.latest_release(ctx.component.repo)
    if not release:
        return RawResult.ko("no GitHub release")
    tag: str = release["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        return RawResult.ko(f"latest release tag {tag} is not vX.Y.Z")
    changelog = read_text(ctx.files.repo.file("CHANGELOG.md"))
    if f"[{tag[1:]}]" not in changelog:
        return RawResult.ko(f"{tag} not found in CHANGELOG")
    return RawResult.ok(f"{tag} ({release['published_at'][:10]})")


@check("COM-RELEASE-ISSUE")
def com_release_issue(ctx: Context) -> RawResult:
    if not ctx.component.released:
        return RawResult.na("not released software")
    if skip := needs_remote(ctx):
        return skip
    titles = remote.open_issues_titles(ctx.component.repo)
    found = [t for t in titles if re.match(r"release \d+\.\d+", t, re.IGNORECASE)]
    return RawResult.ok(found[0]) if found else RawResult.ko("no open Release issue")


QA_TOOLS_RE = re.compile(r"\b(ruff|pyright|eslint|prettier|pre-commit|check-all|lint)")
TEST_RE = re.compile(
    r"\b(pytest|run-cov|hatch run test|inv test|inv coverage|coverage run|yarn test"
    r"|npm test|npm run test|vitest|jest|test:unit|tests?\.py)\b"
)


@check("COM-CI-QA")
def com_ci_qa(ctx: Context) -> RawResult:
    for wf in ctx.files.repo.workflows:
        if "pull_request" in wf.triggers and QA_TOOLS_RE.search(wf.text):
            return RawResult.ok(wf.path.name)
    return RawResult.ko("no QA workflow on pull requests")


@check("COM-CI-TESTS")
def com_ci_tests(ctx: Context) -> RawResult:
    candidates = [
        wf
        for wf in ctx.files.repo.workflows
        if "pull_request" in wf.triggers
        and ("test" in wf.path.name.lower() or TEST_RE.search(wf.text))
        and "daily" not in wf.path.name.lower()
    ]
    if not candidates:
        return RawResult.ko("no tests workflow on pull requests")
    if ctx.offline:
        return RawResult.ok(summarize(wf.path.name for wf in candidates))
    failing: list[str] = []
    for wf in candidates:
        runs = remote.github(
            f"repos/openzim/{ctx.component.repo}/actions/workflows/{wf.path.name}"
            "/runs?branch=main&event=push&status=completed&per_page=10"
        )
        decided = [
            run
            for run in (runs or {}).get("workflow_runs", [])
            if run["conclusion"] not in ("cancelled", "skipped")
        ]
        if decided and decided[0]["conclusion"] != "success":
            failing.append(f"{wf.path.name} ({decided[0]['conclusion']})")
    if failing:
        return RawResult.ko(f"failing on main: {summarize(failing)}")
    return RawResult.ok(summarize(wf.path.name for wf in candidates))


@check("COM-COVERAGE")
def com_coverage(ctx: Context) -> RawResult:
    if "codecov/codecov-action" in ctx.workflows_text:
        return RawResult.ok()
    return RawResult.ko("no Codecov upload")


@check("COM-PRE-COMMIT")
def com_pre_commit(ctx: Context) -> RawResult:
    if ctx.files.repo.file(".pre-commit-config.yaml"):
        return RawResult.ok("present (versions consistency not checked)")
    return RawResult.ko("no .pre-commit-config.yaml")


RUNNER_RE = re.compile(r"runs-on:\s*\[?\s*['\"]?(ubuntu-[\w.]+)")


def _ubuntu_runners(ctx: Context) -> list[str]:
    return [
        m.group(1).removesuffix("-arm")
        for wf in ctx.files.repo.workflows
        for m in RUNNER_RE.finditer(wf.text)
    ]


@check("COM-CI-RUNNER-SUPPORTED")
def com_ci_runner_supported(ctx: Context) -> RawResult:
    unsupported = [
        r
        for r in _ubuntu_runners(ctx)
        if r != "ubuntu-latest"
        and not ctx.targets.is_supported("ubuntu", r.removeprefix("ubuntu-"))
    ]
    if unsupported:
        return RawResult.ko(f"unsupported: {summarize(unsupported)}")
    return RawResult.ok()


@check("COM-CI-RUNNER-LATEST")
def com_ci_runner_latest(ctx: Context) -> RawResult:
    latest = f"ubuntu-{ctx.targets.latest('ubuntu').name}"
    outdated = [r for r in _ubuntu_runners(ctx) if r != latest]
    if outdated:
        return RawResult.ko(f"{summarize(outdated)} instead of {latest}")
    return RawResult.ok()


@check("COM-DEPS-SECURITY")
def com_deps_security(ctx: Context) -> RawResult:
    if skip := needs_remote(ctx):
        return skip
    try:
        alerts: list[dict[str, Any]] | None = remote.github(
            f"repos/openzim/{ctx.component.repo}/dependabot/alerts"
            "?state=open&severity=high,critical&per_page=100"
        )
    except Exception:
        return RawResult.unknown("cannot read Dependabot alerts")
    if alerts is None:
        return RawResult.unknown("Dependabot alerts not available")
    limit = ctx.today - datetime.timedelta(days=30)
    prefix = ctx.component.path.rstrip("/") + "/" if ctx.component.path else ""
    old = [
        a["security_advisory"]["summary"]
        for a in alerts
        if a["dependency"].get("manifest_path", "").startswith(prefix)
        and datetime.date.fromisoformat(a["created_at"][:10]) < limit
    ]
    if old:
        return RawResult.ko(f"{len(old)} alert(s) older than 30 days")
    return RawResult.ok()


# --- dependencies helpers ---------------------------------------------------


def python_requirements(ctx: Context) -> list[tuple[PyRequirement, str]]:
    """(requirement, group) of the Python project; legacy requirements.txt too"""
    project: dict[str, Any] = ctx.files.pyproject.get("project", {})
    own_name = str(project.get("name", "")).lower()
    groups: list[tuple[str, list[str]]] = [
        ("runtime", list(project.get("dependencies", []))),
        *(
            (group, list(deps))
            for group, deps in project.get("optional-dependencies", {}).items()
        ),
        (
            "build",
            list(ctx.files.pyproject.get("build-system", {}).get("requires", [])),
        ),
    ]
    if not ctx.files.pyproject:
        legacy = read_text(ctx.files.python_root / "requirements.txt")
        groups = [("runtime", [line.split("#")[0] for line in legacy.splitlines()])]
    result: list[tuple[PyRequirement, str]] = []
    for group, lines in groups:
        for line in lines:
            if not line.strip():
                continue
            try:
                req = PyRequirement(line)
            except InvalidRequirement:
                continue
            if req.name.lower() != own_name:
                result.append((req, group))
    return result


def pinned_version(req: PyRequirement) -> Version | None:
    specs = list(req.specifier)
    if len(specs) == 1 and specs[0].operator in ("==", "==="):
        try:
            return Version(specs[0].version)
        except ValueError:
            return None
    return None


def node_dependencies(package: dict[str, Any]) -> dict[str, str]:
    return {
        **package.get("dependencies", {}),
        **package.get("devDependencies", {}),
    }


def node_base_version(spec: str) -> Version | None:
    match = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", spec)
    if not match:
        return None
    return Version(".".join(g or "0" for g in match.groups()))


@check("COM-DEPS-OPENZIM")
def com_deps_openzim(ctx: Context) -> RawResult:
    if not ctx.component.depends_on:
        return RawResult.na("no openZIM library dependency")
    if skip := needs_remote(ctx):
        return skip
    python_reqs = {r.name.lower(): r for r, _ in python_requirements(ctx)}
    node_deps: dict[str, str] = {}
    for path in (ctx.files.node_package_path, ctx.files.frontend_package_path):
        node_deps.update(node_dependencies(ctx.files.load_json(path)))
    outdated: list[str] = []
    unknown: list[str] = []
    for library in ctx.component.depends_on:
        package = LIBRARY_PACKAGES[library]
        is_node = package.startswith("@")
        releases = (
            remote.npm_releases(package) if is_node else remote.pypi_releases(package)
        )
        if not releases:
            unknown.append(package)
            continue
        latest = releases[-1].version
        if is_node:
            spec = node_deps.get(package)
            used = node_base_version(spec) if spec else None
            allows_latest = used is not None and remote.major(used) == remote.major(
                latest
            )
        else:
            req = python_reqs.get(package)
            if req is None:
                unknown.append(package)
                continue
            if req.url:  # e.g. installed from git main branch
                continue
            allows_latest = req.specifier.contains(latest) or (
                (pinned := pinned_version(req)) is not None
                and remote.major(pinned) == remote.major(latest)
            )
            used = pinned_version(req)
        if not allows_latest:
            constraint = used or (
                python_reqs[package].specifier if not is_node else "?"
            )
            outdated.append(f"{package} {constraint} excludes {latest}")
    if outdated:
        return RawResult.ko(summarize(outdated))
    if unknown:
        return RawResult.unknown(f"version not found: {summarize(unknown)}")
    return RawResult.ok()


def _python_deps_lag(ctx: Context) -> tuple[list[str], list[str]] | RawResult:
    """(stale minor/patch, missing majors) among pinned Python dependencies"""
    if "python" not in ctx.component.stacks:
        if {"node", "frontend"}.intersection(ctx.component.stacks):
            return RawResult.unknown("not automated yet for Node.js dependencies")
        return RawResult.na("no code dependency")
    if skip := needs_remote(ctx):
        return skip
    fresh_limit = months_ago(ctx.today, 6)
    major_limit = months_ago(ctx.today, 12)
    stale: list[str] = []
    majors: list[str] = []
    for req, _ in python_requirements(ctx):
        current = pinned_version(req)
        if current is None:
            continue
        releases = remote.pypi_releases(req.name)
        same_line = [
            r
            for r in releases
            if remote.major(r.version) == remote.major(current)
            and r.version > current
            and r.date <= fresh_limit
        ]
        if same_line:
            stale.append(f"{req.name} {current} < {same_line[-1].version}")
        newer_majors = [
            r
            for r in releases
            if remote.major(r.version) > remote.major(current) and r.date <= major_limit
        ]
        if newer_majors:
            majors.append(f"{req.name} {current} < {releases[-1].version}")
    return stale, majors


@check("COM-DEPS-FRESH")
def com_deps_fresh(ctx: Context) -> RawResult:
    lag = _python_deps_lag(ctx)
    if isinstance(lag, RawResult):
        return lag
    stale, _ = lag
    return RawResult.ko(summarize(stale)) if stale else RawResult.ok()


@check("COM-DEPS-MAJORS")
def com_deps_majors(ctx: Context) -> RawResult:
    lag = _python_deps_lag(ctx)
    if isinstance(lag, RawResult):
        return lag
    _, majors = lag
    return RawResult.ko(summarize(majors)) if majors else RawResult.ok()


# ---------------------------------------------------------------------------
# PY-: Python stack
# ---------------------------------------------------------------------------

CANDIDATE_PYTHONS = [f"3.{minor}" for minor in range(6, 21)]


def python_versions_used(ctx: Context) -> list[tuple[str, str]]:
    """(version, where) of Python versions used in Dockerfile, CI, hatch envs"""
    used: list[tuple[str, str]] = []
    for image in ctx.files.docker_images:
        if image.image.endswith("python") and not image.stage_ref:
            if match := re.match(r"(\d+\.\d+)", image.tag):
                used.append((match.group(1), "Dockerfile"))
    for wf in ctx.files.repo.workflows:
        for match in re.finditer(r"python-version:\s*['\"]?(\d+\.\d+)", wf.text):
            used.append((match.group(1), wf.path.name))
    pyproject_text = read_text(ctx.files.pyproject_path)
    for match in re.finditer(r"python\s*=\s*['\"]py(\d)(\d+)['\"]", pyproject_text):
        used.append((f"{match.group(1)}.{match.group(2)}", "hatch env"))
    python_version_file = read_text(ctx.files.python_root / ".python-version")
    if match := re.match(r"(\d+\.\d+)", python_version_file.strip()):
        used.append((match.group(1), ".python-version"))
    return used


def requires_python(ctx: Context) -> set[str] | None:
    spec = ctx.files.pyproject.get("project", {}).get("requires-python")
    if not spec:
        return None
    try:
        specifier = SpecifierSet(spec)
    except InvalidSpecifier:
        return None
    return {v for v in CANDIDATE_PYTHONS if specifier.contains(f"{v}.0")}


def _sorted_versions(versions: Iterable[str]) -> list[str]:
    return sorted(set(versions), key=lambda v: tuple(int(p) for p in v.split(".")))


def _versions_text(versions: Iterable[str]) -> str:
    ordered = _sorted_versions(versions)
    if ordered and ordered[-1] == CANDIDATE_PYTHONS[-1]:
        return f">={ordered[0]}"
    return ", ".join(ordered)


@check("PY-SUPPORTED")
def py_supported(ctx: Context) -> RawResult:
    eol = [
        f"{v} ({where})"
        for v, where in python_versions_used(ctx)
        if not ctx.targets.is_supported("python", v)
    ]
    allowed = requires_python(ctx)
    if allowed is not None and not any(
        ctx.targets.is_supported("python", v) for v in allowed
    ):
        eol.append(f"requires-python {_versions_text(allowed)}")
    if eol:
        return RawResult.ko(f"end-of-life: {summarize(eol)}")
    return RawResult.ok()


@check("PY-LATEST")
def py_latest(ctx: Context) -> RawResult:
    latest = ctx.targets.latest("python").name
    allowed = requires_python(ctx)
    if ctx.is_app:
        problems = [
            f"{v} ({where})" for v, where in python_versions_used(ctx) if v != latest
        ]
        if allowed is not None and allowed != {latest}:
            problems.insert(0, f"requires-python {_versions_text(allowed)}")
        if allowed is None and not python_versions_used(ctx):
            return RawResult.unknown("no Python version found")
        if problems:
            return RawResult.ko(f"{summarize(problems)} instead of only {latest}")
        return RawResult.ok(latest)
    if allowed is None:
        return RawResult.ko("no requires-python")
    expected = {v.name for v in ctx.targets.supported("python")}
    if missing := expected - allowed:
        return RawResult.ko(f"missing Python {_versions_text(missing)}")
    return RawResult.ok(f"{_sorted_versions(allowed)[0]} to {latest}")


@check("PY-PACKAGING")
def py_packaging(ctx: Context) -> RawResult:
    root = ctx.files.python_root
    problems = [
        name
        for name in ("setup.py", "setup.cfg", "requirements.txt")
        if (root / name).exists()
    ]
    pyproject = ctx.files.pyproject
    if not pyproject:
        return RawResult.ko(summarize(["no pyproject.toml", *problems]))
    build = pyproject.get("build-system", {})
    if build.get("build-backend") != "hatchling.build":
        problems.append("not hatchling")
    own_name = pyproject.get("project", {}).get("name")
    if own_name != "hatch-openzim" and not any(
        "hatch-openzim" in r for r in build.get("requires", [])
    ):
        problems.append("no hatch-openzim")
    if not list(root.glob("src/*/__about__.py")):
        problems.append("no src/<package>/__about__.py")
    return RawResult.ko(summarize(problems)) if problems else RawResult.ok()


@check("PY-TOOLING")
def py_tooling(ctx: Context) -> RawResult:
    text = read_text(ctx.files.pyproject_path)
    if not text:
        return RawResult.ko("no pyproject.toml")
    missing = [tool for tool in ("ruff", "pyright", "pytest") if tool not in text]
    envs: dict[str, Any] = (
        ctx.files.pyproject.get("tool", {}).get("hatch", {}).get("envs", {})
    )
    missing += [f"hatch env {env}" for env in ("qa", "test") if env not in envs]
    if not (ctx.files.python_root / "tasks.py").exists() and not ctx.files.repo.file(
        "tasks.py"
    ):
        missing.append("tasks.py")
    return RawResult.ko(f"missing {summarize(missing)}") if missing else RawResult.ok()


@check("PY-DEPS-PINNING")
def py_deps_pinning(ctx: Context) -> RawResult:
    reqs = python_requirements(ctx)
    if not reqs:
        return RawResult.unknown("no dependency found")
    raw_text = read_text(ctx.files.pyproject_path)

    def commented(req: PyRequirement) -> bool:
        return any(
            req.name in line and "#" in line.split(req.name, 1)[1]
            for line in raw_text.splitlines()
        )

    problems: list[str] = []
    for req, group in reqs:
        if group == "build" or req.url:
            continue
        pinned = pinned_version(req) is not None
        if ctx.is_app or group != "runtime":
            if not pinned and not commented(req):
                problems.append(f"{req.name} not pinned")
        elif not any(s.operator in (">=", "~=", "==") for s in req.specifier):
            problems.append(f"{req.name} has no lower bound")
    return RawResult.ko(summarize(problems)) if problems else RawResult.ok()


@check("PY-PYPI-TRUSTED")
def py_pypi_trusted(ctx: Context) -> RawResult:
    publishing = [
        wf for wf in ctx.files.repo.workflows if "gh-action-pypi-publish" in wf.text
    ]
    if not publishing:
        return RawResult.na("not published on PyPI")
    for wf in publishing:
        if re.search(r"password:\s*\$\{\{\s*secrets\.", wf.text):
            return RawResult.ko(f"{wf.path.name} uses an API token")
        if "id-token: write" not in wf.text:
            return RawResult.ko(f"{wf.path.name} lacks id-token: write")
    return RawResult.ok()


# ---------------------------------------------------------------------------
# NODE- and FE-: Node.js and frontend stacks
# ---------------------------------------------------------------------------


def node_versions_used(
    ctx: Context, package: dict[str, Any], *, ci: bool = True
) -> list[tuple[str, str]]:
    used: list[tuple[str, str]] = []
    for image in ctx.files.docker_images:
        if image.image.endswith("node") and not image.stage_ref:
            if match := re.match(r"(\d+)", image.tag):
                used.append((match.group(1), "Dockerfile"))
    if ci:
        for wf in ctx.files.repo.workflows:
            for match in re.finditer(r"node-version:\s*['\"]?(\d+)", wf.text):
                used.append((match.group(1), wf.path.name))
    engines = str(package.get("engines", {}).get("node", ""))
    if match := re.search(r"(\d+)", engines):
        used.append((match.group(1), "engines"))
    return used


def _node_supported(ctx: Context, package: dict[str, Any]) -> RawResult:
    used = node_versions_used(ctx, package)
    if not used:
        return RawResult.unknown("no Node.js version found")
    eol = [f"{v} ({w})" for v, w in used if not ctx.targets.is_supported("nodejs", v)]
    return RawResult.ko(f"end-of-life: {summarize(eol)}") if eol else RawResult.ok()


@check("NODE-SUPPORTED")
def node_supported(ctx: Context) -> RawResult:
    return _node_supported(ctx, ctx.files.load_json(ctx.files.node_package_path))


@check("FE-SUPPORTED")
def fe_supported(ctx: Context) -> RawResult:
    return _node_supported(ctx, ctx.files.load_json(ctx.files.frontend_package_path))


@check("NODE-LATEST")
def node_latest(ctx: Context) -> RawResult:
    package = ctx.files.load_json(ctx.files.node_package_path)
    latest = ctx.targets.latest("nodejs").name
    used = node_versions_used(ctx, package)
    if not used:
        return RawResult.unknown("no Node.js version found")
    if ctx.is_app:
        outdated = [f"{v} ({w})" for v, w in used if v != latest]
        if outdated:
            return RawResult.ko(f"{summarize(outdated)} instead of {latest}")
        return RawResult.ok(latest)
    tested = {v for v, w in used if w not in ("Dockerfile", "engines")}
    expected = {v.name for v in ctx.targets.supported("nodejs")}
    if missing := expected - tested:
        return RawResult.ko(f"CI does not test Node.js {summarize(sorted(missing))}")
    return RawResult.ok()


def _js_tooling(ctx: Context, package_path: Any) -> RawResult:
    package = ctx.files.load_json(package_path)
    if not package:
        return RawResult.ko("no package.json")
    deps = node_dependencies(package)
    missing = [
        tool for tool in ("eslint", "prettier", "typescript") if tool not in deps
    ]
    folder = package_path.parent
    if not any(
        (folder / lock).exists()
        for lock in ("yarn.lock", "package-lock.json", "pnpm-lock.yaml")
    ):
        missing.append("lock file")
    if "packageManager" not in package:
        missing.append("packageManager")
    return RawResult.ko(f"missing {summarize(missing)}") if missing else RawResult.ok()


@check("NODE-TOOLING")
def node_tooling(ctx: Context) -> RawResult:
    return _js_tooling(ctx, ctx.files.node_package_path)


@check("FE-TOOLING")
def fe_tooling(ctx: Context) -> RawResult:
    return _js_tooling(ctx, ctx.files.frontend_package_path)


@check("NODE-NPM-TRUSTED")
def node_npm_trusted(ctx: Context) -> RawResult:
    publishing = [
        wf
        for wf in ctx.files.repo.workflows
        if re.search(r"\b(npm|yarn) publish\b", wf.text)
    ]
    if not publishing:
        return RawResult.na("not published on npm")
    for wf in publishing:
        if re.search(r"secrets\.(NPM_TOKEN|NODE_AUTH_TOKEN|NPM_AUTH_TOKEN)", wf.text):
            return RawResult.ko(f"{wf.path.name} uses an npm token")
        if "id-token: write" not in wf.text:
            return RawResult.ko(f"{wf.path.name} lacks id-token: write")
    return RawResult.ok()


@check("FE-FRAMEWORK")
def fe_framework(ctx: Context) -> RawResult:
    deps = node_dependencies(ctx.files.load_json(ctx.files.frontend_package_path))
    if not deps:
        return RawResult.ko("no package.json")
    missing = [
        name for name in ("vue", "vite", "vuetify", "typescript") if name not in deps
    ]
    if missing:
        return RawResult.ko(f"missing {summarize(missing)}")
    if skip := needs_remote(ctx):
        return skip
    outdated: list[str] = []
    for name in ("vue", "vite", "vuetify"):
        used = node_base_version(deps[name])
        releases = remote.npm_releases(name)
        if (
            used
            and releases
            and remote.major(used) < remote.major(releases[-1].version)
        ):
            outdated.append(f"{name} {used.major} < {releases[-1].version.major}")
    return RawResult.ko(summarize(outdated)) if outdated else RawResult.ok()


@check("FE-I18N")
def fe_i18n(ctx: Context) -> RawResult:
    deps = node_dependencies(ctx.files.load_json(ctx.files.frontend_package_path))
    return RawResult.ok() if "vue-i18n" in deps else RawResult.ko("no vue-i18n")


# ---------------------------------------------------------------------------
# DOCK-: Docker stack
# ---------------------------------------------------------------------------

DEBIAN_CODENAMES_RE = re.compile(
    r"\b(trixie|bookworm|bullseye|buster|stretch|jessie|forky)\b"
)


def image_os(image: str, tag: str) -> tuple[str, str] | None:
    """(product, version) of the OS of an image, None when implicit"""
    if image in ("alpine", "library/alpine"):
        return ("alpine", ".".join(tag.split(".")[:2])) if tag else None
    if image in ("debian", "library/debian") and tag:
        return ("debian", tag.split("-")[0])
    if image in ("ubuntu", "library/ubuntu") and tag:
        return ("ubuntu", tag)
    if match := re.search(r"alpine(\d+\.\d+)", tag):
        return ("alpine", match.group(1))
    if match := DEBIAN_CODENAMES_RE.search(tag):
        return ("debian", match.group(1))
    return None


def _base_images(ctx: Context) -> list[tuple[str, str]]:
    return [(i.image, i.tag) for i in ctx.files.docker_images if not i.stage_ref]


@check("DOCK-BASE-SUPPORTED")
def dock_base_supported(ctx: Context) -> RawResult:
    images = _base_images(ctx)
    if not images:
        return RawResult.ko("no Dockerfile found")
    eol: list[str] = []
    for image, tag in images:
        os_info = image_os(image, tag)
        if os_info and not ctx.targets.is_supported(*os_info):
            eol.append(f"{image}:{tag} ({os_info[0]} {os_info[1]})")
        if image == "python" and (match := re.match(r"(\d+\.\d+)", tag)):
            if not ctx.targets.is_supported("python", match.group(1)):
                eol.append(f"{image}:{tag}")
        if image == "node" and (match := re.match(r"(\d+)", tag)):
            if not ctx.targets.is_supported("nodejs", match.group(1)):
                eol.append(f"{image}:{tag}")
    return RawResult.ko(f"end-of-life: {summarize(eol)}") if eol else RawResult.ok()


@check("DOCK-BASE-LATEST")
def dock_base_latest(ctx: Context) -> RawResult:
    images = _base_images(ctx)
    if not images:
        return RawResult.ko("no Dockerfile found")
    latest = {
        "debian": ctx.targets.latest("debian"),
        "alpine": ctx.targets.latest("alpine"),
    }
    problems: list[str] = []
    for image, tag in images:
        if "/" in image:  # third-party image, OS is not ours to choose
            continue
        os_info = image_os(image, tag)
        if os_info is None:
            problems.append(f"{image}:{tag or 'latest'} implicit OS")
        elif os_info[0] in latest and os_info[1] not in (
            latest[os_info[0]].name,
            latest[os_info[0]].codename,
        ):
            problems.append(f"{image}:{tag}")
        if image == "python" and (match := re.match(r"(\d+\.\d+)", tag)):
            if match.group(1) != ctx.targets.latest("python").name:
                problems.append(f"{image}:{tag} Python")
        if image == "node" and (match := re.match(r"(\d+)", tag)):
            if match.group(1) != ctx.targets.latest("nodejs").name:
                problems.append(f"{image}:{tag} Node.js")
    return (
        RawResult.ko(summarize(dict.fromkeys(problems))) if problems else RawResult.ok()
    )


@check("DOCK-PUBLISH")
def dock_publish(ctx: Context) -> RawResult:
    text = ctx.workflows_text
    if "openzim/overview/.github/workflows/docker-publish.yaml" in text:
        return RawResult.ok()
    if "openzim/docker-publish-action" in text:
        return RawResult.ko("uses openzim/docker-publish-action")
    return RawResult.ko("no Docker publication workflow found")


@check("DOCK-MULTIARCH")
def dock_multiarch(ctx: Context) -> RawResult:
    if ctx.component.profile != "scraper":
        return RawResult.na("scrapers only")
    if "linux/arm64" in ctx.workflows_text:
        return RawResult.ok()
    return RawResult.ko("no linux/arm64 build")


@check("DOCK-SOURCE-LABEL")
def dock_source_label(ctx: Context) -> RawResult:
    if "org.opencontainers.image.source" in read_text(ctx.files.dockerfile_path):
        return RawResult.ok()
    return RawResult.ko("no org.opencontainers.image.source label")


@check("DOCK-BUILDS")
def dock_builds(ctx: Context) -> RawResult:
    if not ctx.files.dockerfile_path:
        return RawResult.ko("no Dockerfile found")
    return RawResult.unknown("not automated yet")


# ---------------------------------------------------------------------------
# SCR-: scrapers
# ---------------------------------------------------------------------------


def offliner_definition(ctx: Context) -> dict[str, Any] | None:
    path = ctx.files.repo.file("offliner-definition.json")
    if not path:
        return None
    return ctx.files.load_json(path) or None


@check("SCR-OFFLINER-DEF")
def scr_offliner_def(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.ko("no valid offliner-definition.json")
    if "update-zimfarm-offliner-definition.yaml" not in ctx.workflows_text:
        return RawResult.ko("not published with the reusable workflow")
    return RawResult.ok()


EXPECTED_METADATA = [
    "Name",
    "Title",
    "Description",
    "LongDescription",
    "Creator",
    "Publisher",
    "Language",
    "Illustration",
]


@check("SCR-ZIM-METADATA-MAPPING")
def scr_zim_metadata_mapping(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.ko("no offliner-definition.json")
    mapped = {m.get("metadata") for m in definition.get("zimMetadata", [])}
    missing = [m for m in EXPECTED_METADATA if m not in mapped]
    return RawResult.ko(f"missing {summarize(missing)}") if missing else RawResult.ok()


@check("SCR-OUTPUT")
def scr_output(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.ko("no offliner-definition.json")
    value = definition.get("stdOutput")
    if value is True:
        return RawResult.ok()
    return RawResult.ko(f"stdOutput is {value!r}")


@check("SCR-PROGRESS")
def scr_progress(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.ko("no offliner-definition.json")
    value = definition.get("stdStats")
    if value is True:
        return RawResult.ok()
    if value:
        return RawResult.ok(f"with --{value}")
    return RawResult.ko("stdStats is false")


STANDARD_METADATA_FLAGS = [
    "name",
    "title",
    "description",
    "long_description",
    "creator",
    "publisher",
    "tags",
    "zim_file",
]


def _flags(definition: dict[str, Any]) -> set[str]:
    flags = definition.get("flags", {})
    return {f.replace("-", "_") for f in flags}


@check("SCR-CLI-METADATA")
def scr_cli_metadata(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.unknown("no offliner-definition.json")
    missing = [f for f in STANDARD_METADATA_FLAGS if f not in _flags(definition)]
    if missing:
        return RawResult.ko(f"missing --{', --'.join(missing)}".replace("_", "-"))
    return RawResult.ok()


@check("SCR-CLI-COMMON")
def scr_cli_common(ctx: Context) -> RawResult:
    definition = offliner_definition(ctx)
    if definition is None:
        return RawResult.unknown("no offliner-definition.json")
    missing = [f for f in ("debug", "tmp_dir") if f not in _flags(definition)]
    if missing:
        return RawResult.ko(f"missing --{', --'.join(missing)}".replace("_", "-"))
    return RawResult.ok("--version not checked")


@check("SCR-ZIM-METADATA")
def scr_zim_metadata(ctx: Context) -> RawResult:
    if "zimcheck" in ctx.workflows_text:
        return RawResult.ok("zimcheck run in CI")
    return RawResult.unknown("no zimcheck in CI")


@check("SCR-INTEGRATION-TESTS")
def scr_integration_tests(ctx: Context) -> RawResult:
    if "zimcheck" in ctx.workflows_text:
        return RawResult.ok()
    return RawResult.ko("no zimcheck in CI")


@check("SCR-DAILY-TESTS")
def scr_daily_tests(ctx: Context) -> RawResult:
    for wf in ctx.files.repo.workflows:
        if "schedule" in wf.triggers and TEST_RE.search(wf.text):
            return RawResult.ok(wf.path.name)
    return RawResult.ko("no scheduled tests workflow")


# ---------------------------------------------------------------------------
# LIB-: libraries
# ---------------------------------------------------------------------------


@check("LIB-TYPED")
def lib_typed(ctx: Context) -> RawResult:
    if "python" in ctx.component.stacks:
        root = ctx.files.python_root
        if list(root.glob("src/**/py.typed")) or list(root.glob("src/**/*.pyi")):
            return RawResult.ok()
        return RawResult.ko("no py.typed nor .pyi")
    package = ctx.files.load_json(ctx.files.node_package_path)
    if package.get("types") or package.get("typings"):
        return RawResult.ok()
    return RawResult.ko("no types in package.json")


@check("LIB-DOCS")
def lib_docs(ctx: Context) -> RawResult:
    if re.search(
        r"\b(mkdocs|sphinx|typedoc|docs:build|docs build)\b", ctx.workflows_text
    ):
        return RawResult.ok()
    return RawResult.ko("no documentation build in CI")


@check("LIB-BINARIES")
def lib_binaries(ctx: Context) -> RawResult:
    root = ctx.files.repo.root
    compiled = (root / "binding.gyp").exists() or "cython" in read_text(
        ctx.files.pyproject_path
    ).lower()
    if not compiled:
        return RawResult.na("no compiled code")
    text = ctx.workflows_text.lower()
    missing = [
        target
        for target, patterns in {
            "Linux aarch64": ("aarch64", "arm64"),
            "macOS": ("macos",),
            "Windows": ("windows",),
        }.items()
        if not any(p in text for p in patterns)
    ]
    if missing:
        return RawResult.ko(f"no {summarize(missing)} build in CI")
    return RawResult.ok()


# ---------------------------------------------------------------------------
# PLT-: platform
# ---------------------------------------------------------------------------


@check("PLT-UI-DARK", "PLT-UI-RESPONSIVE")
def plt_ui(ctx: Context) -> RawResult:
    if "frontend" not in ctx.component.stacks:
        return RawResult.na("no web UI")
    return RawResult.unknown("manual check")


@check("PLT-DB-MIGRATIONS")
def plt_db_migrations(ctx: Context) -> RawResult:
    root = ctx.files.python_root
    names = {r.name.lower() for r, _ in python_requirements(ctx)}
    if not names.intersection({"sqlalchemy", "alembic", "psycopg", "psycopg2"}):
        return RawResult.na("no database")
    if list(root.glob("**/alembic.ini")):
        return RawResult.ok("Alembic (models/migrations sync not checked)")
    return RawResult.ko("no Alembic migrations")


@check("PLT-API-DOC")
def plt_api_doc(ctx: Context) -> RawResult:
    names = {r.name.lower() for r, _ in python_requirements(ctx)}
    if "fastapi" in names:
        return RawResult.ok("FastAPI (OpenAPI built-in)")
    if names.intersection({"flask", "django", "starlette", "aiohttp"}):
        return RawResult.unknown("web framework without built-in OpenAPI")
    return RawResult.na("no HTTP API")


@check("PLT-DEV-ENV")
def plt_dev_env(ctx: Context) -> RawResult:
    repo = ctx.files.repo
    compose = repo.file("dev/docker-compose.yml") or repo.file("dev/compose.yaml")
    if not compose:
        return RawResult.ko("no dev/docker-compose.yml")
    documented = "docker" in read_text(repo.file("dev/README.md")).lower() or (
        "dev/" in read_text(repo.file("CONTRIBUTING.md"))
    )
    return RawResult.ok() if documented else RawResult.ko("not documented")
