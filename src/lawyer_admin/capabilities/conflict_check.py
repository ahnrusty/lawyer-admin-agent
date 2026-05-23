"""Capability 7: Conflict Check.

Rules-based matching runs FIRST. The LLM is only used to write a short
explanation of why the recommendation is what it is. The rules layer is
deterministic and works without any LLM at all.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from ..config import KNOWLEDGE_DIR
from ..llm import LLMClient, LLMError
from ..models import (
    CapabilityResult,
    ConflictCheckInput,
    ConflictCheckOutput,
    ConflictMatch,
)
from ..prompts import load_prompt
from ..validation import validate_conflict_check
from ._common import wrap_result

_HEURISTICS_FILE = Path(KNOWLEDGE_DIR) / "conflicts" / "heuristics.yaml"


def _load_heuristics() -> dict:
    return yaml.safe_load(_HEURISTICS_FILE.read_text(encoding="utf-8"))


def _normalise(name: str, h: dict) -> str:
    s = name.lower().strip()
    # punctuation
    for c in h.get("normalise_punctuation", {}).get("remove_chars", []):
        s = s.replace(c, "")
    for old, new in h.get("normalise_punctuation", {}).get("replace_chars", {}).items():
        s = s.replace(old, new)
    # corporate suffixes (longest first)
    for suf in sorted(h.get("strip_suffixes", []), key=len, reverse=True):
        suf = suf.lower()
        if s.endswith(" " + suf) or s.endswith(suf):
            s = s[: -len(suf)].strip()
    # collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _core_name(name: str, h: dict) -> str:
    s = _normalise(name, h)
    for word in h.get("strip_group_words", []):
        s = re.sub(rf"\b{re.escape(word)}\b", "", s).strip()
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _is_significant_token(tok: str, h: dict) -> bool:
    return tok and tok not in set(h.get("stopwords", [])) and len(tok) > 2


def _significant_token_set(s: str, h: dict) -> set[str]:
    return {t for t in re.split(r"\s+", s) if _is_significant_token(t, h)}


def compute_matches(
    inp: ConflictCheckInput,
) -> tuple[list[ConflictMatch], float, list[str]]:
    h = _load_heuristics()
    new_entities = list(inp.new_matter.parties) + list(inp.new_matter.related_entities)
    new_norm = [(e, _normalise(e, h), _core_name(e, h)) for e in new_entities]

    matches: list[ConflictMatch] = []
    types_hit: set[str] = set()

    for matter in inp.existing:
        for old in matter.parties:
            old_norm = _normalise(old, h)
            old_core = _core_name(old, h)
            old_tokens = _significant_token_set(old_core, h)
            for new_e, new_n, new_c in new_norm:
                if not new_n:
                    continue
                # exact
                if old_norm == new_n:
                    matches.append(
                        ConflictMatch(
                            matter_id=matter.matter_id,
                            matched_entity=old,
                            candidate_entity=new_e,
                            match_type="exact_party_match",
                            score=1.0,
                        )
                    )
                    types_hit.add("exact_party_match")
                    continue
                # parent/subsidiary substring on the core name
                if old_core and new_c and (old_core in new_c or new_c in old_core):
                    matches.append(
                        ConflictMatch(
                            matter_id=matter.matter_id,
                            matched_entity=old,
                            candidate_entity=new_e,
                            match_type="parent_or_subsidiary_match",
                            score=0.7,
                        )
                    )
                    types_hit.add("parent_or_subsidiary_match")
                    continue
                # token overlap (Jaccard) above threshold
                new_tokens = _significant_token_set(new_c, h)
                if old_tokens and new_tokens:
                    jaccard = len(old_tokens & new_tokens) / len(
                        old_tokens | new_tokens
                    )
                    if jaccard >= 0.5:
                        matches.append(
                            ConflictMatch(
                                matter_id=matter.matter_id,
                                matched_entity=old,
                                candidate_entity=new_e,
                                match_type="related_entity_alias",
                                score=round(0.4 + jaccard * 0.4, 3),
                            )
                        )
                        types_hit.add("related_entity_alias")
                # alias map hit
                aliases = h.get("known_aliases", {})
                for _alias_key, alias_list in aliases.items():
                    if (
                        old_norm in alias_list
                        and new_n in alias_list
                        and old_norm != new_n
                    ):
                        matches.append(
                            ConflictMatch(
                                matter_id=matter.matter_id,
                                matched_entity=old,
                                candidate_entity=new_e,
                                match_type="related_entity_alias",
                                score=0.6,
                            )
                        )
                        types_hit.add("related_entity_alias")

    # Aggregate risk score is the max of the match scores, with a floor for any hit.
    risk_score = max((m.score for m in matches), default=0.0)
    if matches and risk_score < 0.3:
        risk_score = 0.3

    next_steps = _recommend_steps(types_hit, risk_score)
    return matches, float(risk_score), next_steps


def _recommend_steps(types_hit: set[str], risk_score: float) -> list[str]:
    steps: list[str] = []
    if "exact_party_match" in types_hit:
        steps.append(
            "Treat as PRIMA FACIE conflict. Decline the new matter unless an informed-consent "
            "waiver is obtained from both clients."
        )
        steps.append(
            "Run a more thorough manual review with the supervising partner before responding to the prospect."
        )
    elif "parent_or_subsidiary_match" in types_hit:
        steps.append(
            "Likely material relationship. Identify the corporate group and beneficial ownership "
            "before opening the matter; obtain client confirmation in writing."
        )
        steps.append(
            "Consider whether information barriers are sufficient or whether to decline the matter."
        )
    elif "related_entity_alias" in types_hit:
        steps.append(
            "Possible related-entity hit. Have a fee-earner manually inspect the existing matter "
            "and confirm whether it is closed, in run-off, or active."
        )
    if risk_score >= 0.6 and not steps:
        steps.append("Escalate to the supervising partner before opening the matter.")
    if not steps:
        steps.append(
            "No significant conflict signals detected. Routine intake checks still apply."
        )
    return steps


def run(inp: ConflictCheckInput, llm: LLMClient | None = None) -> CapabilityResult:
    matches, risk_score, next_steps = compute_matches(inp)

    explanation = _default_explanation(matches, risk_score)
    if llm is not None and matches:
        try:
            llm_text = _llm_explanation(llm, matches, risk_score, next_steps)
            if llm_text:
                explanation = llm_text
        except LLMError:
            pass

    out = ConflictCheckOutput(
        risk_score=risk_score,
        matches=matches,
        recommended_next_steps=next_steps,
        explanation=explanation,
    )
    issues = validate_conflict_check(out)
    return wrap_result(
        capability="conflict_check",
        output_model=out,
        snippets=[],
        issues=issues,
        rendered_markdown=_render_markdown(out),
    )


def _default_explanation(matches: list[ConflictMatch], risk_score: float) -> str:
    if not matches:
        return (
            "No conflict signals detected via rule-based matching. Routine KYC and "
            "intake-team review still apply."
        )
    types = sorted({m.match_type for m in matches})
    return (
        f"Detected {len(matches)} potential match(es) with type(s) {types}. "
        f"Aggregate risk score is {risk_score:.2f}. "
        "Recommended next steps are listed above."
    )


def _llm_explanation(
    llm: LLMClient,
    matches: list[ConflictMatch],
    risk_score: float,
    next_steps: list[str],
) -> str | None:
    system = load_prompt("conflict_check")
    matches_payload = [m.model_dump() for m in matches]
    prompt = (
        f"matches: {matches_payload}\n"
        f"risk_score: {risk_score}\n"
        f"recommended_next_steps: {next_steps}\n"
    )
    parsed = llm.complete_json(
        prompt,
        schema_hint='{"explanation": "<3-6 sentences>"}',
        system=system,
        max_tokens=512,
    )
    e = parsed.get("explanation")
    return str(e) if isinstance(e, str) else None


def _render_markdown(out: ConflictCheckOutput) -> str:
    lines = [f"# Conflict check — risk score {out.risk_score:.2f}", ""]
    if out.matches:
        lines.append("## Matches")
        for m in out.matches:
            lines.append(
                f"- `{m.matter_id}` · **{m.match_type}** · `{m.matched_entity}` ↔ `{m.candidate_entity}` · score {m.score:.2f}"
            )
        lines.append("")
    lines.append("## Explanation")
    lines.append("")
    lines.append(out.explanation)
    lines.append("")
    lines.append("## Recommended next steps")
    for s in out.recommended_next_steps:
        lines.append(f"- {s}")
    return "\n".join(lines)


__all__ = ["run", "compute_matches"]
