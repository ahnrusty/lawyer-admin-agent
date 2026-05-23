"""Per-capability validators.

These run *after* the LLM has produced output, and (where a validator returns
errors) the capability runner asks the LLM to fix the specific issues once.

Validators are deterministic Python — they NEVER call the LLM themselves.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from ..models import (
    ConflictCheckOutput,
    DeadlineInput,
    DeadlineOutput,
    DemandLetterInput,
    DemandLetterOutput,
    DocumentSummaryInput,
    DocumentSummaryOutput,
    IntakeInput,
    IntakeOutput,
    Jurisdiction,
    NDAInput,
    NDAOutput,
    TimeNarrativeInput,
    TimeNarrativeOutput,
    ValidationIssue,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


_PLACEHOLDER_RE = re.compile(r"\{\{\s*[A-Za-z0-9_]+\s*\}\}")
_REQUIRED_NDA_HEADINGS = (
    "confidential information",
    "confidentiality",
    "term",
    "return",
    "governing law",
)


def _err(code: str, message: str, field: str | None = None) -> ValidationIssue:
    return ValidationIssue(severity="error", code=code, message=message, field=field)


def _warn(code: str, message: str, field: str | None = None) -> ValidationIssue:
    return ValidationIssue(severity="warning", code=code, message=message, field=field)


# ---------------------------------------------------------------------------
# 1. Intake
# ---------------------------------------------------------------------------


def validate_intake(inp: IntakeInput, out: IntakeOutput) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if not out.parties:
        issues.append(
            _err("intake.no_parties", "At least one party must be identified.")
        )
    if not out.issue_type or out.issue_type.strip() == "":
        issues.append(_err("intake.no_issue_type", "issue_type must be populated."))
    if out.jurisdiction not in {Jurisdiction.SG, Jurisdiction.EW, Jurisdiction.OTHER}:
        issues.append(
            _err(
                "intake.bad_jurisdiction",
                f"Unsupported jurisdiction: {out.jurisdiction}",
            )
        )
    if out.jurisdiction == Jurisdiction.OTHER:
        issues.append(
            _warn(
                "intake.jurisdiction_other",
                "Jurisdiction is OTHER. The system can still produce intake output but downstream "
                "deadline / clause work will fall back to generic guidance.",
            )
        )
    if out.summary and len(out.summary) < 30:
        issues.append(_warn("intake.short_summary", "Summary is unusually short."))
    return issues


# ---------------------------------------------------------------------------
# 2. NDA
# ---------------------------------------------------------------------------


def validate_nda(inp: NDAInput, out: NDAOutput) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    md = (out.markdown or "").lower()
    if not md:
        issues.append(_err("nda.empty", "Generated NDA is empty."))
        return issues
    for required in _REQUIRED_NDA_HEADINGS:
        if required not in md:
            issues.append(
                _err(
                    f"nda.missing_section.{required.replace(' ', '_')}",
                    f"NDA appears to be missing a section about '{required}'.",
                    field="markdown",
                )
            )
    placeholders = _PLACEHOLDER_RE.findall(out.markdown)
    if placeholders:
        issues.append(
            _err(
                "nda.unfilled_placeholders",
                f"Unfilled placeholders found: {sorted(set(placeholders))}",
                field="markdown",
            )
        )
    if inp.disclosing_party.lower() not in md:
        issues.append(
            _warn(
                "nda.party_name_missing",
                f"Disclosing party name '{inp.disclosing_party}' does not appear verbatim in the NDA.",
                field="markdown",
            )
        )
    if inp.receiving_party.lower() not in md:
        issues.append(
            _warn(
                "nda.party_name_missing",
                f"Receiving party name '{inp.receiving_party}' does not appear verbatim in the NDA.",
                field="markdown",
            )
        )
    return issues


# ---------------------------------------------------------------------------
# 3. Demand letter
# ---------------------------------------------------------------------------


def validate_demand_letter(
    inp: DemandLetterInput, out: DemandLetterOutput
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    md = out.markdown or ""
    if not md.strip():
        issues.append(_err("demand.empty", "Generated demand letter is empty."))
        return issues
    placeholders = _PLACEHOLDER_RE.findall(md)
    if placeholders:
        issues.append(
            _err(
                "demand.unfilled_placeholders",
                f"Unfilled placeholders found: {sorted(set(placeholders))}",
            )
        )
    # required artefacts
    money_str = f"{inp.amount_owed:,.2f}"
    if (
        money_str not in md
        and f"{int(inp.amount_owed):,}" not in md
        and str(inp.amount_owed) not in md
    ):
        issues.append(
            _err(
                "demand.missing_amount",
                "Amount owed is not present in the letter body.",
            )
        )
    if inp.recipient_name not in md:
        issues.append(
            _err("demand.missing_recipient", "Recipient name is not present.")
        )
    if inp.sender_name not in md:
        issues.append(_err("demand.missing_sender", "Sender name is not present."))
    deadline_iso = inp.deadline.isoformat()
    deadline_long = inp.deadline.strftime("%d %B %Y")
    if deadline_iso not in md and deadline_long not in md:
        issues.append(
            _warn("demand.deadline_format", "Deadline date not in ISO or long format.")
        )
    if (
        "consequence" not in md.lower()
        and "fail" not in md.lower()
        and "proceed" not in md.lower()
    ):
        issues.append(
            _warn(
                "demand.consequences_missing",
                "Letter does not seem to spell out consequences of non-payment.",
            )
        )
    if (
        inp.prejudice_basis.value == "without_prejudice"
        and "without prejudice" not in md.lower()
    ):
        issues.append(
            _err(
                "demand.prejudice_label_missing",
                "Letter is missing 'without prejudice' label.",
            )
        )
    return issues


# ---------------------------------------------------------------------------
# 4. Document summary (anti-hallucination cross-check)
# ---------------------------------------------------------------------------


def validate_doc_summary(
    inp: DocumentSummaryInput, out: DocumentSummaryOutput
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    src = inp.document_text.lower()
    if not out.executive_summary:
        issues.append(_err("doc.no_summary", "Executive summary is missing."))
    if not out.key_clauses:
        issues.append(_warn("doc.no_clauses", "No key clauses extracted."))
    # Check that each claimed clause heading has at least a fuzzy hit in the source.
    for section in out.key_clauses:
        head = (section.title or "").strip().lower()
        if not head:
            continue
        keywords = [w for w in re.findall(r"[a-z]+", head) if len(w) > 3]
        if keywords and not any(k in src for k in keywords):
            issues.append(
                _warn(
                    "doc.unsupported_section",
                    f"Section '{section.title}' has no obvious anchor in the source text.",
                )
            )
    # Verify governing law claim if present.
    if out.governing_law and out.governing_law.lower() not in src:
        issues.append(
            _warn(
                "doc.gov_law_unsupported",
                f"Governing law claim '{out.governing_law}' not found verbatim in source.",
            )
        )
    return issues


# ---------------------------------------------------------------------------
# 5. Deadline calculator (deterministic, must be exact)
# ---------------------------------------------------------------------------


def validate_deadline_output(
    inp: DeadlineInput,
    out: DeadlineOutput,
    expected_years: int | None,
    expected_long_stop_years: int | None = None,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if expected_years is None:
        if out.limitation_date is not None:
            issues.append(
                _err(
                    "deadline.unexpected_limitation",
                    "Cause of action has no limitation period in the table; output should not declare one.",
                )
            )
        return issues
    expected = _add_years(inp.trigger_date, expected_years)
    if out.limitation_date != expected:
        issues.append(
            _err(
                "deadline.wrong_date",
                f"Expected limitation_date={expected.isoformat()}, got {out.limitation_date}",
                field="limitation_date",
            )
        )
    if out.limitation_years != expected_years:
        issues.append(
            _err(
                "deadline.wrong_years",
                f"Expected limitation_years={expected_years}, got {out.limitation_years}",
                field="limitation_years",
            )
        )
    if expected_long_stop_years is not None:
        ls_expected = _add_years(inp.trigger_date, expected_long_stop_years)
        if out.long_stop_date != ls_expected:
            issues.append(
                _err(
                    "deadline.wrong_long_stop",
                    f"Expected long_stop_date={ls_expected.isoformat()}, got {out.long_stop_date}",
                    field="long_stop_date",
                )
            )
    # Review milestones must be strictly before the limitation date.
    if out.limitation_date:
        for m in out.review_milestones:
            try:
                d = date.fromisoformat(m.iso_date)
            except ValueError:
                issues.append(
                    _err("deadline.bad_milestone_date", f"Bad ISO date: {m.iso_date}")
                )
                continue
            if d >= out.limitation_date:
                issues.append(
                    _err(
                        "deadline.milestone_after_limitation",
                        f"Review milestone {m.iso_date} is on/after limitation date {out.limitation_date}",
                    )
                )
    return issues


def _add_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 Feb edge case
        return d.replace(year=d.year + n, day=28) + timedelta(days=1)


# ---------------------------------------------------------------------------
# 6. Time narrative
# ---------------------------------------------------------------------------


def validate_time_narrative(
    inp: TimeNarrativeInput, out: TimeNarrativeOutput
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if len(out.entries) != len(inp.entries):
        issues.append(
            _err(
                "time.count_mismatch",
                f"Expected {len(inp.entries)} entries, got {len(out.entries)}.",
            )
        )
    for i, (orig, narr) in enumerate(zip(inp.entries, out.entries, strict=False)):
        if abs(narr.duration_hours - orig.duration_hours) > 1e-6:
            issues.append(
                _err(
                    "time.duration_drift",
                    f"Entry {i}: duration_hours changed from {orig.duration_hours} to {narr.duration_hours}.",
                )
            )
        if not narr.narrative or len(narr.narrative.strip()) < 8:
            issues.append(
                _warn(
                    "time.thin_narrative",
                    f"Entry {i}: narrative looks thin ({narr.narrative!r}).",
                )
            )
    return issues


# ---------------------------------------------------------------------------
# 7. Conflict check
# ---------------------------------------------------------------------------


def validate_conflict_check(out: ConflictCheckOutput) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if out.risk_score < 0 or out.risk_score > 1:
        issues.append(
            _err(
                "conflict.risk_score_range",
                f"risk_score must be in [0, 1]; got {out.risk_score}",
                field="risk_score",
            )
        )
    if out.matches and not out.recommended_next_steps:
        issues.append(
            _warn(
                "conflict.no_recommended_steps",
                "There are matches but no recommended next steps. Add at least one.",
            )
        )
    if not out.explanation or len(out.explanation) < 10:
        issues.append(
            _warn("conflict.no_explanation", "Explanation is missing or too short.")
        )
    return issues
