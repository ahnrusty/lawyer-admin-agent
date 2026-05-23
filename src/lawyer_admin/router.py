"""Skill-aware routing.

Free-text inputs ("draft an NDA between X and Y") get classified into one of
the seven capabilities. Rules-first (regex / keyword) matching covers the
common cases without an LLM call. If no rule fires, we ask the LLM with a
tiny prompt to pick from the menu.

Why this matters: it keeps the front-door cost cheap (most lawyer prompts are
unambiguous), and when the LLM IS invoked, the prompt is < 100 tokens.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .llm import LLMClient

CAPABILITIES = (
    "intake",
    "nda",
    "demand_letter",
    "doc_summary",
    "deadline_calc",
    "time_narrative",
    "conflict_check",
)

# Rule patterns are intentionally simple and human-auditable. A miss falls
# through to LLM classification (which itself is < 100 tokens).
_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "nda",
        re.compile(r"\b(nda|non[-\s]?disclosure|confidentiality\s+agreement)\b", re.I),
    ),
    (
        "demand_letter",
        re.compile(
            r"\b(letter\s+of\s+demand|demand\s+letter|letter\s+before\s+(?:claim|action))\b",
            re.I,
        ),
    ),
    (
        "demand_letter",
        re.compile(
            r"\b(unpaid|outstanding|overdue)\s+(invoice|debt|amount|sum)\b", re.I
        ),
    ),
    (
        "deadline_calc",
        re.compile(
            r"\b(limitation\s+(?:date|period)|when\s+does\s+(?:my\s+)?claim\s+expire|statute\s+of\s+limitations|six[-\s]year\s+limit)\b",
            re.I,
        ),
    ),
    (
        "doc_summary",
        re.compile(
            r"\b(summari[sz]e|review)\s+(?:this|the|a)\s+(?:contract|agreement|document|deal)\b",
            re.I,
        ),
    ),
    (
        "time_narrative",
        re.compile(
            r"\b(time\s+entr|billing\s+narrative|billable\s+entr|expand\s+(?:my\s+)?time)\b",
            re.I,
        ),
    ),
    (
        "conflict_check",
        re.compile(
            r"\b(conflict\s+check|conflict\s+of\s+interest|run\s+(?:a\s+)?conflict)\b",
            re.I,
        ),
    ),
    (
        "intake",
        re.compile(
            r"\b(intake|new\s+(?:matter|client)|prospective\s+client|matter\s+open(?:ing)?)\b",
            re.I,
        ),
    ),
    # Soft heuristics — common phrasings that don't include the keyword.
    (
        "intake",
        re.compile(r"\b(my\s+)?(landlord|employer|partner|neighbour)\s+\w+", re.I),
    ),
    (
        "intake",
        re.compile(
            r"\bhelp\s+me\s+(?:with|understand)\b.*?\b(matter|case|dispute|issue)\b",
            re.I,
        ),
    ),
]


@dataclass(frozen=True)
class RouteDecision:
    capability: str
    via: str  # "rule" | "llm" | "fallback"
    matched_pattern: str | None = None
    confidence: float = 1.0


def route_by_rules(text: str) -> RouteDecision | None:
    """Try regex / keyword rules. Returns None if none fire."""
    for cap, pat in _RULES:
        if pat.search(text):
            return RouteDecision(
                capability=cap, via="rule", matched_pattern=pat.pattern, confidence=0.9
            )
    return None


def route_by_llm(text: str, llm: LLMClient | None = None) -> RouteDecision:
    """Ask the LLM to pick one of the capabilities. < 100-token prompt."""
    if llm is None:
        from .llm import LLMClient as _LLMClient

        llm = _LLMClient()
    options = ", ".join(CAPABILITIES)
    system = (
        "You classify a user request into exactly one capability. "
        f"Reply with only one word from this list: {options}. "
        "No punctuation. No explanation."
    )
    resp = llm.complete(text[:500], system=system, max_tokens=8)
    chosen = (resp.text or "").strip().split()[0].strip(".,;: ").lower()
    if chosen not in CAPABILITIES:
        return RouteDecision(capability="intake", via="fallback", confidence=0.3)
    return RouteDecision(capability=chosen, via="llm", confidence=0.8)


def route(text: str, llm: LLMClient | None = None) -> RouteDecision:
    """Combined: rules first, LLM fallback."""
    decision = route_by_rules(text)
    if decision is not None:
        return decision
    return route_by_llm(text, llm)
