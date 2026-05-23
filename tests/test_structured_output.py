"""Provider-aware structured-output kwarg generation."""

from __future__ import annotations

from lawyer_admin.llm.structured import derive_schema, expected_kind, kwargs_for
from lawyer_admin.models import IntakeOutput


def test_anthropic_kwargs_use_tool_choice() -> None:
    kw = kwargs_for("anthropic", IntakeOutput, structured_output_kind="tool_use")
    assert "tools" in kw
    assert "tool_choice" in kw
    assert kw["tool_choice"]["name"] == "IntakeOutput"
    assert (
        kw["tools"][0]["input_schema"]["type"] in {"object", None}
        or "properties" in kw["tools"][0]["input_schema"]
    )


def test_openai_kwargs_use_response_format_json_schema() -> None:
    kw = kwargs_for(
        "openai", IntakeOutput, structured_output_kind="response_format_json_schema"
    )
    assert kw["response_format"]["type"] == "json_schema"
    js = kw["response_format"]["json_schema"]
    assert js["name"] == "IntakeOutput"
    assert js["strict"] is True


def test_ollama_kwargs_use_format_schema() -> None:
    kw = kwargs_for("ollama", IntakeOutput, structured_output_kind="ollama_format")
    assert "format" in kw
    assert (
        "properties" in kw["format"]
        or "$ref" in kw["format"]
        or "$defs" in kw["format"]
    )


def test_unknown_provider_returns_empty_kwargs() -> None:
    kw = kwargs_for("nonexistent", IntakeOutput, structured_output_kind="prompt_only")
    assert kw == {}


def test_expected_kind_dispatch() -> None:
    assert expected_kind("anthropic") == "tool_use"
    assert expected_kind("openai") == "response_format_json_schema"
    assert expected_kind("ollama") == "ollama_format"
    assert expected_kind("totally-unknown") == "prompt_only"


def test_derive_schema_sets_additional_properties_false() -> None:
    schema = derive_schema(IntakeOutput)
    assert schema.get("additionalProperties") is False
