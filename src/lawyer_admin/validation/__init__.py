"""Validation layer.

Each capability has a dedicated `validate_*` function. Validators return a list
of `ValidationIssue`s; an empty list means OK. Capability runners loop on the
LLM at most twice: if the first output produces error-severity issues, they
re-prompt the LLM with those issues and accept (or warn loudly on) the second
result. Warnings are surfaced but do not trigger a retry.
"""

from .validators import (
    validate_conflict_check,
    validate_deadline_output,
    validate_demand_letter,
    validate_doc_summary,
    validate_intake,
    validate_nda,
    validate_time_narrative,
)

__all__ = [
    "validate_conflict_check",
    "validate_deadline_output",
    "validate_demand_letter",
    "validate_doc_summary",
    "validate_intake",
    "validate_nda",
    "validate_time_narrative",
]
