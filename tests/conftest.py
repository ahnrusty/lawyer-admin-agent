"""Shared pytest fixtures.

The test suite never makes a real LLM call. `FakeLLM` returns canned
responses for both the legacy `complete_json` API and the new
`complete_structured` API.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import BaseModel

from lawyer_admin.llm import LLMClient, LLMResponse, TokenUsage


class FakeLLM(LLMClient):
    """Deterministic stand-in for LLMClient.

    Three response queues:
      - text_responses    : fed to `complete()`
      - json_responses    : fed to `complete_json()` and to `complete_structured()`
      - structured_responses : explicit canned BaseModel instances for `complete_structured()`
    """

    def __init__(
        self,
        text_responses: list[str] | None = None,
        json_responses: list[dict[str, Any]] | None = None,
        structured_responses: list[BaseModel] | None = None,
    ):
        self.settings = type("S", (), {"provider": "fake", "model": "fake-model"})()
        self._cumulative_usage = TokenUsage()
        self._text = list(text_responses or [])
        self._json = list(json_responses or [])
        self._structured = list(structured_responses or [])
        self.calls: list[dict[str, Any]] = []

    @property
    def cumulative_usage(self) -> TokenUsage:
        return self._cumulative_usage

    def complete(
        self, prompt: str, system: str = "", *, max_tokens: int = 2048
    ) -> LLMResponse:
        self.calls.append({"prompt": prompt, "system": system, "kind": "text"})
        if not self._text:
            return LLMResponse(
                text="", usage=TokenUsage(input_tokens=10, output_tokens=10)
            )
        return LLMResponse(
            text=self._text.pop(0), usage=TokenUsage(input_tokens=10, output_tokens=10)
        )

    def complete_json(
        self,
        prompt: str,
        schema_hint: str,
        system: str = "",
        *,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        self.calls.append({"prompt": prompt, "system": system, "kind": "json"})
        if self._json:
            return self._json.pop(0)
        if self._text:
            return json.loads(self._text.pop(0))
        raise RuntimeError("FakeLLM: no canned response left")

    def complete_structured(
        self,
        prompt: str,
        model_class: Any,
        system: str = "",
        *,
        max_tokens: int = 2048,
    ) -> Any:
        self.calls.append(
            {
                "prompt": prompt,
                "system": system,
                "kind": "structured",
                "model": model_class.__name__,
            }
        )
        if self._structured:
            inst = self._structured.pop(0)
            return (
                inst
                if isinstance(inst, model_class)
                else model_class.model_validate(
                    inst.model_dump() if isinstance(inst, BaseModel) else inst
                )
            )
        if self._json:
            return model_class.model_validate(self._json.pop(0))
        if self._text:
            return model_class.model_validate(json.loads(self._text.pop(0)))
        raise RuntimeError("FakeLLM: no canned response left")


@pytest.fixture
def fake_llm() -> Callable[..., FakeLLM]:
    def _factory(
        json_responses: list[dict[str, Any]] | None = None,
        text_responses: list[str] | None = None,
        structured_responses: list[BaseModel] | None = None,
    ) -> FakeLLM:
        return FakeLLM(
            text_responses=text_responses,
            json_responses=json_responses,
            structured_responses=structured_responses,
        )

    return _factory
