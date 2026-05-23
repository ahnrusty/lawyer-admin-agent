"""Shared helpers for capability runners.

V2 (skills + structured output):

    skill = "nda"
    out, issues, retried, prompt_meta = run_skill(
        skill_name="nda",
        structured_input={...},
        retrieved_snippets=[Snippet(...), ...],
        output_class=NDAOutput,
        validator=validate_nda_partial,
        llm=llm,
    )

The runner:
  1. Assembles the prompt via the skills loader (RULES + SKILL + RETRIEVED + INPUT + SCHEMA).
  2. Calls `llm.complete_structured()` so the response is guaranteed-valid JSON.
  3. Coerces into the supplied Pydantic model.
  4. Runs the supplied validator. On error, retries once with the issues appended.
  5. Returns the parsed model + issues + retry flag + prompt-token estimate.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel

from ..llm import LLMClient
from ..models import CapabilityResult, GroundingSnippet, ValidationIssue
from ..observability import TokenBreakdown
from ..retrieval import Snippet, get_retriever
from ..skills import assemble_prompt, estimate_tokens

T = TypeVar("T", bound=BaseModel)


# ---------------------------------------------------------------------------
# Grounding helpers
# ---------------------------------------------------------------------------


def render_grounding(snippets: list[Snippet]) -> str:
    if not snippets:
        return "No grounded context retrieved."
    parts = []
    for s in snippets:
        body = s.text.strip()
        if len(body) > 1500:
            body = body[:1500].rstrip() + "\n…[truncated]"
        parts.append(f"### Source: `{s.source_path}` — {s.title}\n\n{body}")
    return "\n\n---\n\n".join(parts)


def to_grounding_snippets(snippets: list[Snippet]) -> list[GroundingSnippet]:
    return [
        GroundingSnippet(
            source_path=s.source_path,
            title=s.title,
            snippet=(s.text[:400] + "…") if len(s.text) > 400 else s.text,
            score=s.score,
        )
        for s in snippets
    ]


def retrieve_for(
    query: str, top_k: int = 5, filter: dict[str, Any] | None = None
) -> list[Snippet]:
    return get_retriever().retrieve(query, top_k=top_k, filter=filter)


# ---------------------------------------------------------------------------
# Skill-based runner
# ---------------------------------------------------------------------------


@dataclass
class PromptMeta:
    skill_name: str
    estimated_tokens: int
    breakdown: TokenBreakdown


def _build_prompt_meta(
    skill_name: str,
    system: str,
    user: str,
    retrieved_text: str,
    input_json: str,
    schema_text: str,
) -> PromptMeta:
    rules_tokens = estimate_tokens("# RULES")
    breakdown = TokenBreakdown(
        rules=estimate_tokens(system) - estimate_tokens(skill_name) - rules_tokens,
        skill=estimate_tokens(skill_name),
        retrieved=estimate_tokens(retrieved_text),
        input=estimate_tokens(input_json),
        schema=estimate_tokens(schema_text),
        system_total=estimate_tokens(system),
        user_total=estimate_tokens(user),
        grand_total=estimate_tokens(system) + estimate_tokens(user),
    )
    return PromptMeta(
        skill_name=skill_name,
        estimated_tokens=breakdown.grand_total,
        breakdown=breakdown,
    )


def run_skill(
    *,
    skill_name: str,
    structured_input: dict[str, Any],
    retrieved_snippets: list[Snippet],
    output_class: type[T],
    validator: Callable[[T], list[ValidationIssue]],
    llm: LLMClient,
    max_tokens: int = 2048,
) -> tuple[T, list[ValidationIssue], bool, PromptMeta]:
    """Skills + structured output runner."""
    retrieved_text = render_grounding(retrieved_snippets)
    schema = output_class.model_json_schema()
    schema_text = json.dumps(schema, indent=2)
    prompt = assemble_prompt(
        skill_name,
        structured_input,
        retrieved_context=retrieved_text,
        output_schema_hint=schema_text,
    )
    input_json = json.dumps(structured_input, indent=2, default=str)
    meta = _build_prompt_meta(
        skill_name, prompt.system, prompt.user, retrieved_text, input_json, schema_text
    )

    out = llm.complete_structured(
        prompt.user, output_class, system=prompt.system, max_tokens=max_tokens
    )
    issues = validator(out)
    errors = [i for i in issues if i.severity == "error"]
    if not errors:
        return out, issues, False, meta

    # One retry with the specific errors appended.
    retry_user = (
        prompt.user
        + "\n\n# RETRY\nYour first attempt failed validation. Fix these issues and return corrected JSON:\n"
        + "\n".join(f"- {i.code}: {i.message}" for i in errors)
    )
    out2 = llm.complete_structured(
        retry_user, output_class, system=prompt.system, max_tokens=max_tokens
    )
    issues2 = validator(out2)
    return out2, issues2, True, meta


def wrap_result(
    capability: str,
    output_model: BaseModel,
    snippets: list[Snippet],
    issues: list[ValidationIssue],
    rendered_markdown: str | None = None,
    retried_once: bool = False,
) -> CapabilityResult:
    return CapabilityResult(
        capability=capability,
        output=output_model.model_dump(mode="json"),
        grounding=to_grounding_snippets(snippets),
        validation_issues=issues,
        rendered_markdown=rendered_markdown,
        retried_once=retried_once,
    )
