"""Capability 6: Billable Time Narrative."""

from __future__ import annotations

from ..llm import LLMClient
from ..models import (
    CapabilityResult,
    TimeNarrativeInput,
    TimeNarrativeOutput,
)
from ..prompts import load_prompt
from ..validation import validate_time_narrative
from ._common import run_with_retry, wrap_result


def run(inp: TimeNarrativeInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    # No retrieval needed for this capability — pure prose rewriting on user-supplied content.
    snippets = []  # intentionally empty
    payload_lines = []
    for i, e in enumerate(inp.entries):
        payload_lines.append(
            f"{i}. duration_hours={e.duration_hours} matter_reference={e.matter_reference or ''} "
            f"raw={e.raw_description!r}"
        )
    user_prompt = (
        f"Voice: {inp.voice}\n\n"
        f"--- ENTRIES ---\n"
        + "\n".join(payload_lines)
        + "\n\nReturn a JSON object with `entries`: a list, in the same order, of "
        "{duration_hours, matter_reference, narrative}."
    )

    system = load_prompt("time_narrative")
    output, issues, retried = run_with_retry(
        llm,
        user_prompt,
        system,
        TimeNarrativeOutput,
        validator=lambda o: validate_time_narrative(inp, o),
        max_tokens=2048,
    )

    rendered = _render_markdown(output)
    return wrap_result(
        capability="time_narrative",
        output_model=output,
        snippets=snippets,
        issues=issues,
        rendered_markdown=rendered,
        retried_once=retried,
    )


def _render_markdown(out: TimeNarrativeOutput) -> str:
    lines = ["# Billable time entries", ""]
    for e in out.entries:
        ref = f" [{e.matter_reference}]" if e.matter_reference else ""
        lines.append(f"- **{e.duration_hours:.1f}h**{ref} — {e.narrative}")
    return "\n".join(lines)


__all__ = ["run"]
