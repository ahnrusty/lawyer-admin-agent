"""Deadline calculator goldens (deterministic, no LLM call)."""

from __future__ import annotations

from datetime import date

import pytest

from lawyer_admin.capabilities import deadline_calc
from lawyer_admin.models import DeadlineInput, Jurisdiction

GOLDENS: list[tuple[Jurisdiction, str, date, int, date | None]] = [
    # SG
    (Jurisdiction.SG, "contract", date(2020, 1, 1), 6, date(2026, 1, 1)),
    (Jurisdiction.SG, "tort", date(2018, 6, 15), 6, date(2024, 6, 15)),
    (Jurisdiction.SG, "personal_injury", date(2023, 3, 10), 3, date(2026, 3, 10)),
    (Jurisdiction.SG, "recovery_of_land", date(2010, 5, 1), 12, date(2022, 5, 1)),
    (Jurisdiction.SG, "judgment_debt", date(2015, 7, 7), 12, date(2027, 7, 7)),
    (
        Jurisdiction.SG,
        "statutory_penalty",
        date(2024, 2, 29),
        1,
        date(2025, 3, 1),
    ),  # leap-year edge
    (Jurisdiction.SG, "equitable_relief", date(2022, 12, 31), 6, date(2028, 12, 31)),
    # EW
    (Jurisdiction.EW, "contract", date(2019, 4, 1), 6, date(2025, 4, 1)),
    (Jurisdiction.EW, "contract_under_seal", date(2010, 1, 1), 12, date(2022, 1, 1)),
    (Jurisdiction.EW, "tort", date(2020, 9, 9), 6, date(2026, 9, 9)),
    (Jurisdiction.EW, "defamation", date(2025, 1, 1), 1, date(2026, 1, 1)),
    (Jurisdiction.EW, "recovery_of_land", date(2014, 6, 6), 12, date(2026, 6, 6)),
]


@pytest.mark.parametrize("jurisdiction,cause,trigger,years,expected", GOLDENS)
def test_deadline_goldens(
    jurisdiction: Jurisdiction,
    cause: str,
    trigger: date,
    years: int,
    expected: date | None,
) -> None:
    inp = DeadlineInput(
        cause_of_action=cause, jurisdiction=jurisdiction, trigger_date=trigger
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    assert res.output["limitation_years"] == years, res.output
    assert res.output["limitation_date"] == expected.isoformat(), res.output


def test_unknown_combo_refuses_to_compute() -> None:
    inp = DeadlineInput(
        cause_of_action="space_law_violation",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2024, 1, 1),
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    assert res.output["limitation_date"] is None
    assert res.output["limitation_years"] is None
    assert "No matching entry" in res.output["notes"]


def test_no_limitation_period_for_breach_of_trust_with_fraud() -> None:
    inp = DeadlineInput(
        cause_of_action="breach_of_trust_against_trustee_for_fraud",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2010, 1, 1),
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    assert res.output["limitation_years"] is None
    assert res.output["limitation_date"] is None


def test_review_milestones_are_strictly_before_limitation() -> None:
    inp = DeadlineInput(
        cause_of_action="contract",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2024, 1, 1),
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    limitation = date.fromisoformat(res.output["limitation_date"])
    for m in res.output["review_milestones"]:
        d = date.fromisoformat(m["iso_date"])
        assert d < limitation


def test_long_stop_applies_for_latent_damage() -> None:
    inp = DeadlineInput(
        cause_of_action="latent_damage_negligence",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2020, 1, 1),
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    assert res.output["limitation_date"] == "2023-01-01"
    assert res.output["long_stop_date"] == "2035-01-01"


def test_ics_calendar_emitted() -> None:
    inp = DeadlineInput(
        cause_of_action="contract",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2024, 1, 1),
    )
    res = deadline_calc.run(inp, llm=None, use_llm_notes=False)
    ics = res.output["ics_calendar"]
    assert ics and "BEGIN:VCALENDAR" in ics
    assert "Limitation date" in ics
