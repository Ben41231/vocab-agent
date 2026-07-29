#!/bin/bash
set -euo pipefail

VOCAB_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$VOCAB_HOME"

PORT=$(.venv/bin/python -c "from server.config import CONFIG; print(CONFIG['port'])")
echo "Starting server at http://127.0.0.1:$PORT (Ctrl+C to stop)"
exec .venv/bin/python -m uvicorn server.main:app --host 127.0.0.1 --port "$PORT"
