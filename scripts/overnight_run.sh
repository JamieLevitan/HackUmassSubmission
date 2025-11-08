#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
VENV="$REPO_DIR/.venv"
GENS="${GENS:-200}"
LOG_FILE="${LOG_FILE:-$REPO_DIR/logs/overnight.out}"
source "$VENV/bin/activate"
ulimit -n 4096 || true
cmd=(python -m selfcomp.engine.evolve --gens "$GENS")
loop=${LOOP:-false}
runner=()
if command -v systemd-inhibit >/dev/null 2>&1; then
  runner+=(systemd-inhibit --why="selfcomp overnight run" --mode=block)
fi
if command -v taskset >/dev/null 2>&1; then
  runner+=(taskset -c ${TASKSET:-0-2})
fi
runner+=(nice -n ${NICE:-10})
if command -v ionice >/dev/null 2>&1; then
  runner+=(ionice -c2 -n7)
fi
runner+=(${cmd[@]})

run_once() {
  printf 'Starting run at %s\n' "$(date -Iseconds)"
  "${runner[@]}"
}

if [ "$loop" = "true" ]; then
  while true; do
    run_once
  done
else
  run_once
fi | tee -a "$LOG_FILE"
