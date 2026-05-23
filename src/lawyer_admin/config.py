"""Configuration: environment, model selection, paths.

Environment is loaded from a `.env` file (if present) and from the OS environment.
Provider selection precedence:
1. LLM_PROVIDER env var (`anthropic`, `openai`, or `ollama`).
2. ANTHROPIC_API_KEY → anthropic.
3. OPENAI_API_KEY → openai.
4. fallback: ollama (if reachable on localhost:11434).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PACKAGE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = PACKAGE_DIR / "knowledge"
PROMPTS_DIR = PACKAGE_DIR / "prompts"

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Runtime settings for the application."""

    provider: str
    model: str
    anthropic_api_key: str | None
    openai_api_key: str | None
    ollama_base_url: str
    log_level: str
    chroma_persist_dir: Path
    embedding_model_name: str

    @property
    def is_local_only(self) -> bool:
        return self.provider == "ollama"


def _detect_provider() -> str:
    """Pick a provider in priority order."""
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit in {"anthropic", "openai", "ollama"}:
        return explicit
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return "ollama"


def _default_model_for(provider: str) -> str:
    if provider == "anthropic":
        return os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
    if provider == "openai":
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return os.getenv("OLLAMA_MODEL", "gemma3:12b")


def load_settings(local_override: bool = False) -> Settings:
    """Build a Settings object from the current environment.

    Args:
        local_override: if True, force the Ollama provider (used by `--local` CLI flag).
    """
    provider = "ollama" if local_override else _detect_provider()
    model = _default_model_for(provider)
    return Settings(
        provider=provider,
        model=model,
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        chroma_persist_dir=KNOWLEDGE_DIR / ".chroma",
        embedding_model_name=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
    )
