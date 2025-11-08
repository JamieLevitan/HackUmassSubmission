"""Benchmark runner built on workload cases."""

from __future__ import annotations

import importlib
import math
from pathlib import Path
from typing import Any, Dict, List

import yaml

from bench.workload import load_solve_fn, run_case

CFG = yaml.safe_load(Path("bench/suite.yaml").read_text())
_LOADER = None


def _get_loader():
    global _LOADER
    if _LOADER is None:
        module_path, func_name = CFG["workload"]["loader"].split(":")
        module = importlib.import_module(module_path)
        _LOADER = getattr(module, func_name)
    return _LOADER


def _fetch_cases(bucket: str, count: int) -> List[Dict[str, Any]]:
    loader = _get_loader()
    base_seed = CFG["workload"].get("seed", 0)
    offsets = {"micro": 0, "full": 1, "holdout": 2}
    seed = base_seed + offsets.get(bucket, 0)
    return list(loader(seed=seed, n=count))


def run_bucket(target_path: Path, bucket: str, baseline_ms: float | None = None) -> Dict[str, Any]:
    bucket_cfg = CFG["buckets"][bucket]
    count = bucket_cfg["count"]
    cases = _fetch_cases(bucket, count)
    solve = load_solve_fn(str(target_path))
    correct = 0
    runtime_ms = 0.0
    for case in cases:
        ok, dt = run_case(solve, case)
        correct += int(ok)
        runtime_ms += dt
    acc = correct / len(cases)
    baseline = baseline_ms or max(runtime_ms, 1.0)
    score = 1000 * acc - 100 * math.log2(runtime_ms / baseline + 1)
    return {"n": len(cases), "acc": acc, "runtime_ms": runtime_ms, "score": score, "bucket": bucket}


def auto_benchmark(target_path: Path) -> Dict[str, Any]:
    full = run_bucket(target_path, "full")
    micro = run_bucket(target_path, "micro", baseline_ms=full["runtime_ms"])
    holdout = run_bucket(target_path, "holdout", baseline_ms=full["runtime_ms"])
    return {"score": full["score"], "full": full, "micro": micro, "holdout": holdout}
