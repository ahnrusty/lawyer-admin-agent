"""Lightweight token instrumentation.

We use `tiktoken` for cloud-model estimation when it's available, and a
`len(text) // 4` heuristic everywhere else. The numbers are *estimates* —
they're for the UI footer and the benchmark report, not for billing.

Public:
- `count_tokens(text, model_hint) -> int`
- `RunLog` dataclass capturing per-run breakdown.
- `log_run(...)` writes a JSONL line to LAWYER_ADMIN_RUN_LOG (env-controlled).
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


def _heuristic(text: str) -> int:
    return max(1, len(text) // 4)


def count_tokens(text: str, model_hint: str | None = None) -> int:
    """Best-effort token count.

    Tries tiktoken for OpenAI/Anthropic-style models when present. Falls back
    to chars/4 for everything else (including Ollama).
    """
    if not text:
        return 0
    try:  # pragma: no cover — tiktoken is optional
        import tiktoken  # type: ignore[import-not-found]

        encoder_name = "cl100k_base"
        if model_hint and "gpt-4o" in model_hint:
            try:
                enc = tiktoken.encoding_for_model("gpt-4o")
            except KeyError:
                enc = tiktoken.get_encoding(encoder_name)
        else:
            enc = tiktoken.get_encoding(encoder_name)
        return len(enc.encode(text))
    except Exception:
        return _heuristic(text)


@dataclass
class TokenBreakdown:
    rules: int = 0
    skill: int = 0
    retrieved: int = 0
    input: int = 0
    schema: int = 0
    system_total: int = 0
    user_total: int = 0
    completion_estimated: int = 0
    grand_total: int = 0


@dataclass
class RunLog:
    capability: str
    model: str
    provider: str
    timestamp: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )
    tokens: TokenBreakdown = field(default_factory=TokenBreakdown)
    retrieval_snippets_used: int = 0
    validators_triggered: int = 0
    retried_once: bool = False
    duration_ms: int = 0
    success: bool = True
    notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


def log_run(entry: RunLog) -> None:
    """Append a JSON line to the run log path (default: skipped)."""
    path = os.getenv("LAWYER_ADMIN_RUN_LOG", "")
    if not path:
        return
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry.to_dict()) + "\n")
    except Exception as exc:  # pragma: no cover
        log.debug("Failed to write run log to %s: %s", path, exc)
