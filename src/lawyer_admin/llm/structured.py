"""Provider-aware structured-output enforcement.

The goal is to make every capability call the LLM with a hard guarantee that
the response is JSON matching a Pydantic schema. This dramatically reduces
the validator's error surface and is essential for small local models that
otherwise add prose around the JSON.

Three backends:
- Anthropic: forced tool use with the schema as the tool's input_schema.
- OpenAI: response_format = {"type": "json_schema", ...}.
- Ollama: pass `format` (the JSON schema) directly. Requires Ollama 0.5+.

For unknown providers we fall back to a strong prompt-only mode with
deterministic JSON-block extraction.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from ..models.profiles import ModelProfile


def _clean_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Strip Pydantic-internal `$defs` / `$ref` plumbing where possible.

    Most providers handle the full schema fine; some Ollama adapters choke on
    nested `$ref`. We leave it in by default and let the provider de-reference.
    """
    return schema


def derive_schema(model_class: type[BaseModel]) -> dict[str, Any]:
    """Return the JSON schema for a Pydantic model, with `additionalProperties: false`."""
    schema = dict(model_class.model_json_schema())
    schema.setdefault("additionalProperties", False)
    return _clean_schema(schema)


def kwargs_for(
    provider: str,
    model_class: type[BaseModel],
    *,
    structured_output_kind: str | None = None,
    profile: ModelProfile | None = None,
) -> dict[str, Any]:
    """Return the provider-specific kwargs to enforce structured output.

    The result is meant to be merged into the provider call site. Callers are
    expected to know which kwargs their backend understands.

    Examples:
      Anthropic: {"tools": [...], "tool_choice": {"type": "tool", "name": "..."}}
      OpenAI:    {"response_format": {"type": "json_schema", ...}}
      Ollama:    {"format": <schema>}
      fallback:  {} (capability falls back to prompt-only JSON instructions)
    """
    schema = derive_schema(model_class)
    name = model_class.__name__
    kind = structured_output_kind or (
        profile.structured_output_kind if profile else "prompt_only"
    )

    if provider == "anthropic" and kind == "tool_use":
        return {
            "tools": [
                {
                    "name": name,
                    "description": f"Emit a structured {name} object.",
                    "input_schema": schema,
                }
            ],
            "tool_choice": {"type": "tool", "name": name},
        }
    if provider == "openai" and kind == "response_format_json_schema":
        return {
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": name,
                    "schema": schema,
                    "strict": True,
                },
            }
        }
    if provider == "ollama" and kind == "ollama_format":
        return {"format": schema}
    # prompt_only fallback: nothing to set on the call; the prompt itself
    # carries the schema-hint instructions.
    return {}


def expected_kind(provider: str) -> str:
    """The default structured-output kind we use for a given provider."""
    if provider == "anthropic":
        return "tool_use"
    if provider == "openai":
        return "response_format_json_schema"
    if provider == "ollama":
        return "ollama_format"
    return "prompt_only"
