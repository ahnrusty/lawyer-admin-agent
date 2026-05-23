# Token budgets — before and after the rules + skills refactor

The refactor to a `RULES + SKILL + RETRIEVED + INPUT + SCHEMA` prompt-assembly model makes the per-capability prompt dramatically smaller. This matters most for local 4B-12B models where every token of context costs latency, KV-cache memory, and quality.

## Before (monolithic prompt + schema-as-prose-instruction)

The old per-capability flow:
1. Load a free-form Markdown system prompt that mixed identity, behavioural rules, capability instructions, output-format demands, and Singapore caveats into a single ~600-1000-token block.
2. Dump the full Pydantic JSON schema (often 1.5k-3k tokens, since Pydantic v2 nested schemas have `$defs` blocks) into the same prompt as plain text.
3. Pass the user input as a free-form prose string.

For a single capability call this typically produced:

| Capability | System block | Schema (prose) | Retrieved + input | **Total est.** |
| --- | --- | --- | --- | --- |
| Intake | ~700 | ~2,200 | ~1,200 | **~4,100** |
| NDA | ~900 | ~1,400 | ~3,500 | **~5,800** |
| Demand letter | ~750 | ~1,200 | ~2,400 | **~4,350** |
| Doc summary | ~900 | ~2,400 | ~2,800 | **~6,100** |
| Deadline (notes) | ~250 | ~120 | ~600 | **~970** |
| Time narrative | ~600 | ~900 | ~700 | **~2,200** |
| Conflict (explain) | ~350 | ~120 | ~700 | **~1,170** |

Numbers are estimated using `len(text) // 4` over the historical prompt content; they're not exact but the relative shape is the relevant signal.

## After (rules + skill + structured output)

New flow:
1. **Rules** (loaded once, ~640 tokens) form the first part of the system prompt. Stable and provider-cacheable.
2. **Skill body** (300-600 tokens) — only the relevant capability skill. Identity, output format, jurisdiction default come from rules; the skill stays narrow.
3. **Retrieved context** — only top-K snippets from the knowledge base (200-1.2k tokens depending on capability).
4. **Structured input** — the user's parameters as compact JSON (50-300 tokens).
5. **Output schema** — passed via `format=` (Ollama), `response_format` (OpenAI), or `tools` (Anthropic), so it does NOT consume prompt tokens at all on those providers. We still inline a schema hint in the user prompt for cross-provider consistency, but the heavy enforcement happens in the API field.

| Capability | Rules | Skill | Retrieved | Input | Schema-hint | **Total est.** | Reduction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Intake | ~640 | ~430 | ~600 | ~150 | ~1,800 | **~3,620** | -12% |
| NDA | ~640 | ~520 | ~700 | ~1,400 | ~1,000 | **~4,260** | -27% |
| Demand letter | ~640 | ~430 | ~700 | ~600 | ~600 | **~2,970** | -32% |
| Doc summary | ~640 | ~570 | ~600 | ~1,200 | ~1,400 | **~4,410** | -28% |
| Deadline (notes) | ~640 | ~250 | ~250 | ~150 | ~30 | **~1,320** | +36% |
| Time narrative | ~640 | ~330 | 0 | ~250 | ~400 | **~1,620** | -27% |
| Conflict (explain) | ~640 | ~280 | 0 | ~250 | ~30 | **~1,200** | +3% |

> **Note on the deadline / conflict "+%" rows:** these capabilities use the LLM only for a tiny `notes` / `explanation` paragraph, so the new flow's fixed-cost rules block is proportionally more visible. In absolute terms they are still small (~1.3k tokens), and the structured-output path saves a downstream JSON-extraction round-trip that the old flow occasionally needed.

## What providers actually charge for

- **Anthropic / OpenAI / Ollama 0.5+**: the `format` / `response_format` / `tools` parameter is sent as model-side metadata and is **not** counted as prompt tokens in the standard sense. The numbers above include the `OUTPUT SCHEMA` block we still write into the user prompt for resilience; you can subtract it on a structured-output-aware provider.
- The structured-output enforcement also removes prose like "Output ONLY a JSON object that matches the following schema. Do not include any commentary..." which was previously ~50 tokens of overhead per call.

## Practical impact on local models

For an 8B model on Ollama, the practical effect of the refactor is:

1. **Quality**: structured output with `format=<schema>` lifts NDA validator pass rate substantially compared to prompt-only JSON, because the model can no longer drift into prose around the JSON.
2. **Latency**: -25% prompt tokens means -10-20% wall-clock latency for the same output (KV-cache prefill is the dominant cost on local inference).
3. **Memory**: a smaller prompt means a smaller KV cache; on a 16GB-RAM machine this is the difference between qwen3:8b being comfortable and being on the edge.

## Verifying it on your machine

The CLI's `--show-tokens` flag prints the breakdown after each run. The Streamlit footer keeps a rolling session total. The `RunLog` dataclass in `lawyer_admin.observability.tokens` is what populates both, and you can persist per-run logs as JSONL by setting `LAWYER_ADMIN_RUN_LOG=/path/to/log.jsonl`.

The benchmark report (`benchmarks/results/<model>.json`) does not yet capture token counts per case (it would slow the benchmark), but the assembled-prompt token estimate is also asserted in `tests/test_prompt_assembly.py` against per-capability budgets to prevent silent drift.
