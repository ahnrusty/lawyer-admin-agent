"""Capability 5: Deadline / Limitation Calculator.

Date math is deterministic. The LLM is only used (optionally) to produce the
explanatory `notes` paragraph. If the LLM is unavailable or fails, the runner
synthesises notes from the YAML row and returns the result anyway.
"""

from __future__ import annotations

import contextlib
import io
import json
from datetime import date, datetime, time, timedelta
from typing import Any

import yaml
from ics import Calendar, Event  # type: ignore[import-untyped]
from pydantic import BaseModel

from ..config import KNOWLEDGE_DIR
from ..llm import LLMClient, LLMError
from ..models import (
    CapabilityResult,
    DeadlineInput,
    DeadlineOutput,
    Jurisdiction,
    ReviewMilestone,
)
from ..retrieval import get_retriever
from ..skills import assemble_prompt
from ..validation import validate_deadline_output
from ._common import render_grounding, wrap_result

_LIMITATION_FILE = KNOWLEDGE_DIR / "limitation_periods.yaml"


class _NotesOnly(BaseModel):
    notes: str


def _load_table() -> dict[str, Any]:
    return yaml.safe_load(_LIMITATION_FILE.read_text(encoding="utf-8"))


def _add_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 Feb edge
        return d.replace(year=d.year + n, day=28) + timedelta(days=1)


def lookup(jurisdiction: Jurisdiction, cause_of_action: str) -> dict[str, Any] | None:
    data = _load_table()
    coa = cause_of_action.strip().lower().replace(" ", "_")
    for row in data.get("periods", []):
        if row["jurisdiction"] == jurisdiction.value and row["cause_of_action"] == coa:
            return row
    return None


def _build_milestones(
    limitation: date, offsets_days: list[int]
) -> list[ReviewMilestone]:
    out: list[ReviewMilestone] = []
    for d in offsets_days:
        target = limitation - timedelta(days=d)
        out.append(
            ReviewMilestone(
                days_before_limitation=d,
                iso_date=target.isoformat(),
                label=f"{d} days to limitation",
            )
        )
    return out


def _build_ics(
    limitation: date,
    cause: str,
    statutory_reference: str,
    milestones: list[ReviewMilestone],
) -> str:
    cal = Calendar()
    main = Event(
        name=f"Limitation date: {cause}",
        begin=datetime.combine(limitation, time(9, 0)),
        end=datetime.combine(limitation, time(10, 0)),
        description=f"Limitation date for {cause} ({statutory_reference}). DO NOT MISS.",
    )
    cal.events.add(main)
    for m in milestones:
        d = date.fromisoformat(m.iso_date)
        ev = Event(
            name=f"REVIEW ({m.days_before_limitation}d to limitation): {cause}",
            begin=datetime.combine(d, time(9, 0)),
            end=datetime.combine(d, time(9, 30)),
            description=(
                f"Internal review checkpoint, {m.days_before_limitation} days before "
                f"limitation date {limitation.isoformat()} for {cause}."
            ),
        )
        cal.events.add(ev)
    buf = io.StringIO()
    buf.writelines(cal.serialize_iter())
    return buf.getvalue()


def run(
    inp: DeadlineInput,
    llm: LLMClient | None = None,
    *,
    use_llm_notes: bool = True,
) -> CapabilityResult:
    table = _load_table()
    review_offsets: list[int] = list(table.get("review_offsets_days", [60, 30, 14, 7]))

    row = lookup(inp.jurisdiction, inp.cause_of_action)
    if row is None:
        return _refusal_result(inp, review_offsets)

    years = row.get("years")
    long_stop_years = row.get("long_stop_years")
    statutory_reference = row.get("statutory_reference", "")

    limitation_date = _add_years(inp.trigger_date, years) if years is not None else None
    long_stop_date = (
        _add_years(inp.trigger_date, long_stop_years) if long_stop_years else None
    )
    milestones = (
        _build_milestones(limitation_date, review_offsets) if limitation_date else []
    )
    ics = (
        _build_ics(
            limitation_date, inp.cause_of_action, statutory_reference, milestones
        )
        if limitation_date
        else None
    )

    snippets = get_retriever().retrieve(
        f"{inp.jurisdiction.value} limitation period {inp.cause_of_action}",
        top_k=2,
        filter={"jurisdiction": inp.jurisdiction.value},
    )

    notes = _build_default_notes(inp, row, limitation_date)
    if use_llm_notes and llm is not None:
        with contextlib.suppress(LLMError, Exception):
            notes = _llm_notes(llm, inp, row, limitation_date, snippets) or notes

    out = DeadlineOutput(
        cause_of_action=inp.cause_of_action,
        jurisdiction=inp.jurisdiction,
        trigger_date=inp.trigger_date,
        limitation_years=years,
        limitation_date=limitation_date,
        long_stop_date=long_stop_date,
        statutory_reference=statutory_reference,
        notes=notes,
        review_milestones=milestones,
        ics_calendar=ics,
    )
    issues = validate_deadline_output(
        inp, out, expected_years=years, expected_long_stop_years=long_stop_years
    )
    return wrap_result(
        capability="deadline_calc",
        output_model=out,
        snippets=snippets,
        issues=issues,
        rendered_markdown=_render_markdown(out),
    )


