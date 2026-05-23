"""Model-profile tests."""

from __future__ import annotations

from lawyer_admin.models import get_profile, list_profiles, recommended_capabilities


def test_known_profiles_load() -> None:
    profiles = list_profiles()
    names = {p.name for p in profiles}
    assert "claude-sonnet-4-5" in names
    assert "qwen3:8b" in names
    assert "gemma3:12b" in names


def test_get_profile_known() -> None:
    p = get_profile("qwen3:8b")
    assert p.provider == "ollama"
    assert "intake" in p.recommended_capabilities


def test_get_profile_unknown_falls_back_to_default() -> None:
    p = get_profile("model-that-does-not-exist:99b")
    assert p.name == "unknown"
    assert p.recommended_capabilities  # default still has some


def test_recommended_capabilities_helper() -> None:
    caps = recommended_capabilities("qwen3:8b")
    assert "intake" in caps
    assert "nda" not in caps  # qwen3:8b excluded from drafting in profile
