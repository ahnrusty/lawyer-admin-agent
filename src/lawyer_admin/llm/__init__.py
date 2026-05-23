"""Unified LLM client wrapper.

Supports three backends behind a single `complete(messages, system=...)` API:
- Anthropic (Claude)
- OpenAI (GPT)
- Ollama (local, OpenAI-compatible HTTP endpoint)

Tests can monkey-patch `LLMClient.complete` to return canned strings without
hitting any network.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import Settings, load_settings
from .structured import expected_kind, kwargs_for

log = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class LLMResponse:
    text: str
    usage: TokenUsage = field(default_factory=TokenUsage)
    raw: Any = None


class LLMError(RuntimeError):
    pass


class LLMClient:
    """Provider-agnostic chat completion client.

    Public surface:
      - `complete(prompt: str, system: str = "", *, max_tokens: int = 2048) -> LLMResponse`
      - `complete_json(prompt, schema_hint, system="", *, max_tokens=2048) -> dict`
    """

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or load_settings()
        self._cumulative_usage = TokenUsage()

    @property
    def cumulative_usage(self) -> TokenUsage:
        return self._cumulative_usage

    def complete(
        self, prompt: str, system: str = "", *, max_tokens: int = 2048
    ) -> LLMResponse:
        """Synchronous completion. Returns plain text."""
        provider = self.settings.provider
        if provider == "anthropic":
            resp = self._call_anthropic(prompt, system, max_tokens)
        elif provider == "openai":
            resp = self._call_openai(prompt, system, max_tokens)
        elif provider == "ollama":
            resp = self._call_ollama(prompt, system, max_tokens)
        else:
            raise LLMError(f"Unknown provider: {provider}")
        self._cumulative_usage = TokenUsage(
            input_tokens=self._cumulative_usage.input_tokens + resp.usage.input_tokens,
            output_tokens=self._cumulative_usage.output_tokens
            + resp.usage.output_tokens,
        )
        return resp

    def complete_json(
        self,
        prompt: str,
        schema_hint: str,
        system: str = "",
        *,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        """Ask the model to return JSON matching the schema hint, then parse it.

        Falls back to extracting the largest JSON object from the response if the
        model wraps it in prose.
        """
        full_system = (
            (system + "\n\n" if system else "")
            + "Output ONLY a single JSON object that matches the following schema. "
            + "Do not include any commentary, code fences, or markdown. The first "
            + "and last characters of your output must be `{` and `}`.\n\n"
            + "SCHEMA:\n"
            + schema_hint
        )
        resp = self.complete(prompt, system=full_system, max_tokens=max_tokens)
        return _extract_json_object(resp.text)

    def complete_structured(
        self,
        prompt: str,
        model_class: Any,
        system: str = "",
        *,
        max_tokens: int = 2048,
    ) -> Any:
        """Provider-aware structured output. Returns a parsed Pydantic instance.

        Uses tool-use (Anthropic), response_format_json_schema (OpenAI), or
        Ollama's `format` parameter when available. Falls back to prompt-only
        JSON for unknown providers.
        """
        provider = self.settings.provider
        kind = expected_kind(provider)
        kw = kwargs_for(provider, model_class, structured_output_kind=kind)
        if provider == "anthropic" and "tools" in kw:
            return self._call_anthropic_structured(
                prompt, system, max_tokens, model_class, kw
            )
        if provider == "openai" and "response_format" in kw:
            return self._call_openai_structured(
                prompt, system, max_tokens, model_class, kw
            )
        if provider == "ollama" and "format" in kw:
            return self._call_ollama_structured(
                prompt, system, max_tokens, model_class, kw
            )
        # Fallback: prompt-only JSON.
        schema_hint = json.dumps(model_class.model_json_schema(), indent=2)
        raw = self.complete_json(
            prompt, schema_hint, system=system, max_tokens=max_tokens
        )
        return model_class.model_validate(raw)

    def _call_anthropic_structured(
        self,
        prompt: str,
        system: str,
        max_tokens: int,
        model_class: Any,
        kw: dict[str, Any],
    ) -> Any:
        try:
            from anthropic import Anthropic  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise LLMError("anthropic SDK not installed") from exc
        if not self.settings.anthropic_api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        client = Anthropic(api_key=self.settings.anthropic_api_key)
        msg = client.messages.create(
            model=self.settings.model,
            max_tokens=max_tokens,
            system=system or None,
            messages=[{"role": "user", "content": prompt}],
            **kw,
        )
        # Extract the tool_use block.
        for block in msg.content:
            if getattr(block, "type", None) == "tool_use":
                self._cumulative_usage = TokenUsage(
                    input_tokens=self._cumulative_usage.input_tokens
                    + getattr(msg.usage, "input_tokens", 0),
                    output_tokens=self._cumulative_usage.output_tokens
                    + getattr(msg.usage, "output_tokens", 0),
                )
                return model_class.model_validate(block.input)
        raise LLMError("Anthropic structured-output: no tool_use block in response.")

    def _call_openai_structured(
        self,
        prompt: str,
        system: str,
        max_tokens: int,
        model_class: Any,
        kw: dict[str, Any],
    ) -> Any:
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise LLMError("openai SDK not installed") from exc
        if not self.settings.openai_api_key:
            raise LLMError("OPENAI_API_KEY is not set")
        client = OpenAI(api_key=self.settings.openai_api_key)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = client.chat.completions.create(
            model=self.settings.model,
            messages=messages,
            max_tokens=max_tokens,
            **kw,
        )
        text = resp.choices[0].message.content or ""
        usage = TokenUsage(
            input_tokens=getattr(resp.usage, "prompt_tokens", 0),
            output_tokens=getattr(resp.usage, "completion_tokens", 0),
        )
        self._cumulative_usage = TokenUsage(
            input_tokens=self._cumulative_usage.input_tokens + usage.input_tokens,
            output_tokens=self._cumulative_usage.output_tokens + usage.output_tokens,
        )
        return model_class.model_validate(json.loads(text))

    def _call_ollama_structured(
        self,
        prompt: str,
        system: str,
        max_tokens: int,
        model_class: Any,
        kw: dict[str, Any],
    ) -> Any:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "stream": False,
            "options": {"num_predict": max_tokens},
            **kw,
        }
        try:
            r = httpx.post(url, json=payload, timeout=300.0)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama structured request failed: {exc}") from exc
        data = r.json()
        text = data.get("message", {}).get("content", "")
        usage = TokenUsage(
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
        )
        self._cumulative_usage = TokenUsage(
            input_tokens=self._cumulative_usage.input_tokens + usage.input_tokens,
            output_tokens=self._cumulative_usage.output_tokens + usage.output_tokens,
        )
        try:
            return model_class.model_validate(json.loads(text))
        except json.JSONDecodeError:
            # Older Ollama versions or quirky models occasionally still wrap output;
            # fall back to extraction.
            return model_class.model_validate(_extract_json_object(text))

    def _call_anthropic(self, prompt: str, system: str, max_tokens: int) -> LLMResponse:
        try:
            from anthropic import Anthropic  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise LLMError("anthropic SDK not installed") from exc
        if not self.settings.anthropic_api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set")
        client = Anthropic(api_key=self.settings.anthropic_api_key)
        msg = client.messages.create(
            model=self.settings.model,
            max_tokens=max_tokens,
            system=system or None,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(getattr(b, "text", "") for b in msg.content)
        usage = TokenUsage(
            input_tokens=getattr(msg.usage, "input_tokens", 0),
            output_tokens=getattr(msg.usage, "output_tokens", 0),
        )
        return LLMResponse(text=text, usage=usage, raw=msg)

    def _call_openai(self, prompt: str, system: str, max_tokens: int) -> LLMResponse:
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise LLMError("openai SDK not installed") from exc
        if not self.settings.openai_api_key:
            raise LLMError("OPENAI_API_KEY is not set")
        client = OpenAI(api_key=self.settings.openai_api_key)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = client.chat.completions.create(
            model=self.settings.model,
            messages=messages,
            max_tokens=max_tokens,
        )
        text = resp.choices[0].message.content or ""
        usage = TokenUsage(
            input_tokens=getattr(resp.usage, "prompt_tokens", 0),
            output_tokens=getattr(resp.usage, "completion_tokens", 0),
        )
        return LLMResponse(text=text, usage=usage, raw=resp)

    def _call_ollama(self, prompt: str, system: str, max_tokens: int) -> LLMResponse:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.settings.model,
            "messages": messages,
            "stream": False,
            "options": {"num_predict": max_tokens},
        }
        try:
            r = httpx.post(url, json=payload, timeout=300.0)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc
        data = r.json()
        text = data.get("message", {}).get("content", "")
        usage = TokenUsage(
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
        )
        return LLMResponse(text=text, usage=usage, raw=data)


def _extract_json_object(text: str) -> dict[str, Any]:
    """Try several strategies to recover a JSON object from `text`."""
    text = text.strip()
    if text.startswith("```"):
        # Strip leading code fence
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Look for the first balanced `{...}` block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise LLMError(
                f"Failed to parse JSON from model output: {exc}\n\n--- raw output ---\n{text}"
            ) from exc
    raise LLMError(f"No JSON object found in model output:\n{text}")


# Token cost estimation (rough; for the UI footer only — not billing-grade).
# US$ per 1K tokens (mid-tier average). Update as needed.
_COST_TABLE: dict[str, tuple[float, float]] = {
    # provider:model -> (input_per_1k, output_per_1k)
    "anthropic:claude-sonnet-4-5": (0.003, 0.015),
    "anthropic:claude-3-5-sonnet": (0.003, 0.015),
    "anthropic:claude-haiku-4-5": (0.0008, 0.004),
    "openai:gpt-4o-mini": (0.00015, 0.0006),
    "openai:gpt-4o": (0.0025, 0.01),
    "ollama:gemma3:12b": (0.0, 0.0),
    "ollama:qwen3:8b": (0.0, 0.0),
}


def estimate_cost_usd(provider: str, model: str, usage: TokenUsage) -> float:
    """Return a rough USD cost estimate for the given usage. Local models cost 0."""
    key = f"{provider}:{model}"
    rate_in, rate_out = _COST_TABLE.get(key, (0.003, 0.015))  # conservative default
    return (usage.input_tokens / 1000.0) * rate_in + (
        usage.output_tokens / 1000.0
    ) * rate_out


# Make environment introspectable in __main__ debug runs without leaking keys.
def describe_environment() -> str:  # pragma: no cover
    s = load_settings()
    has_anthropic = bool(s.anthropic_api_key)
    has_openai = bool(s.openai_api_key)
    return (
        f"provider={s.provider} model={s.model} "
        f"anthropic_key_set={has_anthropic} openai_key_set={has_openai} "
        f"ollama={s.ollama_base_url}"
    )


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    print(describe_environment())
