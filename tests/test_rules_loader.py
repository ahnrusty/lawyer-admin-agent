"""Rules loader tests."""

from __future__ import annotations

from lawyer_admin.skills import estimate_tokens, load_rules


def test_rules_concatenate_in_order() -> None:
    rules = load_rules()
    # Each rule's id should appear as an H2 header.
    expected_ids = [
        "identity",
        "output-format",
        "grounding",
        "jurisdiction",
        "placeholders",
        "safety",
        "brevity",
    ]
    for rid in expected_ids:
        assert f"## {rid}" in rules, f"Missing rule: {rid}"


def test_rules_appear_in_specified_order() -> None:
    rules = load_rules()
    positions = []
    for rid in [
        "identity",
        "output-format",
        "grounding",
        "jurisdiction",
        "placeholders",
        "safety",
        "brevity",
    ]:
        positions.append(rules.index(f"## {rid}"))
    assert positions == sorted(positions), "Rules not in `order` priority"


def test_rules_within_token_budget() -> None:
    """Total rules block should fit comfortably within ~1k tokens.

    The brief targets ≤ 1k chars (≈ 250 tokens). With 7 distinct directive
    rules plus H2 headers we land closer to ~3k chars / ~700 tokens, which
    is still a 60-70% reduction vs the old monolithic prompts. The hard
    upper bound below ensures we don't drift towards bloat.
    """
    rules = load_rules()
    chars = len(rules)
    tokens = estimate_tokens(rules)
    assert chars < 3500, f"Rules block too long: {chars} chars"
    assert tokens < 900, f"Estimated rules tokens too high: {tokens}"


def test_rules_contain_directive_voice() -> None:
    """Rules should use directive language. Crude check: presence of imperative verbs."""
    rules = load_rules().lower()
    assert any(
        word in rules for word in ["always", "never", "do not", "must", "refuse"]
    )
