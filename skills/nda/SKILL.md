---
name: nda
description: Fill an NDA template with the user's parameters. The template is supplied pre-expanded.
when_to_use: User asks for a non-disclosure agreement (one-way or mutual) for a defined purpose.
inputs: nda_type, disclosing_party, receiving_party, purpose, duration_years, jurisdiction, effective_date
outputs: markdown, redline_summary, customisations
examples_dir: skills/nda/examples
budget_tokens: 3000
---

# Skill: NDA generator

## Task

The runtime supplies a fully-expanded NDA template (clauses + governing-law block already inlined) plus the user's parameters. Replace every `{{placeholder}}` in the template with the matching parameter value, leave clause bodies untouched, and emit the filled NDA as Markdown.

## Hard rules (enforce literally)

- Replace EVERY `{{placeholder}}` with the corresponding parameter value. No exceptions.
- Do NOT remove, paraphrase, or shorten any clause body.
- Do NOT add new substantive clauses. The user did not ask for them.
- Use ISO dates (YYYY-MM-DD) for every date placeholder unless the placeholder appears next to "the date first written above" wording, in which case use the long form `DD MonthName YYYY`.
- `redline_summary`: 4-8 plain-English bullets describing what was customised (term length, parties, governing law, etc.). Each bullet ≤ 20 words.
- `customisations`: list the specific input fields you populated (e.g. `["term_years=3", "jurisdiction=SG"]`).

## One-shot example

Input parameters:
```
disclosing_party_name: Acme Pte. Ltd.
receiving_party_name: Beta Co. Pte. Ltd.
purpose: Discussing a potential commercial partnership
term_years: 3
governing_law: SG
effective_date: 2026-05-23
```

Output:
```json
{
  "markdown": "# MUTUAL NON-DISCLOSURE AGREEMENT\n\nThis Mutual Non-Disclosure Agreement is entered into on **23 May 2026**\n\n**BETWEEN:**\n1. **Acme Pte. Ltd.** ... 2. **Beta Co. Pte. Ltd.** ...\n\n[clause bodies copied verbatim from template]\n\n... continues for the duration of three years ...",
  "redline_summary": [
    "Set the term to 3 years.",
    "Singapore governing law and Singapore courts jurisdiction applied.",
    "Mutual structure: both parties owe and are owed confidentiality.",
    "Effective date set to 23 May 2026."
  ],
  "customisations": ["term_years=3", "jurisdiction=SG", "effective_date=2026-05-23"]
}
```
