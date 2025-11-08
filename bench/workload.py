"""Workload harness utilities for benchmark buckets."""

from __future__ import annotations

import importlib.util
import time
from typing import Any, Callable, Dict, Tuple


def load_solve_fn(path: str) -> Callable[[Any], Any]:
    spec = importlib.util.spec_from_file_location("solver", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to import solver from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "solve"):
        raise AttributeError("Expected solve() in solver module")
    return module.solve  # type: ignore[return-value]


def run_case(solve: Callable[[Any], Any], case: Dict[str, Any]) -> Tuple[bool, float]:
    """Execute one case returning (is_correct, elapsed_ms)."""

    t0 = time.perf_counter()
    output = solve(case["input"])
    elapsed_ms = (time.perf_counter() - t0) * 1000
    oracle = case["oracle"]
    ok = oracle(output)
    return bool(ok), float(elapsed_ms)
