"""Loader for model profiles from `profiles.yaml`."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

_PROFILES_FILE = Path(__file__).resolve().parent / "profiles.yaml"


@dataclass(frozen=True)
class ModelProfile:
    name: str
    provider: str
    context_window: int
    supports_structured_output: bool
    structured_output_kind: str
    recommended_capabilities: list[str] = field(default_factory=list)
    notes: str = ""


@lru_cache(maxsize=1)
def _load() -> tuple[dict[str, ModelProfile], ModelProfile]:
    raw = yaml.safe_load(_PROFILES_FILE.read_text(encoding="utf-8"))
    profiles: dict[str, ModelProfile] = {}
    for entry in raw.get("profiles", []):
        p = ModelProfile(
            name=str(entry["name"]),
            provider=str(entry["provider"]),
            context_window=int(entry["context_window"]),
            supports_structured_output=bool(
                entry.get("supports_structured_output", False)
            ),
            structured_output_kind=str(
                entry.get("structured_output_kind", "prompt_only")
            ),
            recommended_capabilities=list(entry.get("recommended_capabilities", [])),
            notes=str(entry.get("notes", "")),
        )
        profiles[p.name] = p
    default_raw = raw.get("default_profile", {})
    default = ModelProfile(
        name=str(default_raw.get("name", "unknown")),
        provider=str(default_raw.get("provider", "ollama")),
        context_window=int(default_raw.get("context_window", 8192)),
        supports_structured_output=bool(
            default_raw.get("supports_structured_output", False)
        ),
        structured_output_kind=str(
            default_raw.get("structured_output_kind", "prompt_only")
        ),
        recommended_capabilities=list(default_raw.get("recommended_capabilities", [])),
        notes=str(default_raw.get("notes", "")),
    )
    return profiles, default


def get_profile(model_name: str) -> ModelProfile:
    """Return the profile for `model_name`, falling back to default for unknowns."""
    profiles, default = _load()
    return profiles.get(model_name, default)


def list_profiles() -> list[ModelProfile]:
    profiles, _ = _load()
    return list(profiles.values())


def recommended_capabilities(model_name: str) -> list[str]:
    return list(get_profile(model_name).recommended_capabilities)
