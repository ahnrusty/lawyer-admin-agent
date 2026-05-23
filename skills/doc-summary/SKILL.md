---
name: doc_summary
description: Summarise a contract or other legal document. Cite only sections that exist in the source.
when_to_use: User uploads or pastes a contract and wants a one-page structured summary.
inputs: document_text, filename
outputs: parties, governing_law, key_clauses, obligations, termination_triggers, red_flags, questions_for_counterparty, executive_summary
examples_dir: skills/doc-summary/examples
budget_tokens: 2500
---

# Skill: Document summary

## Task

Produce a structured first-read summary of the supplied document.

## Hard rules

- Extract only what is in the document. NEVER claim a clause exists if it is not in the source text. The keyword cross-check validator will catch you.
- `parties`: every named entity in the agreement (capitalised in the text).
- `governing_law`: the named jurisdiction or null. Verbatim.
- `key_clauses`: short title + 2-5 bullets per clause, paraphrasing precisely. Pick the clauses that materially allocate risk: confidentiality, IP, indemnity, limitation of liability, termination, governing law, dispute resolution, payment, fees, warranty.
- `obligations`: who must do what, in plain English.
- `termination_triggers`: explicit grounds for ending the agreement.
- `red_flags`: one-sided clauses, missing caps, automatic renewal traps, undefined defined terms, missing governing law, unusual indemnities.
- `questions_for_counterparty`: 5-10 specific items, each beginning with a question word.
- `executive_summary`: 3-5 sentences for a busy partner.

## One-shot example

Input (extract):
```
SERVICES AGREEMENT
Between Alpha Pte Ltd ("Provider") and Beta Co Ltd ("Client").
1. Confidentiality. 3 years post-term.
2. Termination. 30 days written notice.
3. Indemnity. Provider indemnifies Client against IP infringement.
4. Governing Law. Singapore.
```

Output:
```json
{
  "parties": ["Alpha Pte Ltd", "Beta Co Ltd"],
  "governing_law": "Singapore",
  "key_clauses": [
    {"title": "Confidentiality", "bullets": ["Survives 3 years post-term."]},
    {"title": "Termination", "bullets": ["Either party may terminate on 30 days written notice."]},
    {"title": "Indemnity", "bullets": ["Provider indemnifies Client for third-party IP claims (unmodified deliverables only)."]}
  ],
  "obligations": ["Provider delivers services per Schedule A.", "Client pays per agreed schedule."],
  "termination_triggers": ["30 days written notice"],
  "red_flags": ["No cap on Provider's IP indemnity stated.", "No mutual confidentiality (one-way only stated)."],
  "questions_for_counterparty": [
    "What is the cap on the IP indemnity?",
    "Is Client's confidential information protected reciprocally?",
    "How is 'material breach' defined for cause-based termination?"
  ],
  "executive_summary": "Standard SG-law services agreement. Termination on 30 days notice, 3-year tail confidentiality, Provider IP indemnity uncapped, no liability cap stated. Negotiate caps and reciprocal confidentiality before signing."
}
```
