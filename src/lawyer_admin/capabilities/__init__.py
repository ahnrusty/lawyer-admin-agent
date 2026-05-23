"""User-facing capabilities. Each module exposes a `run` function."""

from . import (
    conflict_check,
    deadline_calc,
    demand_letter,
    doc_summary,
    intake,
    nda,
    time_narrative,
)

__all__ = [
    "conflict_check",
    "deadline_calc",
    "demand_letter",
    "doc_summary",
    "intake",
    "nda",
    "time_narrative",
]
