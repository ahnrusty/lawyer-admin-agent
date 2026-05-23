"""Skill-routing tests."""

from __future__ import annotations

import pytest

from lawyer_admin.router import route_by_rules

CASES = [
    ("draft an NDA between Acme and Beta", "nda"),
    ("Generate a non-disclosure agreement, mutual, 2 years.", "nda"),
    ("send a letter of demand for an unpaid invoice", "demand_letter"),
    ("I need a letter before claim for an outstanding debt", "demand_letter"),
    ("write a demand letter", "demand_letter"),
    (
        "compute the limitation date for a contract claim from 2024-03-15",
        "deadline_calc",
    ),
    ("when does my claim expire under the SG limitation period?", "deadline_calc"),
    ("statute of limitations for a tort action", "deadline_calc"),
    ("summarise this contract", "doc_summary"),
    ("review the agreement and tell me the red flags", "doc_summary"),
    ("expand my time entries into client-ready narratives", "time_narrative"),
    ("billing narrative for these entries", "time_narrative"),
    ("run a conflict check against existing matters", "conflict_check"),
    ("conflict of interest screening for a new client", "conflict_check"),
    ("intake form: prospective client with a tenancy dispute", "intake"),
    ("new matter: my landlord refuses to return my deposit", "intake"),
    ("my landlord has not refunded the deposit", "intake"),
    ("help me with my dispute about a contract", "intake"),
    ("my employer is withholding my final salary", "intake"),
    ("draft a confidentiality agreement", "nda"),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_rule_routing(text: str, expected: str) -> None:
    decision = route_by_rules(text)
    assert decision is not None, f"No rule fired for: {text!r}"
    assert (
        decision.capability == expected
    ), f"Wrong route for {text!r}: got {decision.capability}, expected {expected}"


def test_route_by_rules_returns_none_for_pure_unknown() -> None:
    assert route_by_rules("hello world how are you?") is None
