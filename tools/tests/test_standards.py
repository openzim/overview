import datetime
from pathlib import Path

import pytest

from standards_tool.checks import CHECKS, image_os
from standards_tool.evaluate import ComponentResults, add_months, finalize, grade
from standards_tool.loaders import Targets, load_inventory, load_requirements
from standards_tool.model import (
    Component,
    Level,
    RawResult,
    Requirement,
    Result,
    Scope,
    State,
    Tier,
)

ROOT = Path(__file__).parents[2]
TODAY = datetime.date(2027, 1, 15)


def make_requirement(
    req_id: str = "X-ONE",
    level: Level = Level.MUST,
    reference: datetime.date = datetime.date(2026, 12, 14),
    *,
    baseline: bool = False,
) -> Requirement:
    return Requirement(
        id=req_id,
        title="One",
        file="common.md",
        level=level,
        baseline=baseline,
        scope=Scope.COMPONENT,
        automated=True,
        reference_date=reference,
        applies_to_profile=None,
        applies_to_stack=None,
    )


def make_component(
    profile: str = "scraper", depends_on: list[str] | None = None
) -> Component:
    return Component(
        repo="repo",
        name="repo",
        profile=profile,
        stacks=["python"],
        tier=Tier.FOCUS,
        depends_on=depends_on or [],
    )


def test_repository_standards_are_consistent():
    requirements = load_requirements(ROOT / "standards")
    repos, _ = load_inventory(ROOT / "inventory.yaml")
    assert len(requirements) > 50
    known = {r.name for r in repos}
    for repo in repos:
        for component in repo.components:
            assert set(component.depends_on) <= known, component.key
            assert set(component.exemptions) <= set(requirements), component.key
    # every check is registered for an existing requirement
    assert set(CHECKS) <= set(requirements)


def test_targets():
    targets = Targets.load(ROOT / "standards" / "targets.yaml", TODAY)
    assert targets.is_supported("debian", "trixie")
    assert not targets.is_supported("debian", "buster")
    assert not targets.is_supported("python", "3.8")
    assert targets.latest("python").name == "3.15"


@pytest.mark.parametrize(
    ("image", "tag", "expected"),
    [
        ("python", "3.14-slim-trixie", ("debian", "trixie")),
        ("node", "26-alpine3.23", ("alpine", "3.23")),
        ("node", "24-alpine", None),
        ("alpine", "3.22", ("alpine", "3.22")),
        ("python", "3.13", None),
    ],
)
def test_image_os(image: str, tag: str, expected: tuple[str, str] | None):
    assert image_os(image, tag) == expected


def test_add_months():
    assert add_months(datetime.date(2026, 12, 14), 3) == datetime.date(2027, 3, 14)
    assert add_months(datetime.date(2026, 8, 31), 6) == datetime.date(2027, 2, 28)


@pytest.mark.parametrize(
    ("profile", "today", "expected"),
    [
        ("library", datetime.date(2027, 3, 13), State.GRACE),
        ("library", datetime.date(2027, 3, 14), State.LATE),
        ("scraper", datetime.date(2027, 3, 14), State.GRACE),
        ("scraper", datetime.date(2027, 6, 14), State.LATE),
    ],
)
def test_finalize_deadlines(profile: str, today: datetime.date, expected: State):
    result = finalize(
        make_requirement(), make_component(profile), RawResult.ko("x"), today, {}
    )
    assert result.state == expected


def test_finalize_blocked_only_for_dependency_sensitive_requirements():
    component = make_component(depends_on=["lib"])
    states = {("lib", "PY-LATEST"): State.GRACE, ("lib", "X-ONE"): State.LATE}
    blocked = finalize(
        make_requirement("PY-LATEST"), component, RawResult.ko("x"), TODAY, states
    )
    assert blocked.state == State.BLOCKED
    assert blocked.blocked_by == ["lib"]
    other = finalize(make_requirement(), component, RawResult.ko("x"), TODAY, states)
    assert other.state == State.GRACE


def test_grade():
    requirements = {
        "M1": make_requirement("M1"),
        "M2": make_requirement("M2"),
        "S1": make_requirement("S1", Level.SHOULD),
        "S2": make_requirement("S2", Level.SHOULD),
    }
    cres = ComponentResults(make_component())
    cres.results = {
        "M1": Result("M1", State.PASS),
        "M2": Result("M2", State.GRACE),
        "S1": Result("S1", State.PASS),
        "S2": Result("S2", State.UNKNOWN),
    }
    assert grade(cres, requirements) == "A"
    cres.results["S1"] = Result("S1", State.LATE)
    assert grade(cres, requirements) == "C"
    cres.results["M2"] = Result("M2", State.LATE)
    assert grade(cres, requirements) == "D"


def test_released_flag():
    repos, _ = load_inventory(ROOT / "inventory.yaml")
    released = {r.name: r.components[0].released for r in repos}
    assert released["youtube"]
    assert not released["zimfarm"]
