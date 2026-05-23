"""Capability 1: Client Intake."""

from __future__ import annotations

from datetime import date

from ..llm import LLMClient
from ..models import CapabilityResult, IntakeInput, IntakeOutput
from ..prompts import load_prompt
from ..validation import validate_intake
from ._common import render_grounding, retrieve_for, run_with_retry, wrap_result


def run(inp: IntakeInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    today = inp.intake_date or date.today()

    snippets = retrieve_for(
        f"matter classification for jurisdiction {inp.jurisdiction.value}: "
        + inp.free_text[:600],
        top_k=4,
    )
    grounding = render_grounding(snippets)

    system = load_prompt("intake").replace("{{jurisdiction}}", inp.jurisdiction.value)
    user_prompt = (
        f"Today is {today.isoformat()}.\n"
        f"Jurisdiction: {inp.jurisdiction.value}.\n\n"
        f"--- CLIENT FREE TEXT ---\n{inp.free_text}\n\n"
        f"--- GROUNDED CONTEXT ---\n{grounding}"
    )

    output, issues, retried = run_with_retry(
        llm,
        user_prompt,
        system,
        IntakeOutput,
        validator=lambda o: validate_intake(inp, o),
    )

    return wrap_result(
        capability="intake",
        output_model=output,
        snippets=snippets,
        issues=issues,
        retried_once=retried,
    )
