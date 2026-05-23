# Architecture

## Layered design

```
                 ┌──────────────────────────────────────────────────┐
                 │  User (CLI / Streamlit UI / `lawyer-admin ask`)  │
                 └──────────────┬───────────────────────────────────┘
                                │ free text or structured input
                                ▼
                 ┌──────────────────────────────────────────────────┐
                 │  Smart router  (rules-first; LLM fallback < 100t)│
                 └──────────────┬───────────────────────────────────┘
                                │ capability + structured input
                                ▼
                 ┌──────────────────────────────────────────────────┐
                 │     Capability runner                            │
                 │  (intake / nda / demand_letter / doc_summary /   │
                 │   deadline_calc / time_narrative / conflict_check)│
                 └─┬────────────┬─────────────┬─────────────┬───────┘
                   │            │             │             │
        1. Skills  │ 2. Retrieval│ 3. LLM      │ 4. Validation
                   ▼            ▼             ▼             ▼
       ┌──────────────────┐ ┌──────────┐ ┌────────────┐ ┌────────────┐
       │ rules/ + skills/ │ │ Knowledge│ │ provider-  │ │ deterministic│
       │ loader → prompt  │ │ Base     │ │ aware      │ │ per-capabil. │
       │ assembly         │ │ (Chroma /│ │ structured │ │ validators   │
       │                  │ │ TF-IDF)  │ │ output     │ │ (retry-once) │
       └────────┬─────────┘ └────┬─────┘ └─────┬──────┘ └──────┬──────┘
                │                │             │               │
                ▼                ▼             ▼               ▼
   ┌────────────────────────────────────────────────────────────────┐
   │  rules/  + skills/  + src/lawyer_admin/knowledge/              │
   │  (statutes/clauses/templates/limitation_periods/authorities/  │
   │   conflicts/heuristics)                                       │
   └────────────────────────────────────────────────────────────────┘
```

Why this shape:

1. **The LLM is a reasoning engine, not a source of legal facts.** Stanford RegLab showed general LLMs hallucinate 58-88% of the time on federal cases, and even bespoke legal RAG products hallucinate 17-34% of the time. So we ground every prompt in retrieved snippets and validate every output.
2. **Determinism beats prose where possible.** Limitation dates are arithmetic. We never let the LLM compute them. `limitation_periods.yaml` is the source of truth; `_add_years()` is pure Python; `validate_deadline_output()` asserts equality.
3. **Validation is a hard layer, not a hope.** Each capability has a Python validator that runs after the LLM. Errors trigger a single retry with the specific issues appended; warnings surface to the UI but don't loop.
4. **Knowledge is local and version-controlled.** No live legal-database calls. Updates happen via `scripts/refresh_knowledge.py`, manual review, and a normal git commit.

## Single-shot capabilities (v1) versus tool-use (v2)

This MVP uses a **single-shot** call pattern per capability:
1. Build query.
2. Retrieve grounding snippets.
3. Render system prompt with snippets and parameters.
4. Call LLM, parse JSON.
5. Validate. On error, retry once.

This is intentionally simple. Tool-use / agentic loops add operational complexity (multi-turn cost, partial-state recovery, deeper tracing requirements) without solving anything for these specific capabilities. Once the user expects multi-document, multi-jurisdiction, long-running matter assembly, the upgrade path is:

- Wrap retrieval as a callable tool exposed to the model.
- Wrap validation as a callable tool that returns structured failures.
- Wrap individual capabilities as tools that the model can chain.
- Use a small, observable agent loop (`while not done: pick_tool / call / validate`).

This v1 deliberately avoids that until the use case demands it.

## Pydantic everywhere

Every capability has explicit `Input` and `Output` Pydantic v2 models in `src/lawyer_admin/models.py`. Why:

- The schema doubles as documentation.
- The LLM JSON output is coerced through `model_validate`, so type errors surface at parse time.
- The CLI / UI / tests all share the same shapes.

## Prompt engineering choices

