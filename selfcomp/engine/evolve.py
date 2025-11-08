"""High-level orchestration loop for the self-compiling engine."""

from __future__ import annotations

import json
import tempfile
import time
from multiprocessing import Pool, cpu_count
from pathlib import Path
from time import perf_counter
from typing import Any, Dict, List, Tuple

from bench.runner import auto_benchmark, run_bucket
from selfcomp.editors.llm_diff import generate_llm_diff
from selfcomp.editors.ruleset import generate_rule_based_diffs
from selfcomp.engine.bandit import BanditUCB
from selfcomp.engine.checkpoint import Checkpointer
from selfcomp.engine.contracts import ContractBuilder
from selfcomp.engine.guards import GuardSuite
from selfcomp.engine.patcher import apply_unified_diff
from selfcomp.util import now_ts, read_toml, sha256

ROOT = Path(__file__).resolve().parents[2]
CFG = read_toml(ROOT / "selfcomp" / "configs" / "evolve.toml")
LOGS = ROOT / "selfcomp" / "logs" / f"run_{now_ts()}"
LOGS.mkdir(parents=True, exist_ok=True)
TARGET = ROOT / "core" / "solver.py"
STATE_PATH = LOGS / "last_gen.json"


def evolve(max_gens: int = 40) -> Dict[str, Any]:
    baseline = auto_benchmark(TARGET)
    (LOGS / "baseline.json").write_text(json.dumps(baseline, indent=2))
    best_score = baseline["score"]
    best_hash = sha256(TARGET.read_text())

    bandit = BanditUCB(CFG["bandit"].get("ucb_c", 1.25))
    guard_cfg = CFG["guards"]
    checkpointer = Checkpointer(ROOT, LOGS)
    use_llm = CFG.get("editors", {}).get("use_llm", False)

    state = _load_state()
    start_gen = state.get("last_completed_gen", 0) + 1

    try:
        for gen in range(start_gen, max_gens + 1):
            gen_start = perf_counter()
            print(f"[GEN {gen}] start", flush=True)
            code_text = TARGET.read_text()
            candidates: List[Tuple[str, str]] = []
            candidates.extend(generate_rule_based_diffs(code_text, k=CFG["bandit"].get("max_candidates_per_gen", 4)))
            if use_llm and len(candidates) < CFG["bandit"].get("max_candidates_per_gen", 4):
                llm_candidate = generate_llm_diff(code_text, baseline)
                if llm_candidate:
                    candidates.append(llm_candidate)

            pool_args = [
                (strategy, diff, code_text, str(TARGET), guard_cfg, baseline["full"]["runtime_ms"])
                for strategy, diff in candidates
            ]
            pool_size = max(1, min(4, cpu_count() - 1))
            scored: List[Dict[str, Any]] = []
            with Pool(processes=pool_size) as pool:
                for result in pool.map(_micro_eval_task, pool_args):
                    if not result.get("ok"):
                        _log_candidate(gen, result.get("strategy", "unknown"), result.get("diff", ""), result.get("guard", {}), stage="guard")
                        continue
                    scored.append(
                        {
                            "gen": gen,
                            "strategy": result["strategy"],
                            "diff": result["diff"],
                            "guard": result["guard"],
                            "micro": result["micro"],
                            "candidate_hash": result["candidate_hash"],
                        }
                    )

            selected = bandit.select(scored, key="micro.score", k=CFG["bandit"].get("select_k", 2))
            accepted = None
            for record in selected:
                with tempfile.TemporaryDirectory() as td:
                    new_solver = Path(td) / "solver.py"
                    patched = apply_unified_diff(code_text, record["diff"])
                    new_solver.write_text(patched)
                    full = run_bucket(new_solver, bucket="full", baseline_ms=baseline["full"]["runtime_ms"])
                    holdout = run_bucket(new_solver, bucket="holdout", baseline_ms=baseline["full"]["runtime_ms"])
                    record.update({"full": full, "holdout": holdout})
                    contract_builder = ContractBuilder(baseline=baseline, candidate=record)
                    contract = contract_builder.finalize()
                    record["contract"] = contract
                    _log_candidate(gen, record["strategy"], record["diff"], record, stage="eval")
                    if contract["accept"]:
                        TARGET.write_text(patched)
                        best_score = contract["score"]["candidate"]
                        best_hash = record["candidate_hash"]
                        accepted = record
                        out_dir = LOGS / "accepted" / str(gen)
                        out_dir.mkdir(parents=True, exist_ok=True)
                        (out_dir / "solver.py").write_text(patched)
                        ContractBuilder.write(contract, out_dir, record["diff"])
                        checkpoint_dir = checkpointer.save(gen, record)
                        record["replay"] = checkpointer.replay(checkpoint_dir / "solver.py", baseline["full"]["runtime_ms"])
                        break
            if not accepted:
                state["last_completed_gen"] = gen
                _write_state(state)
                elapsed = perf_counter() - gen_start
                print(f"[GEN {gen}] end  |  Δt={elapsed:.1f}s  |  best={best_score:.2f}", flush=True)
                continue
            state["last_completed_gen"] = gen
            _write_state(state)
            elapsed = perf_counter() - gen_start
            print(f"[GEN {gen}] end  |  Δt={elapsed:.1f}s  |  best={best_score:.2f}", flush=True)
    except Exception as exc:
        state["last_error"] = str(exc)
        _write_state(state)
        raise
    return {"best_score": best_score, "best_hash": best_hash}


def _log_candidate(gen: int, strategy: str, diff: str, payload: Dict[str, Any], stage: str) -> None:
    candidate_dir = LOGS / "candidates"
    candidate_dir.mkdir(exist_ok=True)
    blob = {"gen": gen, "strategy": strategy, "stage": stage, "diff": diff, "payload": payload}
    fname = candidate_dir / f"{gen}_{int(time.time() * 1000)}.json"
    fname.write_text(json.dumps(blob, indent=2))


def _micro_eval_task(args: Tuple[str, str, str, str, Dict[str, Any], float]) -> Dict[str, Any]:
    strategy, diff, base_code, target_path, guard_cfg, baseline_ms = args
    guards = GuardSuite(guard_cfg)
    guard_res = guards.run(diff, file_path=target_path)
    if not guard_res["ok"]:
        return {"ok": False, "strategy": strategy, "guard": guard_res, "diff": diff}
    try:
        patched = apply_unified_diff(base_code, diff)
    except Exception as err:  # pragma: no cover
        guard_res.setdefault("reasons", []).append(f"apply_fail:{err}")
        return {"ok": False, "strategy": strategy, "guard": guard_res, "diff": diff}
    with tempfile.TemporaryDirectory() as td:
        temp_solver = Path(td) / "solver.py"
        temp_solver.write_text(patched)
        micro = run_bucket(temp_solver, bucket="micro", baseline_ms=baseline_ms)
    return {
        "ok": True,
        "strategy": strategy,
        "diff": diff,
        "guard": guard_res,
        "micro": micro,
        "candidate_hash": sha256(patched),
    }


def _load_state() -> Dict[str, Any]:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text())
    except json.JSONDecodeError:
        return {}


def _write_state(state: Dict[str, Any]) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run the self-compiling evolution loop.")
    parser.add_argument("--gens", type=int, default=40, help="Number of generations to run.")
    args = parser.parse_args()
    evolve(max_gens=args.gens)
