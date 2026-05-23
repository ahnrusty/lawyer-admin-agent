"""Shared helpers for capability runners.

All capabilities follow the same pattern:
1. Build a query from the input parameters.
2. Retrieve top-k snippets, optionally with metadata filter.
3. Render a system prompt that includes the retrieved snippets.
4. Call the LLM and parse JSON.
5. Coerce JSON into the pydantic output model.
6. Run the validator. If errors, retry once with the issues appended to the prompt.
7. Wrap everything in a CapabilityResult.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ..llm import LLMClient
from ..models import CapabilityResult, GroundingSnippet, ValidationIssue
from ..retrieval import Snippet, get_retriever

T = TypeVar("T", bound=BaseModel)


def render_grounding(snippets: list[Snippet]) -> str:
    """Render retrieved snippets into the prompt as a transparent context block."""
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


def llm_json_to_model(
    llm: LLMClient,
    prompt: str,
    system: str,
    schema_class: type[T],
    *,
    max_tokens: int = 2048,
) -> T:
    """Ask the LLM for JSON that fits `schema_class`. Coerce or raise."""
    schema_hint = json.dumps(schema_class.model_json_schema(), indent=2)
    raw = llm.complete_json(prompt, schema_hint, system=system, max_tokens=max_tokens)
    return schema_class.model_validate(raw)


def run_with_retry(
    llm: LLMClient,
    prompt: str,
    system: str,
    schema_class: type[T],
    validator: Callable[[T], list[ValidationIssue]],
    *,
    max_tokens: int = 2048,
) -> tuple[T, list[ValidationIssue], bool]:
    """Run the LLM, validate, and retry once on errors."""
    try:
        out = llm_json_to_model(
            llm, prompt, system, schema_class, max_tokens=max_tokens
        )
    except ValidationError as exc:
        # If even Pydantic coercion failed, retry once with the error.
        retry_prompt = (
            prompt
            + "\n\n[VALIDATION FAILED ON FIRST ATTEMPT — schema mismatch]\n"
            + str(exc)
            + "\n\nReturn corrected JSON."
        )
        out = llm_json_to_model(
            llm, retry_prompt, system, schema_class, max_tokens=max_tokens
        )
        issues = validator(out)
        return out, issues, True
    issues = validator(out)
    errors = [i for i in issues if i.severity == "error"]
    if not errors:
        return out, issues, False
    retry_prompt = (
        prompt
        + "\n\n[YOUR FIRST OUTPUT FAILED VALIDATION]\nFix these specific issues and return corrected JSON:\n"
        + "\n".join(f"- {i.code}: {i.message}" for i in errors)
    )
    try:
        out2 = llm_json_to_model(
            llm, retry_prompt, system, schema_class, max_tokens=max_tokens
        )
        issues2 = validator(out2)
        return out2, issues2, True
    except ValidationError:
        # Surface original failure as a warning rather than crash.
        return out, issues, True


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


def retrieve_for(
    query: str, top_k: int = 5, filter: dict[str, Any] | None = None
) -> list[Snippet]:
    return get_retriever().retrieve(query, top_k=top_k, filter=filter)