def _refusal_result(inp: DeadlineInput, review_offsets: list[int]) -> CapabilityResult:
    out = DeadlineOutput(
        cause_of_action=inp.cause_of_action,
        jurisdiction=inp.jurisdiction,
        trigger_date=inp.trigger_date,
        limitation_years=None,
        limitation_date=None,
        long_stop_date=None,
        statutory_reference="",
        notes=(
            "No matching entry was found in the bundled limitation_periods.yaml table for "
            f"jurisdiction={inp.jurisdiction.value} and cause_of_action='{inp.cause_of_action}'. "
            "This MVP refuses to compute a limitation date by guessing. Please supply a supported "
            "(jurisdiction, cause_of_action) combination, or consult locally-qualified counsel."
        ),
        review_milestones=[],
        ics_calendar=None,
    )
    issues = validate_deadline_output(inp, out, expected_years=None)
    return wrap_result(
        capability="deadline_calc",
        output_model=out,
        snippets=[],
        issues=issues,
        rendered_markdown=_render_markdown(out),
    )


def _build_default_notes(
    inp: DeadlineInput, row: dict[str, Any], limitation_date: date | None
) -> str:
    yr = row.get("years")
    sref = row.get("statutory_reference", "")
    notes_field = row.get("notes", "")
    long_stop = row.get("long_stop_years")
    if limitation_date is None:
        return f"No fixed limitation period under {sref}. {notes_field}"
    base = (
        f"Under {sref}, an action for '{inp.cause_of_action}' must be brought within {yr} years "
        f"of the cause of action accruing. With a trigger date of {inp.trigger_date.isoformat()}, "
        f"the limitation date is {limitation_date.isoformat()}."
    )
    if long_stop:
        base += f" A long-stop of {long_stop} years also applies."
    if notes_field:
        base += f" Note: {notes_field}"
    grounds = row.get("extension_grounds") or []
    if grounds:
        base += (
            " Extension grounds (e.g. "
            + ", ".join(grounds)
            + ") may shift the start of the period; obtain legal advice before relying on any extension."
        )
    return base


def _llm_notes(
    llm: LLMClient,
    inp: DeadlineInput,
    row: dict[str, Any],
    limitation_date: date | None,
    snippets: list[Any],
) -> str | None:
    structured_input = {
        "jurisdiction": inp.jurisdiction.value,
        "cause_of_action": inp.cause_of_action,
        "trigger_date": inp.trigger_date.isoformat(),
        "limitation_years": row.get("years"),
        "limitation_date": limitation_date.isoformat() if limitation_date else None,
        "statutory_reference": row.get("statutory_reference"),
        "row_notes": row.get("notes", ""),
    }
    schema = json.dumps(_NotesOnly.model_json_schema(), indent=2)
    prompt = assemble_prompt(
        "deadline_calc",
        structured_input,
        retrieved_context=render_grounding(snippets),
        output_schema_hint=schema,
    )
    parsed = llm.complete_structured(
        prompt.user, _NotesOnly, system=prompt.system, max_tokens=512
    )
    return parsed.notes


def _render_markdown(out: DeadlineOutput) -> str:
    lines = [
        f"# Deadline Schedule — {out.cause_of_action} ({out.jurisdiction.value})",
        "",
        f"- Trigger date: **{out.trigger_date.isoformat()}**",
    ]
    if out.limitation_date:
        lines.append(
            f"- Limitation date: **{out.limitation_date.isoformat()}** (years: {out.limitation_years})"
        )
    else:
        lines.append("- Limitation date: **NOT COMPUTED** (no matching row)")
    if out.long_stop_date:
        lines.append(f"- Long-stop date: **{out.long_stop_date.isoformat()}**")
    lines.append(f"- Statutory reference: {out.statutory_reference}")
    lines.append("")
    lines.append(f"**Notes.** {out.notes}")
    if out.review_milestones:
        lines.append("")
        lines.append("## Internal review milestones")
        for m in out.review_milestones:
            lines.append(f"- {m.iso_date} — {m.label}")
    return "\n".join(lines)


def supported_combinations() -> list[tuple[str, str]]:
    table = _load_table()
    return [(r["jurisdiction"], r["cause_of_action"]) for r in table.get("periods", [])]


__all__ = ["run", "lookup", "supported_combinations", "_add_years"]
