# Lawyer Admin AI Agent

> Most legal admin work is structured drafting, summarisation, and deadline math — all of which modern LLMs handle well. This repo is a working MVP that automates seven common lawyer admin tasks, fully self-contained, runs offline on a local Ollama 8B model.

[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Built to demonstrate that routine legal admin **is** automatable. The hard parts of lawyering — judgment, advocacy, relationships — are not what this targets.

- **Runs fully local on an 8B Ollama model** (`gemma3:12b`, `qwen3:8b`, `llama3.3:8b`) — no cloud dependency.
- **Provider-aware structured output** (Anthropic tool-use, OpenAI `response_format`, Ollama `format`) so even small local models reliably emit valid JSON.
- **Rules + skills + retrieval architecture** — the agent ships with all the legal context it needs as bundled, version-controlled files. The LLM is a reasoning engine over the knowledge base, not the source of legal truth.

---

## What it does

Seven capabilities, each grounded in a bundled, version-controlled legal knowledge base:

| # | Capability | What it does |
| --- | --- | --- |
| 1 | **Client intake** | Free-text → structured matter file (parties, issue, urgency, next steps). |
| 2 | **NDA generator** | One-way / mutual NDA with Singapore or E&W governing law. Markdown + redline summary. |
| 3 | **Letter of demand** | SG / E&W letters of demand with deterministic limitation-period footers. |
| 4 | **Document summary** | PDF / DOCX / text → executive summary, key clauses, red flags, questions. |
| 5 | **Deadline / limitation calculator** | Pure-Python date math from a YAML statute table; ICS calendar export with 60/30/14/7-day reminders. |
| 6 | **Billable time narrative** | Terse time entries → client-ready billing narratives. Durations are preserved bit-for-bit. |
| 7 | **Conflict check** | Rule-based string matching on entity names with corporate-suffix normalisation; LLM only explains. |

Every output cites the bundled knowledge sources it was grounded in. Date math is **never** done by the LLM. Document-summary outputs are cross-checked against the source for hallucinations.

## Why this exists

Skeptics often claim AI cannot do legal paperwork. The evidence says otherwise (see [`docs/RESEARCH.md`](docs/RESEARCH.md)):

- Harvey (legal AI) hit **$11B valuation, $190M ARR, 100,000 lawyers across 1,300 firms** in March 2026.
- The UK Solicitors Regulation Authority approved **Garfield.Law** as the first AI-only law firm in May 2025.
- A 2018 LawGeex study showed AI hit **94% F-measure on NDA issue-spotting versus 85% for 20 senior corporate lawyers** in 26 seconds vs 92 minutes.
- Clio's 2024 Legal Trends Report estimates **74% of billable lawyer-firm tasks are AI-automatable** (81% admin, 69% paralegal, 57% lawyer).
- Singapore's MinLaw published a Generative AI Guide for the legal sector on 6 March 2026 — **permissive**, not prohibitive.

The honest counterargument is *not* "this cannot be done." It is "do it carefully, ground it in real authorities, validate deterministically where possible, and keep humans in the loop." That is exactly what this MVP is built to demonstrate.

## Related projects

This repo sits alongside a growing open-source legal AI ecosystem. Notable references include [Paparusi/legal-ai-agent](https://github.com/Paparusi/legal-ai-agent) for legal research, contract review, and drafting; [Teeeeen/legal_rag](https://github.com/Teeeeen/legal_rag) for local-first legal RAG; [TheAtticusProject/cuad](https://github.com/TheAtticusProject/cuad) for contract-review benchmarking; [HazyResearch/legalbench](https://github.com/HazyResearch/legalbench) and [zeroentropy-ai/legalbenchrag](https://github.com/zeroentropy-ai/legalbenchrag) for legal evaluation; [coastalcph/lex-glue](https://github.com/coastalcph/lex-glue) for legal NLP tasks; and [openlegaldata/oldp](https://github.com/openlegaldata/oldp) for structured legal-data access.

See [`docs/COMPETITIVE_LANDSCAPE.md`](docs/COMPETITIVE_LANDSCAPE.md) for the narrower 20-project scan and differentiation notes.

## 60-second quickstart

```bash
git clone https://github.com/ahnrusty/lawyer-admin-agent.git
cd lawyer-admin-agent

# pick one
uv sync                         # preferred
# or
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

cp .env.example .env            # add ANTHROPIC_API_KEY or OPENAI_API_KEY
                                # OR run with --local against Ollama for zero cost / no API key

bash scripts/demo.sh            # opens Streamlit at http://localhost:8501
```

## Self-contained architecture

```text
User
 │
 ▼
UI / CLI / `lawyer-admin ask "..."` (smart-routing dispatcher)
 │
 ▼
Capability runner
 │   ├── Rules + Skill loader (RULES + SKILL composition)
 │   ├── Retrieval layer        — ChromaDB + sentence-transformers (or TF-IDF fallback)
 │   ├── LLM                    — Anthropic / OpenAI / local Ollama, with provider-aware structured output
 │   └── Validation layer       — deterministic per-capability rules (run after the LLM, retry-once on errors)
 ▼
Grounded, validated output
```

See [`docs/OLLAMA.md`](docs/OLLAMA.md) for the local-first setup and the recommended-capability matrix per model. See [`docs/TOKEN_BUDGETS.md`](docs/TOKEN_BUDGETS.md) for the before/after measurement of the rules+skills refactor.

- **Zero network calls at runtime** except to the configured LLM endpoint.
- **No legal-database APIs**. The bundled knowledge base is the source of truth.
- **No telemetry. No phone-home.**
- **Works offline** with [Ollama](https://ollama.com/) running locally (`gemma3:12b` or `qwen3:8b`). Pass `--local` to the CLI or toggle in the Streamlit sidebar. Local is private but slightly weaker on long-form drafting.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the layered design rationale and [`docs/KNOWLEDGE.md`](docs/KNOWLEDGE.md) for what's in the bundled knowledge base.

## Demo command

```bash
bash scripts/demo.sh
```

…opens a Streamlit UI with a sidebar capability picker, structured input forms, and an output panel that pretty-prints both the structured Pydantic model and the rendered Markdown. A permanent banner reads:

> Demo only — not legal advice. Always have a qualified lawyer review output before relying on it.

Token spend per session is shown in the footer (rough estimate; local models cost $0).

For a 10-minute live walkthrough script, see [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

## Common CLI calls

```bash
# Smart-routed natural-language entry point (recommended for demos)
python -m lawyer_admin.cli ask "draft an NDA between Acme Pte Ltd and Beta LLP, mutual, 2 years"
python -m lawyer_admin.cli ask "compute the SG limitation date for a contract claim from 2024-03-15"

# Deterministic (no API key needed)
python -m lawyer_admin.cli deadline --cause contract --trigger 2024-03-15 --jurisdiction SG --no-llm

# Direct subcommands
python -m lawyer_admin.cli intake "my landlord refuses to return my deposit..."
python -m lawyer_admin.cli nda --disclosing 'Acme Pte Ltd' --receiving 'Beta Co Pte Ltd' --purpose 'partnership' --years 3 --out NDA.md

# Routes through Ollama on localhost:11434, no API key
python -m lawyer_admin.cli ask "draft an NDA..." --local --show-tokens
```

## Benchmark a local model

```bash
PYTHONPATH=src .venv/bin/python -m benchmarks.run \
    --model qwen3:8b \
    --output benchmarks/results/qwen3-8b.json \
    --require-ollama
```

Results are committed to `benchmarks/results/`. A capability is marked `recommended` for a model when its case pass rate ≥ 80%. See [`benchmarks/README.md`](benchmarks/README.md).

## Capability table at a glance

| Capability | Input | Deterministic layer | LLM role | Validation |
| --- | --- | --- | --- | --- |
| Intake | Free text | Retrieval + jurisdiction filter | Field extraction | Required-field, jurisdiction sanity |
| NDA | Parameters | Template assembled from clause library | Fill placeholders only | Required clauses present, no `{{placeholders}}` |
| Demand letter | Parameters | Jurisdiction-specific template | Fill placeholders only | Amount, recipient, deadline, prejudice label |
| Doc summary | PDF / DOCX / text | Retrieval | Extraction + summary | Hallucination cross-check vs source |
| Deadline | Cause + trigger date | YAML lookup + Python date math | Optional notes paragraph | Exact date equality |
| Time narrative | List of entries | None (pass-through) | Prose rewriting only | Duration drift, count mismatch |
| Conflict | Existing matters + new | Rule-based matcher | Explanation only | Score range, recommendation present |

## Roadmap (post-MVP, not in scope here)

- Multi-document chunked summarisation for long contracts.
- Tool-use upgrade path (currently single-shot per capability).
- Per-firm clause library overrides (file-system glob).
- Persistent matter ledger (SQLite) for richer conflict checks.
- Additional jurisdictions (HK, Australia, Malaysia) — extend `knowledge/limitation_periods.yaml` and statute snippets.

## Disclaimer

See [`docs/DISCLAIMER.md`](docs/DISCLAIMER.md). This software is **not** a substitute for a qualified lawyer. Outputs are first drafts. Verification is required before reliance.

## Contributing

Pull requests welcome. Run `ruff check` and `pytest -q` before opening a PR. Test mocks LLM responses, so you don't need an API key to run the suite.

## License

[MIT](LICENSE).
