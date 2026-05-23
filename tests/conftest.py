"""Shared pytest fixtures.

The test suite never makes a real LLM call. Instead, fixtures provide a
`FakeLLM` whose `complete` and `complete_json` return canned responses that
match the per-test scenario. This lets CI run without API keys and without
sentence-transformers having to download models.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pytest

from lawyer_admin.llm import LLMClient, LLMResponse, TokenUsage


class FakeLLM(LLMClient):
    """Deterministic LLM stand-in. Set `responses` (list[str]) or `json_responses`."""

    def __init__(
        self,
        text_responses: list[str] | None = None,
        json_responses: list[dict[str, Any]] | None = None,
    ):
        # Bypass real LLMClient __init__: we don't need provider config.
        self.settings = type("S", (), {"provider": "fake", "model": "fake-model"})()
        self._cumulative_usage = TokenUsage()
        self._text = list(text_responses or [])
        self._json = list(json_responses or [])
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


@pytest.fixture
def fake_llm() -> Callable[..., FakeLLM]:
    def _factory(
        json_responses: list[dict[str, Any]] | None = None,
        text_responses: list[str] | None = None,
    ) -> FakeLLM:
        return FakeLLM(text_responses=text_responses, json_responses=json_responses)

    return _factory
