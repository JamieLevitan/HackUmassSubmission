"""Checkpoint management for accepted candidates."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Dict, Any


class Checkpointer:
    def __init__(self, project_root: Path, logs_root: Path):
        self.root = project_root / "selfcomp" / "checkpoints"
        self.root.mkdir(parents=True, exist_ok=True)
        self.logs_root = logs_root

    def save(self, gen: int, candidate: Dict[str, object]) -> Path:
        out = self.root / f"gen_{gen}"
        out.mkdir(parents=True, exist_ok=True)
        solver_src = self.logs_root / "accepted" / str(gen) / "solver.py"
        if solver_src.exists():
            shutil.copy2(solver_src, out / "solver.py")
        meta = {
            "candidate": candidate.get("strategy"),
            "diff_path": str((self.logs_root / "accepted" / str(gen) / "diff.patch")),
            "contract": str((self.logs_root / "accepted" / str(gen) / "contract.json")),
        }
        (out / "metadata.json").write_text(json.dumps(meta, indent=2))
        return out

    def replay(self, solver_path: Path, baseline_ms: float | None = None) -> Dict[str, Any]:
        from bench.runner import run_bucket

        full = run_bucket(solver_path, "full", baseline_ms=baseline_ms)
        holdout = run_bucket(solver_path, "holdout", baseline_ms=full["runtime_ms"])
        return {"full": full, "holdout": holdout}
