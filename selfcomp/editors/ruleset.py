"""Deterministic rewrite rules that emit candidate diffs without LLMs."""

from __future__ import annotations

import difflib
import re
from typing import Callable, List, Tuple


Transform = Callable[[str], str]


def generate_rule_based_diffs(code: str, k: int = 6) -> List[Tuple[str, str]]:
    transforms: List[Tuple[str, Transform]] = [
        ("AST:replace_list_membership_with_set", _replace_list_membership_with_set),
        ("AST:short_circuit_impossible_cases", _short_circuit_impossible_cases),
        ("AST:use_heapq_for_open_list", _use_heapq_for_open_list),
        ("AST:memoize_pure_helpers", _memoize_pure_helpers),
        ("AST:hoist_invariants", _hoist_invariants),
        ("AST:switch_to_bidirectional_search", _switch_to_bidirectional_search),
        ("AST:introduce_admissible_heuristic", _introduce_admissible_heuristic),
        ("AST:inline_small_wrappers", _inline_small_wrappers),
    ]
    diffs: List[Tuple[str, str]] = []
    snapshot = code
    for tag, transform in transforms:
        if len(diffs) >= k:
            break
        new_code = transform(snapshot)
        if new_code and new_code != snapshot:
            diffs.append((tag, _to_unified_diff("solver.py", snapshot, new_code)))
            snapshot = new_code
    return diffs


def _replace_list_membership_with_set(src: str) -> str:
    if "visited = []" not in src:
        return src
    updated = src
    updated = updated.replace("visited = []", "visited = set()")
    updated = re.sub(r"visited\.append\((.+?)\)", r"visited.add(\1)", updated)
    updated = re.sub(r"if\s+([^:]+?)\s+in\s+visited\b", r"if \1 in visited", updated)
    return updated


def _short_circuit_impossible_cases(src: str) -> str:
    if "max_value = max(nums)" in src or "solve(nums" not in src:
        return src
    pattern = "if not nums:\n        return 0\n\n"
    if pattern not in src:
        return src
    insertion = (
        pattern
        + "    max_value = max(nums)\n"
        + "    if max_value <= 0:\n        return max_value\n\n"
    )
    return src.replace(pattern, insertion, 1)


def _use_heapq_for_open_list(src: str) -> str:
    if "frontier" not in src:
        return src
    updated = src
    if "import heapq" not in updated:
        updated = "import heapq\n" + updated
    updated = re.sub(r"frontier\s*=\s*deque\\(\\)", "frontier = []", updated)
    updated = re.sub(r"frontier\\.append\\((.+?)\)", r"heapq.heappush(frontier, (\1))", updated)
    updated = re.sub(r"frontier\\.pop\\(\\)", "heapq.heappop(frontier)", updated)
    return updated


def _memoize_pure_helpers(src: str) -> str:
    targets = ("heuristic", "cost", "score_fn")
    if not any(f"def {name}(" in src for name in targets):
        return src
    updated = src
    if "from functools import lru_cache" not in updated:
        updated = "from functools import lru_cache\n" + updated
    lines = updated.splitlines()
    changed = False
    for idx, line in enumerate(list(lines)):
        stripped = line.lstrip()
        for name in targets:
            signature = f"def {name}("
            if stripped.startswith(signature):
                prev = lines[idx - 1].strip() if idx > 0 else ""
                if prev.startswith("@lru_cache"):
                    break
                indent = line[: len(line) - len(stripped)]
                lines.insert(idx, f"{indent}@lru_cache(None)")
                changed = True
                break
    return "\n".join(lines) if changed else src


def _hoist_invariants(src: str) -> str:
    if "length = len(nums)" in src:
        return src
    anchor = "    best = current = nums[0]\n"
    if anchor not in src:
        return src
    updated = src.replace(anchor, "    length = len(nums)\n" + anchor, 1)
    updated = updated.replace(
        "    for value in nums[1:]:\n",
        "    for idx in range(1, length):\n        value = nums[idx]\n",
        1,
    )
    return updated


def _switch_to_bidirectional_search(src: str) -> str:
    if "frontier" not in src or "other_frontier" in src:
        return src
    updated = src
    updated = updated.replace(
        "frontier = []",
        "frontier = []\n    other_frontier = []",
        1,
    )
    return updated


def _introduce_admissible_heuristic(src: str) -> str:
    if "remaining_after = [0] * length" in src or "length = len(nums)" not in src:
        return src
    anchor = "    best = current = nums[0]\n"
    if anchor not in src:
        return src
    block = (
        anchor
        + "    remaining_after = [0] * length\n"
        + "    future = 0\n"
        + "    for idx in range(length - 1, 0, -1):\n"
        + "        future = max(0, future + nums[idx])\n"
        + "        remaining_after[idx - 1] = future\n"
    )
    updated = src.replace(anchor, block, 1)
    loop_line = "        best = max(best, current)\n"
    if loop_line in updated and "remaining_after" in updated:
        loop_line_replacement = loop_line + "        if current + remaining_after[idx] <= best:\n            break\n"
        updated = updated.replace(loop_line, loop_line_replacement, 1)
    return updated


def _inline_small_wrappers(src: str) -> str:
    if "def _update_state" in src:
        return src
    pattern = "    current = max(value, current + value)\n"
    if pattern not in src:
        return src
    helper = (
        "\n\n"
        "def _update_state(current: int, value: int) -> int:\n"
        "    return value if value > current + value else current + value\n"
    )
    updated = src + helper
    updated = updated.replace(pattern, "    current = _update_state(current, value)\n", 1)
    return updated


def _to_unified_diff(fname: str, old: str, new: str) -> str:
    diff = difflib.unified_diff(old.splitlines(), new.splitlines(), fromfile=fname, tofile=fname, lineterm="")
    return "\n".join(diff)