- **System prompts are short and rule-heavy.** Long instructions in 2026 frontier models drift; concise, explicit rules don't.
- **Hard rules are stated as imperatives** ("Do NOT invent dates"). 2026 models follow imperative phrasing more reliably than polite phrasing.
- **The schema is appended verbatim** to every JSON-mode prompt as the source of truth for output shape.
- **Grounded snippets are inlined in the user prompt**, with an explicit `## Source: <path>` header. This is what the user later sees in the "grounded sources" panel — no surprises.
- **Templates are pre-expanded** before the LLM sees them. The LLM is told it must not paraphrase clause bodies, only fill placeholders. This shifts most of the legal correctness burden to the curated knowledge base where it can be reviewed and version-controlled.

## Evaluation strategy

- **Unit tests** (`tests/test_validators.py`) — each validator catches at least one known-bad output.
- **Golden table** (`tests/test_deadline_calc.py`) — 12+ exact-equality cases for the deterministic deadline calculator, with no LLM involvement.
- **Mocked LLM E2E** (`tests/test_e2e_smoke.py`) — every capability runs end-to-end against a `FakeLLM` that returns canned JSON.
- **Knowledge-base parse tests** (`tests/test_knowledge.py`) — every bundled file parses, has frontmatter, declares jurisdiction.
- **Retrieval tests** (`tests/test_retrieval.py`) — canned queries hit the expected source files.

CI does not need an API key. The fast-path test run (`pytest -q`) finishes in seconds.

## Failure modes and how they're handled

| Failure mode | Layer that catches it | What happens |
| --- | --- | --- |
| LLM returns malformed JSON | `_extract_json_object` in `llm.py` | Tries to extract the largest balanced `{...}` block; raises with the raw output if it can't. |
| LLM JSON does not match Pydantic schema | `run_with_retry` in `_common.py` | One retry with the validation error appended. |
| Output passes Pydantic but fails domain validation | Validator + `run_with_retry` | One retry with explicit issue codes; second-pass result returned with warnings. |
| Hallucinated clause in document summary | `validate_doc_summary` keyword scan | Surfaced as `doc.unsupported_section` warning in the UI. |
| Wrong limitation date from the LLM (if used at all) | `validate_deadline_output` | The deterministic Python date is authoritative; LLM output is only used for the prose `notes`. |
| Chroma fails to import / download embedding model | `KnowledgeBase` constructor | Silently falls back to TF-IDF; logs a single info line. |
| Ollama not running | `LLMClient._call_ollama` | Raises `LLMError`; capability runner surfaces it in the UI. |
| API key missing | `LLMClient._call_anthropic / openai` | Raises `LLMError("ANTHROPIC_API_KEY is not set")` etc. |

## Files of interest

- `rules/` — 7 always-on directive Markdown rules (~640 tokens total).
- `skills/<capability>/SKILL.md` — capability-specific instructions with a one-shot example. Replaces the old `prompts/` directory.
- `src/lawyer_admin/skills/loader.py` — rules + skills loader and prompt assembler. Composes `RULES + SKILL + RETRIEVED + INPUT_JSON + OUTPUT_SCHEMA`.
- `src/lawyer_admin/llm/__init__.py` — provider-agnostic LLM client (Anthropic / OpenAI / Ollama).
- `src/lawyer_admin/llm/structured.py` — provider-aware structured-output kwargs (tool-use / response_format / Ollama format).
- `src/lawyer_admin/router.py` — smart-routing dispatcher. Rules-first, LLM-fallback under 100 tokens.
- `src/lawyer_admin/observability/tokens.py` — per-run token instrumentation. Used by the CLI `--show-tokens` flag and the UI footer.
- `src/lawyer_admin/models/profiles.yaml` — recommended-capability matrix per model. Edited by hand based on `benchmarks/run.py` results.
- `src/lawyer_admin/retrieval/index.py` — knowledge-base loader + dual backend.
- `src/lawyer_admin/validation/validators.py` — every per-capability validator.
- `src/lawyer_admin/capabilities/_common.py` — `run_skill()` harness: assemble → structured-output → validate → retry-once.
- `src/lawyer_admin/capabilities/deadline_calc.py` — the canonical "deterministic-first" capability.
- `src/lawyer_admin/knowledge/` — every legal artefact the system can cite.
- `benchmarks/cases.yaml` + `benchmarks/run.py` — local-model benchmark harness.
