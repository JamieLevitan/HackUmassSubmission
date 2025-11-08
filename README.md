# Self-Compiling AI — Recursive Code Evolution Engine

This folder packages the complete context required to run the self-compiling, diff-driven optimization agent described in the hackathon prompt.

## Contents

```
hackathon-project/
├── README.md
├── requirements.txt                     # Offline-safe runtime deps
├── SYSTEM_PROMPT.md                     # Context-engineered system prompt
├── TASK_TEMPLATE.md                     # User payload template
├── core/solver.py                       # Working copy under optimization
├── tasks/template/solver.py             # Starter snapshot for new tasks
├── bench/
│   ├── suite.yaml                       # Bucket counts + workload loader
│   ├── workload.py                      # Generic case runner
│   └── workloads/my_task.py             # Example deterministic dataset
└── selfcomp/
    ├── configs/
    │   ├── context_system.txt           # Prompt version pin
    │   └── evolve.toml                  # Retention, guards, bandit knobs
    ├── engine/
    │   ├── evolve.py                    # Multi-phase orchestrator (no LLM)
    │   ├── bandit.py                    # UCB selector
    │   ├── guards.py                    # Static diff safety checks
    │   ├── contracts.py                 # Contract emitter
    │   ├── checkpoint.py                # Golden replay tagging
    │   └── gc_logs.py                   # Retention / compression helper
    ├── editors/                         # Deterministic AST/regex rewrites
    ├── logs/README.md                   # Runtime artifact storage (lineage)
    └── ui/dashboard.py                  # Streamlit lineage viewer
```

## Environment Setup (offline)

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Daily pruning/compression runs via `scripts/daily_maintenance.sh` (source `.venv` automatically). Schedule it with cron (`0 4 * * * /abs/path/scripts/daily_maintenance.sh`) or the provided systemd unit in the docs.

## Usage

1. **Auto-benchmark** via `bench/suite.yaml` to capture baseline contracts before candidate diffs run.
2. **Load the system prompt** in `SYSTEM_PROMPT.md` (pinned via `selfcomp/configs/context_system.txt`).
3. **Populate `TASK_TEMPLATE.md`** with the current metrics and `solver.py` snapshot.
4. **Generate K candidates** per generation using `engine/evolve.py` (rule-based editors only; LLM path disabled/offline) — each candidate records execution/model context under `selfcomp/logs/run_*`.
   ```
   source .venv/bin/activate
   python -m selfcomp.engine.evolve --gens 10
   ```
5. **GUARD → RUN → EVAL** automatically: guards enforce banned imports, lint/type gates, and diff format before tests execute.
6. **Bandit selection** (`engine/bandit.py`) decides which candidates graduate from micro tests to full/holdout suites.
7. **Accepted candidates** trigger checkpointing, contract emission, and lineage logging; use `streamlit run selfcomp/ui/dashboard.py` to visualize progress.

### Bench Workloads

- `bench/suite.yaml` names the bucket counts/weights and points to a loader function (e.g., `bench.workloads.my_task:load_cases`).
- Implement your real dataset/validator in `bench/workloads/` and update the loader path; no engine changes are needed because the runner pulls cases dynamically via the workload module.
- Each case must expose `{"input": ..., "oracle": callable}` for `bench/workload.run_case` to score correctness + runtime.

## Context Tracking

- **Execution context**: metrics, runtime stats, guard outcomes, and bucket identifiers are serialized per candidate under `selfcomp/logs`. Accepted entries persist forever; rejections obey the retention knobs in `evolve.toml` (`keep_rejected_days`, `keep_rejected_max`). Compression runs daily via `scripts/daily_maintenance.sh`.
- **Model interaction context**: prompt versions, seeds, diffs, and guard status are captured inside each `candidate.json`. With LLM disabled, only deterministic rule-based metadata is recorded; accepted prompts are retained indefinitely.
- **Derived context**: lineage edges live in `logs/lineage.jsonl`; contracts in `engine/contracts.py` encode parent/child, scores, safety proofs, and replay commands for each accepted generation. Use checkpoints for “golden replays”.

## Iterative Process

The orchestration loop now runs:

AUTO-BENCHMARK → SENSE → THINK → DIFF → GUARD → RUN → EVAL → BANDIT SELECT → CHECKPOINT → META-REFLECT → PRUNE/COOL

- **AUTO-BENCHMARK** primes micro/full test buckets.
- **Candidate pool + bandit** enables multiple deterministic diffs per generation with UCB-based exploration (no network calls).
- **Checkpointing + contracts** capture replayable state for accepted patches only.
- **Meta-reflection** activates after configurable patience to force paradigm shifts (algorithm swaps, heuristics, search-radius adjustments).
- **Prune/Cool** shrinks the diff radius or tightens guardrails after regressions to stabilize the search.

Follow this extended loop to achieve the “Context Engineering Level IV” behavior required for self-training runs.
