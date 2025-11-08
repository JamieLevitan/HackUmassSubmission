#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
VENV="$REPO_DIR/.venv"
source "$VENV/bin/activate"
python -m selfcomp.engine.gc_logs
