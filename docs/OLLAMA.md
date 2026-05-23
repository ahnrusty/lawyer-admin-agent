# Running fully local with Ollama

This MVP is built so the agent can do real work on a single laptop using a local 4B-12B model via [Ollama](https://ollama.com/), without any cloud LLM call.

## Why this matters

- **Privacy**: nothing leaves the machine. Important when client-confidential information is in the prompt (see ABA Formal Opinion 512, Rule 1.6 confidentiality).
- **Cost**: $0/inference. The benchmark suite plus the demo flow is essentially free to run.
- **Latency**: typical local inference is 5-30 seconds per capability on Apple Silicon, vs 1-3 seconds on a cloud frontier model. Acceptable for batch / async work.

## One-time setup

```bash
# 1. Install Ollama. Pick one:
curl -fsSL https://ollama.com/install.sh | sh        # Linux / WSL
brew install ollama                                  # macOS

# 2. Start the server (it auto-starts on macOS after install).
ollama serve &

# 3. Pull a model. Pick one — see the recommended-capability table below.
ollama pull qwen3:8b
# or
ollama pull gemma3:12b
# or
ollama pull llama3.3:8b
```

Confirm it's running:

```bash
curl -s http://localhost:11434/api/tags | jq
```

## Wire it up

```bash
# Option A: env var
export LLM_PROVIDER=ollama
export OLLAMA_MODEL=qwen3:8b

# Option B: .env file
echo "LLM_PROVIDER=ollama"   >> .env
echo "OLLAMA_MODEL=qwen3:8b" >> .env

# Option C: per-invocation
lawyer-admin --local intake "the matter facts..."

# Option D: Streamlit toggle
bash scripts/demo.sh
# then flip "Use local Ollama" in the sidebar
```

## Recommended-capability matrix

The matrix is based on `src/lawyer_admin/models/profiles.yaml` and validated by the benchmark suite. Run `python -m benchmarks.run --model <name>` to verify on your hardware before changing.

| Model | Size | Intake | NDA | Demand | Doc summary | Deadline | Time | Conflict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `claude-sonnet-4-5` | cloud | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `gpt-4o-mini` | cloud | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `gemma3:12b` | 12B | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `gemma4:26b` (this repo) | 26B | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `qwen3:8b` | 8B | ✅ | ⚠️ | ⚠️ | ⚠️ | ✅ | ✅ | ✅ |
| `llama3.3:8b` | 8B | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ✅ |
| `qwen3:4b` | 4B | ✅ | ❌ | ⚠️ | ⚠️ | ✅ | ✅ | ⚠️ |

✅ = recommended (≥80% benchmark pass rate). ⚠️ = works but variable. ❌ = not recommended.

The deterministic capabilities (deadline calculator, conflict check) work on **every** model because the LLM is only writing the explanatory paragraph; the real output is already computed in Python before the LLM is consulted.

## Structured output on Ollama

We pass the Pydantic JSON schema to Ollama's `format` parameter. This requires **Ollama 0.5.0 or later**. Older versions fall back to prompt-only JSON which is much less reliable on small models.

```bash
ollama --version  # must be 0.5.0+
```

If you see a lot of validation errors and your Ollama is older, upgrade. The structured-output path is what makes 8B models reach 80%+ pass rates on most capabilities.

## Quality bar

The repo's quality bar is:

> A clean machine with only Ollama and `gemma3:12b` installed should produce a valid, validator-passing NDA from a one-line natural-language input via:
> ```bash
> lawyer-admin ask "draft an NDA between Acme Pte Ltd and Beta LLP, mutual, 2 years"
> ```

If your local model fails this, check:

1. Ollama version (`ollama --version`) is ≥ 0.5.0.
2. The model is one of the recommended NDA-capable models in the matrix above.
3. The smart-router selected `nda` (visible in CLI output).
4. The validator's specific error code (visible in CLI output) — it's almost always one of: `nda.unfilled_placeholders`, `nda.missing_section.<x>`, `nda.party_name_missing`.

If a smaller model fails, switch to `gemma3:12b` (or the larger `gemma4:26b` available in this repo's profile) for drafting capabilities and reserve the 4-8B models for `intake`, `time_narrative`, and `conflict_check`.

## Running the benchmark on your model

```bash
PYTHONPATH=src .venv/bin/python -m benchmarks.run \
    --model qwen3:8b \
    --output benchmarks/results/qwen3-8b.json \
    --require-ollama
```

The output JSON includes `by_capability.<name>.recommended` so you can update the model profile based on real performance.
