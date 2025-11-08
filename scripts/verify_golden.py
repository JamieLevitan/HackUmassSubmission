#!/usr/bin/env python3
"""Re-run checkpoints to confirm deterministic performance."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict

from bench.runner import run_bucket

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKPOINTS = REPO_ROOT / "selfcomp" / "checkpoints"


def verify_checkpoint(gen: int) -> Dict[str, object]:
    solver_path = CHECKPOINTS / f"gen_{gen}" / "solver.py"
    if not solver_path.exists():
        raise FileNotFoundError(f"Checkpoint solver missing: {solver_path}")
    full = run_bucket(solver_path, "full")
    holdout = run_bucket(solver_path, "holdout", baseline_ms=full["runtime_ms"])
    return {"gen": gen, "full": full, "holdout": holdout}


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay accepted checkpoints.")
    parser.add_argument("gens", nargs="*", type=int, help="Specific generation IDs to replay.")
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Verify only the latest checkpoint if no gens are provided.",
    )
    args = parser.parse_args()

    targets = args.gens
    if not targets:
        if args.latest:
            gens = sorted(int(p.name.split("_")[1]) for p in CHECKPOINTS.glob("gen_*"))
            if not gens:
                raise SystemExit("No checkpoints found.")
            targets = [gens[-1]]
        else:
            targets = sorted(int(p.name.split("_")[1]) for p in CHECKPOINTS.glob("gen_*"))
            if not targets:
                raise SystemExit("No checkpoints found.")

    results = [verify_checkpoint(gen) for gen in targets]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
