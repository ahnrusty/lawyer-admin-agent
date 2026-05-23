"""End-to-end smoke test that exercises every capability with mocked LLM responses."""

from __future__ import annotations

from datetime import date

from lawyer_admin.capabilities import (
    conflict_check as cap_conflict,
)
from lawyer_admin.capabilities import (
    deadline_calc as cap_deadline,
)
from lawyer_admin.capabilities import (
    demand_letter as cap_demand,
)
from lawyer_admin.capabilities import (
    intake as cap_intake,
)
from lawyer_admin.capabilities import (
    nda as cap_nda,
)
from lawyer_admin.capabilities import (
    time_narrative as cap_time,
)
from lawyer_admin.models import (
    ConflictCheckInput,
    DeadlineInput,
    DemandLetterInput,
    ExistingMatter,
    IntakeInput,
    Jurisdiction,
    NDAInput,
    NDAType,
    NewMatter,
    PrejudiceBasis,
    TimeEntry,
    TimeNarrativeInput,
)


def test_smoke_all_capabilities(fake_llm) -> None:
    # Intake
    intake_canned = {
        "parties": [{"name": "Test Party", "role": "claimant"}],
        "issue_type": "contract dispute",
        "key_dates": [],
        "claim_value": "SGD 1,000",
        "jurisdiction": "SG",
        "urgency": "medium",
        "conflicts_to_check": [],
        "next_steps": ["follow up"],
        "summary": "Short test summary describing the matter at hand for the demo run.",
    }
    res1 = cap_intake.run(
        IntakeInput(free_text="test", jurisdiction=Jurisdiction.SG),
        llm=fake_llm(json_responses=[intake_canned]),
    )
    assert res1.capability == "intake"

    # NDA
    nda_canned = {
        "markdown": (
            "## Definitions\n\nConfidential Information.\n\n"
            "## Confidentiality\n\nObligation.\n\n"
            "## Term\n\n3 years.\n\n## Return\n\nReturn or destroy.\n\n"
            "## Governing Law\n\nSingapore.\n\nAcme Pte Ltd Beta Co Pte Ltd"
        ),
        "redline_summary": ["x"],
        "customisations": ["x"],
    }
    res2 = cap_nda.run(
        NDAInput(
            nda_type=NDAType.MUTUAL,
            disclosing_party="Acme Pte Ltd",
            receiving_party="Beta Co Pte Ltd",
            purpose="x",
            duration_years=3,
        ),
        llm=fake_llm(json_responses=[nda_canned]),
    )
    assert res2.capability == "nda"

    # Demand letter
    demand_body = (
        "Acme Pte Ltd 1 Test Way claims@acme\n23 June 2026\nBeta Co Pte Ltd 2 Demo Road\n"
        "WITH PREJUDICE\nThe sum of SGD 100.00 remains due. Pay by 23 July 2026 or we reserve our right to commence legal proceedings against you."
    )
    res3 = cap_demand.run(
        DemandLetterInput(
            sender_name="Acme Pte Ltd",
            sender_address="1 Test Way",
            sender_contact="claims@acme",
            recipient_name="Beta Co Pte Ltd",
            recipient_address="2 Demo Road",
            description_of_obligation="x",
            amount_owed=100.0,
            deadline=date(2026, 7, 23),
            prejudice_basis=PrejudiceBasis.WITH_PREJUDICE,
            jurisdiction=Jurisdiction.SG,
        ),
        llm=fake_llm(json_responses=[{"markdown": demand_body, "risk_flags": []}]),
    )
    assert res3.capability == "demand_letter"

    # Deadline (no LLM)
    res4 = cap_deadline.run(
        DeadlineInput(
            cause_of_action="contract",
            jurisdiction=Jurisdiction.SG,
            trigger_date=date(2020, 1, 1),
        ),
        llm=None,
        use_llm_notes=False,
    )
    assert res4.output["limitation_date"] == "2026-01-01"

    # Time narrative
    time_canned = {
        "entries": [
            {
                "duration_hours": 0.4,
                "matter_reference": "ACME-001",
                "narrative": "Telephone conference with client to discuss proposed amendments to the non-disclosure agreement.",
            }
        ]
    }
    res5 = cap_time.run(
        TimeNarrativeInput(
            entries=[
                TimeEntry(
                    duration_hours=0.4,
                    raw_description="call w/ client re. NDA edits",
                    matter_reference="ACME-001",
                )
            ]
        ),
        llm=fake_llm(json_responses=[time_canned]),
    )
    assert res5.capability == "time_narrative"

    # Conflict (rules first; LLM not used because of empty matches list)
    res6 = cap_conflict.run(
        ConflictCheckInput(
            existing=[
                ExistingMatter(
                    matter_id="M-001",
                    client="BigCo Holdings Pte Ltd",
                    parties=["BigCo Holdings Pte Ltd"],
                    closed=False,
                )
            ],
            new_matter=NewMatter(parties=["BigCo Pte Ltd"]),
        ),
        llm=fake_llm(json_responses=[{"explanation": "Likely related entity."}]),
    )
    assert res6.capability == "conflict_check"
    # parent/sub or alias hit expected
    assert res6.output["risk_score"] >= 0.3
