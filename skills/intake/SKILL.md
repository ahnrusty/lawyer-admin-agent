---
name: intake
description: Convert a prospective client's free-text description into a structured matter file.
when_to_use: User pastes a raw narrative and wants parties, issue type, urgency, key dates, and next steps extracted.
inputs: free_text, jurisdiction, intake_date
outputs: parties, issue_type, key_dates, claim_value, jurisdiction, urgency, conflicts_to_check, next_steps, summary
examples_dir: skills/intake/examples
budget_tokens: 1500
---

# Skill: Client intake

## Task

Read the user's free text. Extract:
- `parties`: every named person or entity, with a `role` (e.g. "tenant", "landlord", "employer").
- `issue_type`: a concise classification (e.g. "tenancy / deposit recovery (contract)").
- `key_dates`: every date referenced, in ISO format, each with a one-phrase `label`.
- `claim_value`: the disputed amount with currency, or null.
- `urgency`: one of `low | medium | high | urgent`. High if a limitation period is within 90 days based on the dates supplied. Urgent if hearing or statutory deadline is within 14 days.
- `conflicts_to_check`: every entity name that should be run through the firm's conflict database.
- `next_steps`: 2-5 concrete actions, each one referencing one of the agent's seven capabilities where possible.
- `summary`: one or two sentences a busy partner can read.

## Hard rules (enforce literally)

- Never invent parties, dates, or amounts not stated by the user.
- Use the supplied jurisdiction value verbatim.
- If a fact is unclear, leave the field blank rather than guess.

## One-shot example

Input:
```
{
  "free_text": "My landlord refuses to return my deposit. The tenancy ended 3 months ago. The deposit was SGD 4,500. I have all the WhatsApp messages.",
  "jurisdiction": "SG",
  "intake_date": "2026-05-23"
}
```

Output:
```json
{
  "parties": [
    {"name": "client", "role": "tenant"},
    {"name": "landlord", "role": "landlord"}
  ],
  "issue_type": "tenancy / deposit recovery (contract)",
  "key_dates": [
    {"label": "tenancy ended", "iso_date": "2026-02-23"}
  ],
  "claim_value": "SGD 4,500",
  "jurisdiction": "SG",
  "urgency": "medium",
  "conflicts_to_check": ["landlord"],
  "next_steps": [
    "Send a letter of demand for the deposit",
    "Compute SG limitation period for any contract claim",
    "Request photographs and tenancy agreement from client"
  ],
  "summary": "Tenant seeks return of $4,500 deposit; tenancy ended approximately 3 months ago. Contract-based recovery; limitation comfortably open."
}
```
