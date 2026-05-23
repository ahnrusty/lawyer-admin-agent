---
name: deadline_calc
description: Write a 2-4 sentence explanation of a limitation deadline that has already been computed in Python.
when_to_use: System has computed a limitation date deterministically and needs a human-readable notes paragraph.
inputs: jurisdiction, cause_of_action, trigger_date, limitation_years, limitation_date, statutory_reference, row_notes
outputs: notes
examples_dir: skills/deadline-calc/examples
budget_tokens: 800
---

# Skill: Deadline calculator (notes only)

## Task

Most of this capability is pure Python. Your only job is to write a 2-4 sentence `notes` paragraph that:

- Names the statute (use the supplied `statutory_reference` verbatim).
- Names the cause of action and the trigger date.
- States that the date is `trigger_date + N years` arithmetic and that extension grounds (fraud / concealment / mistake / disability / knowledge date) may apply but require legal advice.

## Hard rules

- DO NOT compute or recompute the date. Use the values supplied to you.
- DO NOT invent a statutory reference. Use the one supplied.
- Output exactly `{"notes": "..."}` and nothing else.

## One-shot example

Input:
```
jurisdiction: SG
cause_of_action: contract
trigger_date: 2024-03-15
limitation_years: 6
limitation_date: 2030-03-15
statutory_reference: Limitation Act 1959 (SG) s 6(1)(a)
```

Output:
```json
{"notes": "Under Limitation Act 1959 (SG) s 6(1)(a), an action founded on contract must be brought within 6 years of the cause of action accruing. With a trigger date of 2024-03-15, the limitation date is 2030-03-15. Extension grounds (fraud, concealment, mistake, disability) may shift the start of the period but require legal advice before being relied on."}
```
