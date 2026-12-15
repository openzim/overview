"""Turn raw check results into final states and grades (standards/README.md)."""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Any

from standards_tool.model import (
    Component,
    Level,
    Raw,
    RawResult,
    Requirement,
    Result,
    State,
    Tier,
)

# grace periods, in months after the reference date of a requirement
GRACE_MONTHS = {"library": 3, "scraper": 6, "platform": 6}

# requirements for which a non-compliant library blocks its dependents
DEPENDENCY_SENSITIVE = {"PY-SUPPORTED", "PY-LATEST", "NODE-SUPPORTED", "NODE-LATEST"}

MANUAL_VALIDITY = datetime.timedelta(days=365)


def add_months(date: datetime.date, months: int) -> datetime.date:
    year, month = divmod(date.year * 12 + date.month - 1 + months, 12)
    month += 1
    day = min(date.day, 28 if month == 2 else 30 if month in (4, 6, 9, 11) else 31)
    return datetime.date(year, month, day)


def applies(requirement: Requirement, component: Component) -> bool:
    if requirement.applies_to_profile:
        return component.profile == requirement.applies_to_profile
    if requirement.applies_to_stack:
        return requirement.applies_to_stack in component.stacks
    return True


def graded(requirement: Requirement, tier: Tier) -> bool:
    if requirement.level == Level.MAY:
        return False
    if tier == Tier.FOCUS:
        return True
    if tier == Tier.BEST_EFFORT:
        return requirement.baseline
    return False


def apply_manual(
    raw: RawResult, manual: dict[str, Any] | None, today: datetime.date
) -> RawResult:
    """manual results only replace results which are not automated"""
    if raw.status != Raw.UNKNOWN or not manual:
        return raw
    date = manual.get("date")
    if isinstance(date, str):
        date = datetime.date.fromisoformat(date)
    evidence = str(manual.get("evidence", ""))
    if not isinstance(date, datetime.date):
        return RawResult.unknown("manual result without date")
    if date + MANUAL_VALIDITY < today:
        return RawResult.ko(f"manual check expired ({date})")
    if manual.get("result") == "pass":
        return RawResult.ok(f"checked {date} {evidence}".strip())
    return RawResult.ko(f"checked {date} {evidence}".strip())


@dataclass
class ComponentResults:
    component: Component
    results: dict[str, Result] = field(default_factory=dict[str, Result])

    def graded_results(
        self, requirements: dict[str, Requirement]
    ) -> list[tuple[Requirement, Result]]:
        return [
            (requirements[rid], res)
            for rid, res in self.results.items()
            if graded(requirements[rid], self.component.tier)
        ]


def finalize(
    requirement: Requirement,
    component: Component,
    raw: RawResult,
    today: datetime.date,
    library_states: dict[tuple[str, str], State],
) -> Result:
    match raw.status:
        case Raw.PASS:
            return Result(requirement.id, State.PASS, raw.detail)
        case Raw.NA:
            return Result(requirement.id, State.NA, raw.detail)
        case Raw.UNKNOWN:
            return Result(requirement.id, State.UNKNOWN, raw.detail)
        case Raw.FAIL:
            pass
    deadline = add_months(requirement.reference_date, GRACE_MONTHS[component.profile])
    if requirement.id in DEPENDENCY_SENSITIVE:
        blockers = [
            library
            for library in component.depends_on
            if library_states.get((library, requirement.id), State.PASS)
            not in (State.PASS, State.NA)
        ]
        if blockers:
            return Result(
                requirement.id,
                State.BLOCKED,
                raw.detail,
                deadline=deadline,
                blocked_by=blockers,
            )
    state = State.GRACE if today < deadline else State.LATE
    return Result(requirement.id, state, raw.detail, deadline=deadline)


def grade(cres: ComponentResults, requirements: dict[str, Requirement]) -> str:
    """A to E for focus components, baseline OK/KO for best-effort ones"""
    pairs = cres.graded_results(requirements)
    if cres.component.tier == Tier.BEST_EFFORT:
        return "KO" if any(r.state == State.LATE for _, r in pairs) else "OK"
    must_late = sum(
        1 for req, r in pairs if req.level == Level.MUST and r.state == State.LATE
    )
    if must_late >= 3:
        return "E"
    if must_late:
        return "D"
    should = [r for req, r in pairs if req.level == Level.SHOULD]
    decided = [r for r in should if r.state in (State.PASS, State.LATE)]
    ratio = (
        sum(1 for r in decided if r.state == State.PASS) / len(decided)
        if decided
        else 1.0
    )
    if ratio >= 0.8:
        return "A"
    if ratio >= 0.5:
        return "B"
    return "C"


GRADE_ORDER = ["A", "B", "C", "D", "E"]


def worst_grade(grades: list[str]) -> str:
    if not grades:
        return "-"
    if set(grades) <= {"OK", "KO"}:
        return "KO" if "KO" in grades else "OK"
    letters = [g for g in grades if g in GRADE_ORDER]
    return max(letters, key=GRADE_ORDER.index) if letters else "-"
