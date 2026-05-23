"""Validator unit tests — each catches at least one known-bad output."""

from __future__ import annotations

from datetime import date

from lawyer_admin.models import (
    ConflictCheckOutput,
    ContractSection,
    DeadlineInput,
    DeadlineOutput,
    DemandLetterInput,
    DemandLetterOutput,
    DocumentSummaryInput,
    DocumentSummaryOutput,
    IntakeInput,
    IntakeOutput,
    Jurisdiction,
    NarratedEntry,
    NDAInput,
    NDAOutput,
    NDAType,
    Party,
    PrejudiceBasis,
    TimeEntry,
    TimeNarrativeInput,
    TimeNarrativeOutput,
    Urgency,
)
from lawyer_admin.validation import (
    validate_conflict_check,
    validate_deadline_output,
    validate_demand_letter,
    validate_doc_summary,
    validate_intake,
    validate_nda,
    validate_time_narrative,
)


def _errors(issues):
    return [i for i in issues if i.severity == "error"]


# ---- intake ----------------------------------------------------------------


def test_intake_catches_missing_parties() -> None:
    inp = IntakeInput(free_text="x", jurisdiction=Jurisdiction.SG)
    out = IntakeOutput(
        parties=[],
        issue_type="contract dispute",
        jurisdiction=Jurisdiction.SG,
        urgency=Urgency.LOW,
        summary="A reasonably long summary describing the matter.",
    )
    assert any(
        i.code == "intake.no_parties" for i in _errors(validate_intake(inp, out))
    )


def test_intake_passes_with_minimum_data() -> None:
    inp = IntakeInput(free_text="x", jurisdiction=Jurisdiction.SG)
    out = IntakeOutput(
        parties=[Party(name="Alice", role="Tenant")],
        issue_type="tenancy / deposit recovery (contract)",
        jurisdiction=Jurisdiction.SG,
        urgency=Urgency.MEDIUM,
        summary="Tenant seeks return of $4,500 deposit; tenancy ended 3 months ago.",
    )
    assert _errors(validate_intake(inp, out)) == []


# ---- nda -------------------------------------------------------------------


def test_nda_catches_unfilled_placeholders() -> None:
    inp = NDAInput(
        nda_type=NDAType.MUTUAL,
        disclosing_party="Alpha",
        receiving_party="Beta",
        purpose="x",
    )
    out = NDAOutput(
        markdown="confidentiality term return governing law {{effective_date}}",
        redline_summary=[],
        customisations=[],
    )
    issues = validate_nda(inp, out)
    assert any(i.code == "nda.unfilled_placeholders" for i in _errors(issues))


def test_nda_catches_missing_section() -> None:
    inp = NDAInput(
        nda_type=NDAType.MUTUAL,
        disclosing_party="Alpha",
        receiving_party="Beta",
        purpose="x",
    )
    out = NDAOutput(markdown="some random text", redline_summary=[], customisations=[])
    codes = [i.code for i in _errors(validate_nda(inp, out))]
    assert any(c.startswith("nda.missing_section") for c in codes)


# ---- demand letter ---------------------------------------------------------


def test_demand_letter_catches_missing_amount() -> None:
    inp = DemandLetterInput(
        sender_name="Acme",
        sender_address="x",
        sender_contact="x",
        recipient_name="Beta",
        recipient_address="x",
        description_of_obligation="x",
        amount_owed=12500.0,
        deadline=date(2030, 1, 1),
    )
    out = DemandLetterOutput(
        markdown="Recipient: Beta. Acme demands payment.", risk_flags=[]
    )
    issues = validate_demand_letter(inp, out)
    assert any(i.code == "demand.missing_amount" for i in _errors(issues))


def test_demand_letter_requires_without_prejudice_label_when_chosen() -> None:
    inp = DemandLetterInput(
        sender_name="Acme",
        sender_address="x",
        sender_contact="x",
        recipient_name="Beta",
        recipient_address="x",
        description_of_obligation="x",
        amount_owed=10.0,
        deadline=date(2030, 1, 1),
        prejudice_basis=PrejudiceBasis.WITHOUT_PREJUDICE,
    )
    out = DemandLetterOutput(
        markdown="Acme demands SGD 10.00 payment from Beta by 2030-01-01.",
        risk_flags=[],
    )
    issues = validate_demand_letter(inp, out)
    assert any(i.code == "demand.prejudice_label_missing" for i in _errors(issues))


# ---- doc summary -----------------------------------------------------------


def test_doc_summary_flags_unsupported_section() -> None:
    inp = DocumentSummaryInput(document_text="This document is about widgets only.")
    out = DocumentSummaryOutput(
        parties=["Alice"],
        governing_law=None,
        key_clauses=[ContractSection(title="Indemnity", bullets=["x"])],
        obligations=[],
        termination_triggers=[],
        red_flags=[],
        questions_for_counterparty=[],
        executive_summary="Widgets and more widgets.",
    )
    issues = validate_doc_summary(inp, out)
    assert any(i.code == "doc.unsupported_section" for i in issues)


# ---- deadline --------------------------------------------------------------


def test_deadline_validator_catches_wrong_date() -> None:
    inp = DeadlineInput(
        cause_of_action="contract",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2020, 1, 1),
    )
    out = DeadlineOutput(
        cause_of_action="contract",
        jurisdiction=Jurisdiction.SG,
        trigger_date=date(2020, 1, 1),
        limitation_years=6,
        limitation_date=date(2025, 1, 1),  # WRONG, should be 2026-01-01
        statutory_reference="Limitation Act 1959 (SG) s 6(1)(a)",
        notes="x",
    )
    issues = validate_deadline_output(inp, out, expected_years=6)
    assert any(i.code == "deadline.wrong_date" for i in _errors(issues))


# ---- time narrative --------------------------------------------------------


def test_time_narrative_catches_duration_drift() -> None:
    inp = TimeNarrativeInput(
        entries=[TimeEntry(duration_hours=0.4, raw_description="call")]
    )
    out = TimeNarrativeOutput(
        entries=[NarratedEntry(duration_hours=0.5, narrative="Telephoned client.")]
    )
    issues = validate_time_narrative(inp, out)
    assert any(i.code == "time.duration_drift" for i in _errors(issues))


# ---- conflict --------------------------------------------------------------


def test_conflict_catches_bad_risk_score() -> None:
    out = ConflictCheckOutput(
        risk_score=1.5, matches=[], recommended_next_steps=[], explanation="x"
    )
    issues = validate_conflict_check(out)
    assert any(i.code == "conflict.risk_score_range" for i in _errors(issues))
