"""Skills loader tests."""

from __future__ import annotations

import pytest

from lawyer_admin.skills import list_skills, load_skill

SKILL_NAMES = [
    "intake",
    "nda",
    "demand_letter",
    "demand-letter",  # hyphen variant
    "doc-summary",
    "deadline_calc",
    "time-narrative",
    "conflict-check",
]


@pytest.mark.parametrize(
    "name",
    [
        "intake",
        "nda",
        "demand-letter",
        "doc-summary",
        "deadline-calc",
        "time-narrative",
        "conflict-check",
    ],
)
def test_every_skill_loads(name: str) -> None:
    skill = load_skill(name)
    assert skill.name
    assert skill.description
    assert skill.body
    assert skill.budget_tokens > 0


def test_skill_has_one_shot_example() -> None:
    """Every SKILL.md should include at least one worked example inline."""
    for skill in list_skills():
        body = skill.body.lower()
        assert (
            "example" in body
        ), f"{skill.name}: SKILL.md should include at least one example"


def test_alias_resolution() -> None:
    """Both underscore and hyphen variants of names resolve."""
    a = load_skill("demand_letter")
    b = load_skill("demand-letter")
    assert a.body == b.body


def test_list_skills_returns_seven() -> None:
    skills = list_skills()
    names = sorted(s.name for s in skills)
    assert len(skills) == 7, names
    assert "intake" in names
    assert "nda" in names
    assert "demand_letter" in names
