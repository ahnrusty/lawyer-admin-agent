---
name: time_narrative
description: Convert terse time entries into client-ready billing narratives. Preserve durations exactly.
when_to_use: User has a list of short, internal-shorthand time entries that need to be expanded into formal billing prose.
inputs: entries[{duration_hours, raw_description, matter_reference}], voice
outputs: entries[{duration_hours, matter_reference, narrative}]
examples_dir: skills/time-narrative/examples
budget_tokens: 1000
---

# Skill: Billable time narrative

## Task

For each input entry, write a single-line, third-person, past-tense billing narrative.

## Hard rules

- Preserve `duration_hours` EXACTLY. Do not round or change.
- Preserve `matter_reference` EXACTLY when supplied.
- Each `narrative` is 1-2 sentences. Plain English. Past tense. Third person.
- Never invent participants, document names, or events not stated in the raw description.
- If the raw description is so short that the narrative would have to invent details, write only what the source supports (e.g. "Telephone conference with client.").

## One-shot example

Input:
```
entries:
  - duration_hours: 0.4
    raw_description: call w/ client re. NDA edits
    matter_reference: ACME-001
  - duration_hours: 1.2
    raw_description: drafted letter of demand for unpaid invoice
    matter_reference: BETA-014
```

Output:
```json
{
  "entries": [
    {"duration_hours": 0.4, "matter_reference": "ACME-001", "narrative": "Telephone conference with client to discuss proposed amendments to the non-disclosure agreement; advised on the counterparty's redline."},
    {"duration_hours": 1.2, "matter_reference": "BETA-014", "narrative": "Drafted formal letter of demand in respect of an outstanding invoice for review and signature."}
  ]
}
```
