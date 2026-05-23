# 10-minute Live Demo Script

Designed to be run in front of a skeptic. Total time: ~10 minutes. Each capability gets ~1 minute. The order builds from cheapest (deterministic) to most impressive (free-text intake).

## Setup (do this before the demo, ~30 seconds)

```bash
cd lawyer-admin-agent
uv sync                              # or pip install -r requirements.txt
cp .env.example .env                 # add ANTHROPIC_API_KEY (or OPENAI_API_KEY)
bash scripts/demo.sh                 # opens http://localhost:8501
```

If the skeptic is paranoid about cloud LLMs, install Ollama first and toggle "Use local Ollama" in the sidebar:

```bash
brew install ollama                  # or curl https://ollama.com/install.sh | sh
ollama pull gemma3:12b
ollama serve &
```

The Streamlit sidebar shows the active provider and model so you can verify before each segment.

---

## 1. The pitch (30 seconds)

> "Most lawyer admin work is structured drafting, summarisation, and deadline math. Let me show you seven of those tasks running on this laptop, fully self-contained, with everything traceable to a bundled source. We'll go fastest task first. Total time: about ten minutes."

Open the **About / sources** panel from the sidebar. Show the user the contents of the bundled knowledge base — 8 statute snippets, 35 clauses, 9 templates, plus the deterministic limitation table and the conflict heuristics file.

> "Everything you're about to see cites one of these. Nothing the agent says comes from the LLM's general training."

---

## 2. Deadline / limitation calculator (1 min) — **deterministic, no LLM**

Sidebar → **Deadline calculator**. Inputs:
- Cause of action: `contract`
- Jurisdiction: `SG`
- Trigger date: `2024-03-15`
- ☑️ Skip LLM (deterministic-only)

Click **Compute**. Show:
- Limitation date: **2030-03-15**.
- Statutory reference: *Limitation Act 1959 (SG) s 6(1)(a)*.
- Review milestones at 60 / 30 / 14 / 7 days before.
- Download the `.ics` calendar file.

> "Date math is done in pure Python from a YAML table. The LLM never touches it. Even if I unplug from the internet right now, this still works perfectly."

Disconnect the wifi. Run it again. It still works.

---

## 3. Letter of demand (1 min)

Sidebar → **Letter of demand**. Default values are pre-filled. Click **Draft demand letter**.

Show:
- The Markdown letter rendered, naming Acme demanding SGD 12,500 from Beta by [date], with a "with prejudice" header.
- The grounded-sources panel showing which clauses and statute snippets the letter pulled from.
- Validation passed (green) — the letter contains the amount, deadline, recipient, sender, and consequences-of-non-payment paragraph.

Edit the deadline and re-run. Show that the validator catches a missing-amount or missing-deadline output if you (manually) break the inputs.

> "Every letter contains the same statutory anchor. We rendered four jurisdictions and two prejudice bases without leaving Python."

---

## 4. NDA generator (1.5 min)

Sidebar → **NDA generator**. Inputs:
- Mutual NDA
- Disclosing party: `Acme Pte. Ltd.`
- Receiving party: `Beta Co. Pte. Ltd.`
- Purpose: `Discussing a potential commercial partnership`
- Duration: 3 years
- Jurisdiction: SG

Click **Generate NDA**. Show:
- A complete Markdown NDA with numbered clauses.
- Grounded sources panel showing the `nda_mutual.md` template, the `confidentiality_mutual.md` clause, the `governing_law_sg.md` clause, etc.
- The redline summary on the right ("Set the term to 3 years", "Singapore governing law applied").
- Validation passed: required clauses (confidentiality, term, return, governing law) all present, no `{{placeholders}}`, both party names appear.

> "The clauses come from individually version-controlled Markdown files. The LLM only fills placeholders — it never paraphrases the legal text. That keeps drafting risk pinned to the curated knowledge base, not to whatever a chatbot decides to invent."

Click **Download NDA.md**.

---

## 5. Document summary (1.5 min)

Sidebar → **Document summary**. Upload `examples/sample_contract.txt` (a simple SG services agreement included in the repo).

Click **Summarise**. Show:
- Executive summary in one paragraph.
- Parties: Alpha, Beta.
- Governing law: Singapore.
- Key clauses: Confidentiality / Termination / Indemnity / Governing Law / IP / Limitation of Liability.
- Red flags: e.g. "Asymmetric termination-for-convenience right (Client only)".
- Questions to ask the counterparty: 5-7 specific items.
- Validation: warnings if any claimed section can't be anchored back to the source text. (This is the anti-hallucination pass.)

> "If the LLM had hallucinated a clause that doesn't exist in the document, the validator's keyword cross-check would have flagged it. That is the lesson from Mata v. Avianca: never let the LLM invent and never trust without verifying."

---

## 6. Client intake (1.5 min)

Sidebar → **Client intake**. Default text:

