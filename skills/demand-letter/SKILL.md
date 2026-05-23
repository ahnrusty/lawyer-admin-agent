---
name: demand_letter
description: Fill a jurisdiction-specific letter-of-demand template with the supplied case parameters.
when_to_use: User has a creditor and a debtor, an unpaid amount, and wants a formal demand letter.
inputs: sender_name, sender_address, sender_contact, recipient_name, recipient_address, description_of_obligation, amount_owed, currency, deadline, prejudice_basis, jurisdiction, reference_number, facts
outputs: markdown, risk_flags
examples_dir: skills/demand-letter/examples
budget_tokens: 2000
---

# Skill: Letter of demand

## Task

Fill the supplied jurisdiction-specific letter-of-demand template using the user's parameters. Surface 0-3 risk flags (e.g. limitation period close, debt above small-claims threshold).

## Hard rules

- Fill EVERY `{{placeholder}}` from the parameter set. No exceptions.
- The body MUST contain: amount with currency; deadline (long-form date `DD MonthName YYYY`); recipient and sender names and addresses; consequences-of-non-payment paragraph; prejudice basis label.
- Use cautious language ("may", "reserve our right"). Never promise specific litigation outcomes.
- Keep the SG template's mention of statutory demand under the IRDA when amount > $15,000; remove that line for amounts ≤ $15,000 (consumer-debt threshold is lower than business).
- `risk_flags`: 0-3 short bullets. Examples: "limitation period within 60 days based on description", "amount above SG Small Claims Tribunal $30,000 threshold". Empty list if none.

## One-shot example

Parameters:
```
sender_name: Acme Pte. Ltd.
recipient_name: Beta Co. Pte. Ltd.
amount_owed: 12500.00
currency: SGD
deadline: 23 June 2026
prejudice_basis: WITH PREJUDICE
description_of_obligation: Outstanding invoice INV-2026-001
jurisdiction: SG
```

Output:
```json
{
  "markdown": "**Acme Pte. Ltd.**\n... 23 May 2026 ...\n\n**Beta Co. Pte. Ltd.** ...\n\nReference: DEMAND/20260523/01\n\nDear Sir / Madam,\n\n**RE: LETTER OF DEMAND - Outstanding invoice INV-2026-001**\n\n**(WITH PREJUDICE)**\n\n1. We refer to invoice INV-2026-001.\n2. The sum of SGD 12,500.00 remains due and overdue.\n3. We hereby formally demand payment in full by 23 June 2026.\n4. TAKE NOTICE that if payment is not received we reserve our right to commence legal proceedings against you ...",
  "risk_flags": []
}
```
