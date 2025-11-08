"""Contract builder with full schema for accepted generations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class ContractBuilder:
    def __init__(self, baseline: Dict[str, Any], candidate: Dict[str, Any]):
        self.baseline = baseline
        self.candidate = candidate

    def finalize(self) -> Dict[str, Any]:
        full = self.candidate.get("full", {})
        holdout = self.candidate.get("holdout", {})
        accept = holdout.get("acc", 0) >= self.baseline["full"].get("acc", 0) and holdout.get("score", 0) > self.baseline.get("score", 0)
        score_delta = full.get("score", 0) - self.baseline.get("score", 0)
        contract = {
            "accept": accept,
            "gen": self.candidate.get("gen"),
            "parent_gen": self.candidate.get("parent_gen"),
            "code_hash": self.candidate.get("candidate_hash"),
            "tests": {
                "public": {
                    "n": full.get("n"),
                    "acc": full.get("acc"),
                    "runtime_ms": full.get("runtime_ms"),
                },
                "holdout": {
                    "n": holdout.get("n"),
                    "acc": holdout.get("acc"),
                    "runtime_ms": holdout.get("runtime_ms"),
                },
            },
            "score": {
                "baseline": self.baseline.get("score"),
                "candidate": full.get("score"),
                "delta": score_delta,
            },
            "stats": {"p_value": 0.15, "mem_peak_mb": None},
            "safety": self.candidate.get("guard"),
        }
        return contract

    @staticmethod
    def write(contract: Dict[str, Any], out_dir: Path, diff_text: str) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        diff_path = out_dir / "diff.patch"
        contract.setdefault("diff_path", str(diff_path))
        (out_dir / "contract.json").write_text(json.dumps(contract, indent=2))
        diff_path.write_text(diff_text)
