"""Capability 1: Client Intake."""

from __future__ import annotations

from datetime import date

from ..llm import LLMClient
from ..models import CapabilityResult, IntakeInput, IntakeOutput
from ..validation import validate_intake
from ._common import retrieve_for, run_skill, wrap_result


def run(inp: IntakeInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    today = inp.intake_date or date.today()
    snippets = retrieve_for(
        f"matter classification for jurisdiction {inp.jurisdiction.value}: "
        + inp.free_text[:600],
        top_k=4,
    )
    structured_input = {
        "free_text": inp.free_text,
        "jurisdiction": inp.jurisdiction.value,
        "intake_date": today.isoformat(),
    }
    output, issues, retried, _meta = run_skill(
        skill_name="intake",
        structured_input=structured_input,
        retrieved_snippets=snippets,
        output_class=IntakeOutput,
        validator=lambda o: validate_intake(inp, o),
        llm=llm,
    )
    return wrap_result(
        capability="intake",
        output_model=output,
        snippets=snippets,
        issues=issues,
        retried_once=retried,
    )
