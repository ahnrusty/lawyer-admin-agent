# Disclaimer

**This software is a demonstration MVP. It is not legal advice. The author is not a lawyer.**

## What this software is

A working prototype showing that routine legal admin work — structured drafting, summarisation, deadline math, intake, conflict checking — can be automated by an LLM-backed agent grounded in a bundled, version-controlled legal knowledge base.

## What this software is **not**

- It is **not** a substitute for a qualified lawyer.
- It is **not** authorised to provide legal advice in any jurisdiction.
- It is **not** marketed as an "AI lawyer" — see *FTC v. DoNotPay* (Sept 2024 / Feb 2025) for the consumer-protection consequences of that framing.
- It is **not** comprehensive. It covers Singapore (SG) and England and Wales (EW) limitation periods only. Other jurisdictions trigger an explicit "consult locally-qualified counsel" message.

## Limitations

1. **LLMs hallucinate.** Stanford RegLab's *Hallucination-Free?* study (May 2024) found that even bespoke legal-research RAG products hallucinate 17–34% of the time, and general-purpose LLMs hallucinate 58–88% of the time on direct legal-fact questions. This MVP mitigates that risk with retrieval, deterministic validators, and explicit source citations — but it does not eliminate it.
2. **The bundled knowledge base is a snapshot, not a live database.** Statute texts were retrieved from public sources on the dates listed in each `accessed:` frontmatter field. Always verify against the live source before relying on output for any production matter.
3. **Output requires human verification.** *Mata v. Avianca, Inc.*, 678 F. Supp. 3d 443 (S.D.N.Y. 2023) sanctioned attorneys $5,000 for filing fake AI-generated case citations without verification. The court explicitly said it is the lawyer's job to verify, not the AI's job to be perfect.
4. **The conflict-check capability uses string matching.** It will miss conflicts that depend on facts not present in the supplied data (e.g. an undisclosed sister-company relationship, a director who is also a director of the new prospect's parent). Real conflict-check protocols rely on multiple sources beyond name matching.
5. **The deadline calculator is deterministic, not exhaustive.** It computes `trigger_date + N years`. It does not handle every limitation-period exception (statutory disability, fraud / concealment / mistake postponements under s 29 of the SG Act or s 32 of the EW Act, contractual extensions, contribution-claim periods under s 6A SG, etc.). The `notes` field flags these as "may apply; obtain legal advice", but the user is responsible for the legal analysis.
6. **Privilege and confidentiality.** This MVP, when configured for a cloud LLM provider (Anthropic / OpenAI), sends the contents of your prompts to that provider for inference. Per ABA Formal Opinion 512 (29 July 2024), inputting client confidential information into a self-learning third-party model without informed client consent is likely to violate Model Rule 1.6. **Use the local Ollama backend (`--local`) for any work involving real client data.**

## When to escalate to a human lawyer

In every case where:

- The dispute is contested or material in value.
- The jurisdiction is not Singapore or England and Wales.
- The cause of action is not on the bundled list.
- The matter involves a regulated industry (finance, healthcare, real property, immigration).
- A limitation period is within 60 days.
- A conflict-check match returns `exact_party_match` or `parent_or_subsidiary_match` with risk score ≥ 0.6.
- A document summary returns warnings about unsupported sections.
- A validator returns errors that cannot be cleared on retry.

## Reasonable use

This software is offered under the MIT licence. You may use it for personal experimentation, education, internal-only legal-team workflows, or as a starting point for a more rigorous tool. You may **not** rely on it as the sole basis for legal action. You may **not** market it as a substitute for qualified legal advice. If your use is regulated (a law firm, an in-house team, an alternative legal service provider), apply your normal supervision, confidentiality, and competence rules.

## Sources

For the evidence base behind the design choices, see [`RESEARCH.md`](RESEARCH.md). For the specific architectural responses to the Stanford and Mata findings, see [`ARCHITECTURE.md`](ARCHITECTURE.md).
