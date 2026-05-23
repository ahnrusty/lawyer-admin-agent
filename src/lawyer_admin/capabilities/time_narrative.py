"""Capability 6: Billable Time Narrative."""

from __future__ import annotations

from ..llm import LLMClient
from ..models import CapabilityResult, TimeNarrativeInput, TimeNarrativeOutput
from ..validation import validate_time_narrative
from ._common import run_skill, wrap_result


def run(inp: TimeNarrativeInput, llm: LLMClient | None = None) -> CapabilityResult:
    llm = llm or LLMClient()
    snippets = []  # no retrieval for pure prose rewriting
    structured_input = {
        "voice": inp.voice,
        "entries": [
            {
                "duration_hours": e.duration_hours,
                "matter_reference": e.matter_reference or "",
                "raw_description": e.raw_description,
            }
            for e in inp.entries
        ],
    }
    output, issues, retried, _meta = run_skill(
        skill_name="time_narrative",
        structured_input=structured_input,
        retrieved_snippets=snippets,
        output_class=TimeNarrativeOutput,
        validator=lambda o: validate_time_narrative(inp, o),
        llm=llm,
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
