"""Data model shared by loaders, checks, evaluation and rendering."""

from __future__ import annotations

import datetime
import enum
from dataclasses import dataclass, field


class Level(enum.StrEnum):
    MUST = "MUST"
    SHOULD = "SHOULD"
    MAY = "MAY"


class Scope(enum.StrEnum):
    COMPONENT = "component"
    REPO = "repo"


@dataclass(frozen=True)
class Requirement:
    id: str
    title: str
    file: str
    level: Level
    baseline: bool
    scope: Scope
    automated: bool
    # most recent History date: reference for deadlines
    reference_date: datetime.date
    # what the requirement file applies to: a profile or a stack name
    applies_to_profile: str | None
    applies_to_stack: str | None

    @property
    def anchor(self) -> str:
        """GitHub markdown anchor of the requirement heading"""
        text = f"{self.id}: {self.title}".lower()
        text = "".join(c for c in text if c.isalnum() or c in " -_")
        return text.replace(" ", "-")

    @property
    def url(self) -> str:
        return f"../standards/{self.file}#{self.anchor}"


class Tier(enum.StrEnum):
    FOCUS = "focus"
    BEST_EFFORT = "best-effort"
    DORMANT = "dormant"
    ARCHIVED = "archived"


@dataclass
class Component:
    repo: str
    name: str
    profile: str
    stacks: list[str]
    tier: Tier
    path: str = ""
    released: bool = True
    dockerfile: str | None = None
    depends_on: list[str] = field(default_factory=list[str])
    exemptions: dict[str, str] = field(default_factory=dict[str, str])

    @property
    def key(self) -> str:
        return self.repo if self.name == self.repo else f"{self.repo}/{self.name}"


@dataclass
class Repo:
    name: str
    tier: Tier
    tier_reason: str | None
    tier_since: str | None
    components: list[Component]


class Raw(enum.StrEnum):
    """Result of a check, before deadlines and dependencies are considered"""

    PASS = "pass"
    FAIL = "fail"
    NA = "n/a"
    UNKNOWN = "unknown"  # manual check not recorded, check not automated, or error


@dataclass
class RawResult:
    status: Raw
    detail: str = ""

    @classmethod
    def ok(cls, detail: str = "") -> RawResult:
        return cls(Raw.PASS, detail)

    @classmethod
    def ko(cls, detail: str) -> RawResult:
        return cls(Raw.FAIL, detail)

    @classmethod
    def na(cls, detail: str = "") -> RawResult:
        return cls(Raw.NA, detail)

    @classmethod
    def unknown(cls, detail: str) -> RawResult:
        return cls(Raw.UNKNOWN, detail)


class State(enum.StrEnum):
    """Final result, as documented in standards/README.md#results"""

    PASS = "pass"
    GRACE = "grace"
    BLOCKED = "blocked"
    LATE = "late"
    NA = "n/a"
    UNKNOWN = "unknown"


STATE_ICONS = {
    State.PASS: "✅",
    State.GRACE: "⏳",
    State.BLOCKED: "🔒",
    State.LATE: "❌",
    State.NA: "➖",  # noqa: RUF001
    State.UNKNOWN: "❔",
}


@dataclass
class Result:
    requirement: str
    state: State
    detail: str = ""
    deadline: datetime.date | None = None
    blocked_by: list[str] = field(default_factory=list[str])
