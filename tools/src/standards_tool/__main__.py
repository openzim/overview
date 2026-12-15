"""standards-tool: check openZIM projects and generate overviews.

standards-tool check     # clone repositories, run checks, write <profile>/results.json
standards-tool generate  # write <profile>/README.md from results.json files
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import traceback
from pathlib import Path
from typing import Any

from standards_tool import remote, render
from standards_tool.checks import CHECKS, Context
from standards_tool.evaluate import (
    ComponentResults,
    applies,
    apply_manual,
    finalize,
    grade,
)
from standards_tool.loaders import (
    Targets,
    load_inventory,
    load_manual_results,
    load_requirements,
)
from standards_tool.model import (
    Component,
    RawResult,
    Repo,
    Requirement,
    Scope,
    State,
    Tier,
)
from standards_tool.workspace import ComponentFiles, RepoFiles, clone

PROFILES = {"scraper": "scrapers", "library": "libraries", "platform": "platform"}


def find_overview_root() -> Path:
    for folder in [Path.cwd(), *Path.cwd().parents]:
        if (folder / "inventory.yaml").exists() and (folder / "standards").is_dir():
            return folder
    sys.exit("run from within the openzim/overview repository")


def raw_result(
    requirement: Requirement, component: Component, ctx: Context
) -> RawResult:
    if requirement.id in component.exemptions:
        return RawResult.na(f"exempted: {component.exemptions[requirement.id]}")
    func = CHECKS.get(requirement.id)
    if func is None:
        return RawResult.unknown(
            "manual check" if not requirement.automated else "not automated yet"
        )
    try:
        return func(ctx)
    except Exception as exc:
        traceback.print_exc()
        return RawResult.unknown(f"check error: {exc}")


def check_command(args: argparse.Namespace) -> None:
    root = find_overview_root()
    today: datetime.date = args.today
    requirements = load_requirements(root / "standards")
    repos, _ = load_inventory(root / "inventory.yaml")
    targets = Targets.load(root / "standards" / "targets.yaml", today)
    manual = load_manual_results(root / "manual-results.yaml")
    cache_dir = root / ".cache" / "repos"
    only = set(args.repos.split(",")) if args.repos else None

    archived: dict[str, bool] = {}
    raws: dict[str, tuple[Component, dict[str, RawResult]]] = {}
    for repo in repos:
        if only and repo.name not in only:
            continue
        if not args.offline:
            archived[repo.name] = bool(remote.repo_info(repo.name).get("archived"))
            if archived[repo.name]:
                print(f"{repo.name}: archived on GitHub", file=sys.stderr)
                if repo.tier != Tier.DORMANT:
                    print(f"  warning: declared {repo.tier}", file=sys.stderr)
        if archived.get(repo.name) or repo.tier == Tier.DORMANT:
            continue
        print(f"checking {repo.name}", file=sys.stderr)
        repo_files = RepoFiles(clone(repo.name, cache_dir, refresh=not args.no_fetch))
        repo_scope_cache: dict[str, RawResult] = {}
        for component in repo.components:
            if component.tier in (Tier.DORMANT, Tier.ARCHIVED):
                continue
            ctx = Context(
                component=component,
                files=ComponentFiles(component, repo_files),
                targets=targets,
                today=today,
                offline=args.offline,
            )
            component_raws: dict[str, RawResult] = {}
            for requirement in requirements.values():
                if not applies(requirement, component):
                    continue
                if (
                    requirement.scope == Scope.REPO
                    and requirement.id in repo_scope_cache
                    and requirement.id not in component.exemptions
                ):
                    raw = repo_scope_cache[requirement.id]
                else:
                    raw = raw_result(requirement, component, ctx)
                    if requirement.scope == Scope.REPO:
                        repo_scope_cache[requirement.id] = raw
                component_raws[requirement.id] = apply_manual(
                    raw, manual.get(component.key, {}).get(requirement.id), today
                )
            raws[component.key] = (component, component_raws)

    # finalize libraries before their dependents, so that "blocked" can be computed
    library_states: dict[tuple[str, str], State] = {}
    finalized: dict[str, ComponentResults] = {}
    pending = dict(raws)
    while pending:
        progress = False
        for key, (component, component_raws) in list(pending.items()):
            waiting = [
                d
                for d in component.depends_on
                if any(c.repo == d for c, _ in pending.values() if c is not component)
            ]
            if waiting:
                continue
            cres = ComponentResults(component)
            for req_id, raw in component_raws.items():
                result = finalize(
                    requirements[req_id], component, raw, today, library_states
                )
                cres.results[req_id] = result
                if component.profile == "library":
                    library_states[(component.repo, req_id)] = result.state
            finalized[key] = cres
            del pending[key]
            progress = True
        if not progress:
            sys.exit(f"dependency cycle among {sorted(pending)}")

    write_results(root, repos, requirements, finalized, archived, today, only)


def write_results(
    root: Path,
    repos: list[Repo],
    requirements: dict[str, Requirement],
    finalized: dict[str, ComponentResults],
    archived: dict[str, bool],
    today: datetime.date,
    only: set[str] | None,
) -> None:
    for profile, folder in PROFILES.items():
        path = root / folder / "results.json"
        previous: dict[str, Any] = (
            json.loads(path.read_text()) if only and path.exists() else {}
        )
        components = {c["key"]: c for c in previous.get("components", [])}
        repos_data = {r["name"]: r for r in previous.get("repos", [])}
        for repo in repos:
            if only and repo.name not in only:
                continue
            if not any(c.profile == profile for c in repo.components):
                continue
            tier = Tier.ARCHIVED if archived.get(repo.name) else repo.tier
            repos_data[repo.name] = {
                "name": repo.name,
                "tier": str(tier),
                "tier_reason": repo.tier_reason,
                "tier_since": repo.tier_since,
            }
            for component in repo.components:
                if component.profile != profile:
                    continue
                cres = finalized.get(component.key)
                components[component.key] = {
                    "key": component.key,
                    "repo": component.repo,
                    "name": component.name,
                    "tier": str(component.tier if cres else tier),
                    "stacks": component.stacks,
                    "depends_on": component.depends_on,
                    "grade": grade(cres, requirements) if cres else None,
                    "results": [
                        {
                            "id": r.requirement,
                            "state": str(r.state),
                            "detail": r.detail,
                            "deadline": r.deadline.isoformat() if r.deadline else None,
                            "blocked_by": r.blocked_by,
                        }
                        for r in (cres.results.values() if cres else [])
                    ],
                }
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "generated": today.isoformat(),
                    "repos": sorted(repos_data.values(), key=lambda r: r["name"]),
                    "components": sorted(components.values(), key=lambda c: c["key"]),
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )
        print(f"wrote {path.relative_to(root)}", file=sys.stderr)


def generate_command(args: argparse.Namespace) -> None:
    root = find_overview_root()
    requirements = load_requirements(root / "standards")
    for profile, folder in PROFILES.items():
        path = root / folder / "results.json"
        if not path.exists():
            print(f"{path} missing, run `check` first", file=sys.stderr)
            continue
        data = json.loads(path.read_text())
        (root / folder / "README.md").write_text(
            render.overview(profile, data, requirements)
        )
        print(f"wrote {folder}/README.md", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(prog="standards-tool", description=__doc__)
    sub = parser.add_subparsers(required=True)

    check = sub.add_parser("check", help="run checks and write results.json files")
    check.add_argument("--repos", help="comma-separated repositories (default: all)")
    check.add_argument(
        "--offline", action="store_true", help="no GitHub/PyPI/npm API calls"
    )
    check.add_argument(
        "--no-fetch", action="store_true", help="do not update existing clones"
    )
    check.add_argument(
        "--today",
        type=datetime.date.fromisoformat,
        default=datetime.date.today(),  # noqa: DTZ011
        help="evaluation date (YYYY-MM-DD), default: today",
    )
    check.set_defaults(func=check_command)

    generate = sub.add_parser("generate", help="write overviews from results.json")
    generate.set_defaults(func=generate_command)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
