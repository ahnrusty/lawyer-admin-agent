# Local-model benchmarks

This harness runs the lawyer-admin agent through ~30 cases across the seven capabilities and reports a per-capability pass rate.

## Run

```bash
# Set up
cd lawyer-admin-agent
PYTHONPATH=src .venv/bin/python -m benchmarks.run --model qwen3:8b --output benchmarks/results/qwen3-8b.json

# Subset (e.g. only NDA cases)
PYTHONPATH=src .venv/bin/python -m benchmarks.run --model qwen3:8b --capability nda

# Cloud model (set ANTHROPIC_API_KEY first)
PYTHONPATH=src .venv/bin/python -m benchmarks.run --model claude-sonnet-4-5 --output benchmarks/results/claude-sonnet-4-5.json
```

## Interpreting

Each case has `expected_must_include` (substrings or regex) and `expected_must_not_include` (anti-hallucination guards). A case passes if every must-include matches AND no must-not-include matches.

A capability is marked `recommended` for a model if its case pass rate ≥ 80%. The harness emits a JSON report with `by_capability.<name>.recommended: true|false` so the model-profile YAML can be updated based on real numbers.

## What the cases test

| Capability | Cases | Focus |
| --- | --- | --- |
| intake | 8 | Field extraction, jurisdiction handling, urgency for near-limitation triggers |
| nda | 4 | Placeholder leak, party-name persistence, jurisdiction-correct governing law |
| demand_letter | 4 | Currency formatting, prejudice label, amount preservation |
| doc_summary | 3 | Anti-hallucination (no clauses claimed that are absent from source) |
| deadline_calc | 4 | Deterministic — must always pass |
| time_narrative | 4 | Duration preservation (validator catches drift) |
| conflict_check | 3 | Deterministic match types — must always pass |

The deterministic capabilities (deadline, conflict_check) pass on any model because the LLM is only used for the explanatory paragraph; the deterministic substring is in the rendered Markdown.

## What "passing" looks like in practice

For an 8B-12B local model:
- Deterministic capabilities: 100% (rules layer carries them).
- Extractive capabilities (intake, time_narrative, conflict_check): 75-100%.
- Drafting capabilities (NDA, demand letter): 50-90% depending on model size and structured-output support.
- Long-form summarisation: 60-80%.

If a capability misses the 80% bar on a model, the model profile's `recommended_capabilities` should drop it and the UI hides it.
