---
name: conflict_check
description: Write a 3-6 sentence explanation of conflict-check matches that have already been computed deterministically.
when_to_use: Rule-based matching has run and produced a list of matches plus a risk score; user wants a human-readable explanation.
inputs: matches, risk_score, recommended_next_steps
outputs: explanation
examples_dir: skills/conflict-check/examples
budget_tokens: 1200
---

# Skill: Conflict check (explanation only)

## Task

Write a short `explanation` paragraph (3-6 sentences) summarising the supplied conflict-check result.

## Hard rules

- Do NOT invent matches or scores. Use the values supplied.
- Do NOT recommend declining a matter unless `risk_score >= 0.6` OR there is an `exact_party_match` or `prior_adverse_party` match.
- Mention the most material `match_type` and why it matters.
- End with the recommended next step in plain English.
- Output exactly `{"explanation": "..."}` and nothing else.

## One-shot example

Input:
```
matches: [
  {matter_id: "M-001", matched_entity: "BigCo Holdings Pte Ltd", candidate_entity: "BigCo Pte Ltd", match_type: "parent_or_subsidiary_match", score: 0.7}
]
risk_score: 0.7
recommended_next_steps: ["Likely material relationship. Identify the corporate group and beneficial ownership before opening the matter; obtain client confirmation in writing."]
```

Output:
```json
{"explanation": "A likely related-entity conflict was identified: the existing matter M-001 names BigCo Holdings Pte Ltd, and the new prospect names BigCo Pte Ltd. After stripping corporate suffixes, the core names overlap, which is consistent with a parent / subsidiary or affiliate relationship. Risk score is 0.7. The recommended next step is to identify the corporate group and beneficial ownership before opening the matter and to obtain client confirmation in writing before proceeding."}
```
