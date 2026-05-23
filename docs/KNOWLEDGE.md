# Knowledge Base

The agent's behaviour depends on what is in `src/lawyer_admin/knowledge/`. Treat it as the authoritative source of truth for what the system "knows" about the law.

## What's bundled

```
src/lawyer_admin/knowledge/
├── statutes/
│   ├── sg_limitation_act_1959.md
│   ├── sg_misrepresentation_act.md
│   ├── sg_unfair_contract_terms_act.md
│   ├── sg_employment_act.md
│   ├── sg_companies_act_1967.md
│   ├── sg_evidence_act.md
│   ├── ew_limitation_act_1980.md
│   └── generic_consult_local_rules.md
├── clauses/
│   └── 30+ Markdown files, one clause per file (governing law, arbitration, force majeure, …)
├── templates/
│   ├── nda_one_way.md
│   ├── nda_mutual.md
│   ├── letter_of_demand_sg.md
│   ├── letter_of_demand_ew.md
│   ├── services_agreement.md
│   ├── engagement_letter.md
│   ├── conflict_waiver_letter.md
│   ├── file_opening_checklist.md
│   └── file_closing_checklist.md
├── conflicts/
│   └── heuristics.yaml      # corporate-suffix strip rules, alias lists, industry tags
├── authorities.json         # Singapore + E&W primary citation index
└── limitation_periods.yaml  # machine-readable (jurisdiction, cause_of_action) → years table
```

## Frontmatter contract

Every Markdown file in `statutes/`, `clauses/`, and `templates/` has YAML frontmatter:

```yaml
---
type: governing_law            # for clauses
template_kind: nda_one_way     # for templates
jurisdiction: SG               # SG | EW | ANY | OTHER
title: ...                     # for statutes
source_url: https://...        # required for statutes; optional for ANY-jurisdiction clauses
accessed: 2026-05-23           # for statutes
last_amended: 2021-12-31       # optional, for statutes
aliases: [...]                 # for clauses + templates (used by retrieval)
complexity: simple|standard|complex
tags: [...]                    # used as Chroma metadata
---
```

The retrieval layer reads frontmatter into Chroma metadata so callers can filter (e.g. `filter={"jurisdiction": "SG"}`).

## How retrieval uses it

`retrieve(query, top_k=5, filter={"jurisdiction": "SG"})` walks every Markdown file, embeds the body, and returns the top-K. The `KnowledgeBase` class auto-falls-back to a pure-Python TF-IDF backend if ChromaDB is unavailable — this means the demo runs even on a clean machine before the user has installed `sentence-transformers`.

## How validation uses it

`limitation_periods.yaml` is the deterministic source for the deadline calculator. The validator (`validate_deadline_output`) computes `trigger_date + N years` in pure Python, where `N` comes from the YAML row. The LLM is never asked to do date math.

`conflicts/heuristics.yaml` defines the rules-based matching for the conflict-check capability:
- `strip_suffixes` (longest first): "pte ltd", "ltd", "inc", etc.
- `strip_group_words`: "holdings", "group", "international", etc.
- `stopwords` filter low-entropy tokens out of fuzzy matches.
- `known_aliases` is an explicit alias map for hard-coded brand families.

The conflict-check capability runs the rule layer **first** and only calls the LLM to write a one-paragraph explanation when there is something interesting to explain.

## How to refresh statute texts

```bash
python scripts/refresh_knowledge.py
# fetches every URL in scripts/refresh_knowledge_sources.yaml
# writes raw HTML to src/lawyer_admin/knowledge/.refresh-cache/<source>.raw
```

The script does **not** overwrite the curated `.md` files. The maintainer is expected to manually diff the new raw text against the curated frontmatter-and-summary file and commit the changes by hand. This protects the human-curated `Enforceability caveat` blocks from being clobbered by an automated dump.

## How to add a new jurisdiction

1. Add a `*_limitation_act.md` (or equivalent) under `knowledge/statutes/`. Provide frontmatter with `jurisdiction`, `source_url`, and `accessed`.
2. Add the matching rows to `knowledge/limitation_periods.yaml`. Include `statutory_reference`, `years`, `notes`, `extension_grounds`, and `long_stop_years` if applicable.
3. (Optional) Add jurisdiction-specific clauses (e.g. `governing_law_au.md`) and templates (e.g. `letter_of_demand_au.md`).
4. Add the new jurisdiction to the `Jurisdiction` enum in `src/lawyer_admin/models.py`. Update CLI help text.
5. Add at least one row to the `GOLDENS` table in `tests/test_deadline_calc.py`.

The retrieval layer and capability runners pick up new files automatically. No code changes needed beyond the enum and the CLI hints.

## License and source attribution

All bundled statute snippets are reproduced from public-domain or public-access sources:

- Singapore Statutes Online (sso.agc.gov.sg) — operated by the Attorney-General's Chambers, free public access.
- legislation.gov.uk — Crown copyright, free for non-commercial reproduction with attribution.
- Singapore Academy of Law (sal.org.sg) — public, citation-only.
- Ministry of Law (Singapore) (mlaw.gov.sg) — public, citation-only.

This repo's MIT licence applies to the **code, organisation, and curated annotations**. The underlying statute text remains the property of the original publishers. If you use this for production work, verify each snippet against the live source before relying on it.

## What is intentionally NOT in the knowledge base

- Live case law. Curated summaries reference key authorities (e.g. *Cavendish v El Makdessi*, *Mata v. Avianca*) but the agent does not have a case-law database. For research-grade case-law work, use Lexis+ AI, Westlaw AI-Assisted Research, or vLex Vincent — but verify against the Stanford RegLab "Hallucination-Free?" findings on those products' error rates.
- Subscription content (LawNet, Practical Law). Not redistributable.
- Privileged client information. The system never persists it; the only on-disk state is the bundled knowledge base, the optional Chroma index, and any documents the user explicitly chooses to save.
