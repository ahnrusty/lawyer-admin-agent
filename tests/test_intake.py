"""Intake capability snapshot test using a stubbed LLM."""

from __future__ import annotations

from datetime import date

from lawyer_admin.capabilities import intake as cap_intake
from lawyer_admin.models import IntakeInput, Jurisdiction


def test_intake_runs_with_canned_llm(fake_llm) -> None:
    canned = {
        "parties": [
            {"name": "Alice Tan", "role": "tenant"},
            {"name": "Landlord Co", "role": "landlord"},
        ],
        "issue_type": "tenancy / security deposit recovery (contract)",
        "key_dates": [{"label": "tenancy ended", "iso_date": "2026-02-23"}],
        "claim_value": "SGD 4,500",
        "jurisdiction": "SG",
        "urgency": "medium",
        "conflicts_to_check": ["Landlord Co"],
        "next_steps": [
            "Send a letter of demand for the deposit",
            "Compute limitation date for any contract claim",
        ],
        "summary": "Tenant seeks return of $4,500 deposit; tenancy ended 3 months ago.",
    }
    llm = fake_llm(json_responses=[canned])
    res = cap_intake.run(
        IntakeInput(
            free_text="My landlord refuses to return my deposit.",
            jurisdiction=Jurisdiction.SG,
            intake_date=date(2026, 5, 23),
        ),
        llm=llm,
    )
    assert res.capability == "intake"
    assert res.output["jurisdiction"] == "SG"
    assert len(res.output["parties"]) == 2
    # No errors for this complete output
    errors = [i for i in res.validation_issues if i.severity == "error"]
    assert errors == []
