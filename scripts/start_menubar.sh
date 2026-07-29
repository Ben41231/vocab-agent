#!/bin/bash
set -euo pipefail

VOCAB_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$VOCAB_HOME"
exec .venv/bin/python -m menubar.app
