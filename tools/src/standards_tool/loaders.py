"""Load standards, inventory, targets and manual results from the overview repo."""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from standards_tool.model import Component, Level, Repo, Requirement, Scope, Tier

# requirement file => (profile, stack) it applies to; common.md applies to all
FILES_APPLICABILITY: dict[str, tuple[str | None, str | None]] = {
    "common.md": (None, None),
    "stack-python.md": (None, "python"),
    "stack-node.md": (None, "node"),
    "stack-frontend.md": (None, "frontend"),
    "stack-docker.md": (None, "docker"),
    "scrapers.md": ("scraper", None),
    "libraries.md": ("library", None),
    "platform.md": ("platform", None),
}

HEADING_RE = re.compile(r"^### ([A-Z]+(?:-[A-Z0-9]+)+): (.+)$", re.MULTILINE)
FIELD_RE = re.compile(r"^- \*\*(\w+)\*\*: (.+)$", re.MULTILINE)
HISTORY_RE = re.compile(r"^  - (\d{4}-\d{2}-\d{2}):", re.MULTILINE)


def load_requirements(standards_dir: Path) -> dict[str, Requirement]:
    requirements: dict[str, Requirement] = {}
    for filename, (profile, stack) in FILES_APPLICABILITY.items():
        text = (standards_dir / filename).read_text()
        headings = list(HEADING_RE.finditer(text))
        for index, heading in enumerate(headings):
            end = (
                headings[index + 1].start() if index + 1 < len(headings) else len(text)
            )
            block = text[heading.end() : end]
            fields = dict(FIELD_RE.findall(block))
            req_id = heading.group(1)
            dates = [datetime.date.fromisoformat(d) for d in HISTORY_RE.findall(block)]
            missing = {"Level", "Baseline", "Scope", "Check"} - fields.keys()
            if missing or not dates:
                raise ValueError(f"{filename}: {req_id} lacks {missing or 'History'}")
            if req_id in requirements:
                raise ValueError(f"{filename}: duplicate requirement {req_id}")
            requirements[req_id] = Requirement(
                id=req_id,
                title=heading.group(2).strip(),
                file=filename,
                level=Level(fields["Level"].split()[0]),
                baseline=fields["Baseline"].strip().lower() == "yes",
                scope=Scope(fields["Scope"].strip()),
                automated=fields["Check"].startswith("automated"),
                reference_date=max(dates),
                applies_to_profile=profile,
                applies_to_stack=stack,
            )
    return requirements


def load_inventory(path: Path) -> tuple[list[Repo], dict[str, str]]:
    """Return graded repositories, and reference implementations"""
    data: dict[str, Any] = yaml.safe_load(path.read_text())
    repos: list[Repo] = []
    for name, repo_data in data["repos"].items():
        tier_value = repo_data.get("tier")
        if not tier_value:
            raise ValueError(f"inventory: {name} has no tier")
        tier = Tier(tier_value)
        components = [
            Component(
                repo=name,
                name=comp_name,
                profile=comp["profile"],
                stacks=list(comp.get("stacks", [])),
                tier=Tier(comp.get("tier", tier)),
                path=comp.get("path", ""),
                released=bool(repo_data.get("released", True)),
                dockerfile=comp.get("dockerfile"),
                depends_on=list(comp.get("depends_on", [])),
                exemptions=dict(comp.get("exemptions", {})),
            )
            for comp_name, comp in repo_data["components"].items()
        ]
        repos.append(
            Repo(
                name=name,
                tier=tier,
                tier_reason=repo_data.get("tier_reason"),
                tier_since=(
                    str(repo_data["tier_since"])
                    if repo_data.get("tier_since")
                    else None
                ),
                components=components,
            )
        )
    return repos, dict(data.get("reference", {}))


def _as_date(value: Any) -> datetime.date | None:
    if value is None:
        return None
    if isinstance(value, datetime.date):
        return value
    return datetime.date.fromisoformat(str(value))


@dataclass
class Version:
    name: str
    released: datetime.date
    eol: datetime.date
    lts: datetime.date | None = None
    codename: str | None = None

    @property
    def sort_key(self) -> tuple[int, ...]:
        return tuple(int(p) for p in self.name.split("."))


class Targets:
    """Facts about runtimes and OSes, see standards/targets.yaml"""

    def __init__(
        self, data: dict[str, dict[str, dict[str, Any]]], today: datetime.date
    ):
        self.today = today
        self.products: dict[str, list[Version]] = {}
        for product, versions in data.items():
            parsed: list[Version] = []
            for name, facts in versions.items():
                released = _as_date(facts["released"])
                eol = _as_date(facts["eol"])
                assert released and eol
                parsed.append(
                    Version(
                        name=name,
                        released=released,
                        eol=eol,
                        lts=_as_date(facts.get("lts")),
                        codename=facts.get("codename"),
                    )
                )
            self.products[product] = sorted(parsed, key=lambda v: v.sort_key)

    @classmethod
    def load(cls, path: Path, today: datetime.date) -> Targets:
        return cls(yaml.safe_load(path.read_text()), today)

    def supported(self, product: str) -> list[Version]:
        """versions released and not end-of-life, oldest first"""
        return [
            v
            for v in self.products[product]
            if v.released <= self.today < v.eol
            and (product != "nodejs" or (v.lts is not None and v.lts <= self.today))
        ]

    def latest(self, product: str) -> Version:
        return self.supported(product)[-1]

    def is_supported(self, product: str, name: str) -> bool:
        return any(name in (v.name, v.codename) for v in self.supported(product))


def load_manual_results(path: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """{component key: {requirement id: {result, date, evidence}}}"""
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}