> "My landlord refuses to return my deposit. The tenancy ended 3 months ago. The deposit was SGD 4,500. I have all the WhatsApp messages where I requested the deposit back."

Click **Run intake**. Show:
- Parties: tenant + landlord, with roles.
- Issue type: tenancy / deposit recovery (contract).
- Key dates with ISO timestamps.
- Claim value: SGD 4,500.
- Urgency: medium.
- Conflicts to check.
- Next steps: "Send a letter of demand", "Compute limitation date" — note that these next steps map directly to capabilities 3 and 5 above.

> "From here, the next-step list is actionable. The system has classified the matter, surfaced the limitation question, and suggested running a conflict check before opening a file."

---

## 7. Billable time narrative (1 min)

Sidebar → **Billable time narrative**. Default YAML:

```yaml
- duration_hours: 0.4
  raw_description: call w/ client re. NDA edits
  matter_reference: ACME-001
- duration_hours: 1.2
  raw_description: drafted letter of demand for unpaid invoice
  matter_reference: BETA-014
```

Click **Narrate**. Show:
- `0.4h [ACME-001] — Telephone conference with client to discuss proposed amendments to the non-disclosure agreement; advised on counterparty's redline.`
- `1.2h [BETA-014] — Drafted formal letter of demand in respect of outstanding invoice for review.`

Validation: durations are preserved bit-for-bit. (This is enforced by the `time.duration_drift` validator — try editing a hand-crafted JSON to test.)

> "The validator asserts the duration is exactly preserved. The LLM rewrites prose. It does not re-bill."

---

## 8. Conflict check (1 min)

Sidebar → **Conflict check**. Default JSON includes `BigCo Holdings Pte Ltd`. New parties: `BigCo Pte Ltd, ZZZ Inc`. Related entities: `BigCo Group`.

Click **Run conflict check**. Show:
- Risk score: ~0.7 (parent-or-subsidiary match).
- Match list: `BigCo Holdings Pte Ltd ↔ BigCo Pte Ltd` flagged as `parent_or_subsidiary_match`.
- Recommended next steps: "Likely material relationship. Identify the corporate group and beneficial ownership before opening the matter; obtain client confirmation in writing."
- Explanation paragraph.

> "The matching is rule-based. Strip 'Pte Ltd', 'Holdings', 'Group', and the two strings collapse to 'bigco'. The LLM only writes the explanation paragraph; it does not invent matches or risk scores."

---

## 9. The "no internet" close — fully local on Ollama (2 min)

If you didn't already do it in step 2, do it now.

1. Disconnect the WiFi (or simulate by quitting the cloud-LLM provider session).
2. Toggle the sidebar to "Use local Ollama" — or run from a fresh terminal:
   ```bash
   export LLM_PROVIDER=ollama
   export OLLAMA_MODEL=gemma3:12b   # or qwen3:8b
   bash scripts/demo.sh
   ```
3. Re-run the deadline calculator. It uses zero LLM tokens for the date math; you can do this with `--no-llm` to demonstrate the deterministic core, or with the LLM enabled to show the explanatory paragraph generated locally.
4. Run the smart-routed natural-language entry point:
   ```bash
   lawyer-admin ask "draft an NDA between Acme Pte Ltd and Beta LLP, mutual, 2 years" --local --show-tokens
   ```
   Show:
   - The router selecting `nda` via a regex rule, with no LLM call required for routing.
   - The token breakdown printed at the end (`tokens (cumulative this CLI run): in=X out=Y`).
   - The validator passing (no `nda.unfilled_placeholders` errors).

5. Show `docs/OLLAMA.md` and the recommended-capability matrix. Point at the `qwen3:8b` row: drafting capabilities are marked `⚠️` because 8B models are weaker at long-form drafting; the validators catch placeholder leaks anyway.

> "Fully self-contained. Bundled knowledge base, local retrieval, local validation, local LLM. No data leaves the laptop. That's the bar the ABA's Formal Opinion 512 expects when client-confidential information is involved. And the rules + skills + structured-output refactor means even an 8B model can produce a validator-passing NDA."

---

## Wrap-up (30 seconds)

> "Seven capabilities, all grounded in a versioned knowledge base, all validated deterministically, all running on this laptop. The hardest parts of lawyering — judgment, advocacy, relationships — are still yours. The structured admin parts that fill most of a working day, this can do at five seconds per task instead of an hour. That's the bet."

If asked "what about hallucinations?":

- "Stanford RegLab's 2024 study showed even Lexis+ AI hallucinates 17% of the time. We're not above that. The architecture is built around the assumption that the LLM will sometimes lie. That is why date math is in Python, why every NDA clause is curated, why every output is validated, and why the UI surfaces the source path of every grounded snippet."

If asked "what about Mata v. Avianca?":

- "That case was a verification failure, not an AI failure. Judge Castel's exact words were: 'there is nothing inherently improper about using a reliable artificial intelligence tool for assistance.' The lesson is verify, validate, supervise. Which is what this MVP is built to demonstrate."
