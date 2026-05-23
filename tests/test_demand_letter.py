"""Demand letter capability snapshot test."""

from __future__ import annotations

from datetime import date

from lawyer_admin.capabilities import demand_letter as cap_demand
from lawyer_admin.models import (
    DemandLetterInput,
    Jurisdiction,
    PrejudiceBasis,
)


def test_demand_letter_runs_with_canned_llm(fake_llm) -> None:
    body = (
        "Acme Pte Ltd\n"
        "1 Test Way\n"
        "claims@acme.example\n\n"
        "23 May 2026\n\n"
        "Beta Co Pte Ltd\n"
        "2 Demo Road\n\n"
        "Reference: DEMAND/20260523/01\n\n"
        "Dear Sir/Madam,\n\n"
        "RE: LETTER OF DEMAND - Outstanding invoice INV-2026-001\n\n"
        "(WITH PREJUDICE)\n\n"
        "1. We refer to the outstanding invoice INV-2026-001.\n"
        "2. The sum of SGD 12,500.00 remains due.\n"
        "3. We hereby formally demand payment by 23 June 2026.\n"
        "4. TAKE NOTICE that if payment is not received we reserve our right to commence legal proceedings against you.\n"
    )
    canned = {"markdown": body, "risk_flags": []}
    llm = fake_llm(json_responses=[canned])
    res = cap_demand.run(
        DemandLetterInput(
            sender_name="Acme Pte Ltd",
            sender_address="1 Test Way",
            sender_contact="claims@acme.example",
            recipient_name="Beta Co Pte Ltd",
            recipient_address="2 Demo Road",
            description_of_obligation="Outstanding invoice INV-2026-001",
            amount_owed=12500.0,
            currency="SGD",
            deadline=date(2026, 6, 23),
            prejudice_basis=PrejudiceBasis.WITH_PREJUDICE,
            jurisdiction=Jurisdiction.SG,
        ),
        llm=llm,
    )
    assert res.capability == "demand_letter"
    errs = [i for i in res.validation_issues if i.severity == "error"]
    assert errs == [], errs
