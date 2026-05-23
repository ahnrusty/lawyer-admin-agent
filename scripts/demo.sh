#!/usr/bin/env bash
# Launches the Streamlit demo.
# Requires: pip install -r requirements.txt (or `uv sync`).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

# Make sure the package is importable.
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

PORT="${PORT:-8501}"
echo
echo "Lawyer Admin Agent — launching Streamlit on http://localhost:$PORT"
echo "(Ctrl+C to stop)"
echo

exec streamlit run "src/lawyer_admin/ui/app.py" \
    --server.port "$PORT" \
    --server.headless true \
    --browser.gatherUsageStats false
