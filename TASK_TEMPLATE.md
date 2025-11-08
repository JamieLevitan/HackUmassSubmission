# Task Injection Template (Filled Baseline)

Copy the block below as the user message immediately after loading `SYSTEM_PROMPT.md`. Update metrics/code before each new generation if they change.

```
TASK_SUMMARY:
Improve the contiguous subarray maximization solver by reducing runtime (ideally to O(n)) while preserving correctness and deterministic behavior.

CURRENT_METRICS:
  Accuracy: 1.0
  Runtime_ms: 10.425
  Score: 648.6

SOURCE_FILE (solver.py):
```python
"""Baseline solver for contiguous subarray maximization.

The self-compiling agent receives this file plus performance metrics and
must emit unified diffs that improve runtime and/or accuracy without
violating the protocol constraints (no I/O, deterministic behavior, etc.).
"""

from typing import Sequence


def solve(nums: Sequence[int]) -> int:
    """Return the maximum sum over all contiguous subarrays.

    This baseline uses an O(n^2) window expansion strategy to leave
    headroom for future optimized diffs (e.g., Kadane's algorithm).
    """

    if not nums:
        return 0

    best = nums[0]
    for start in range(len(nums)):
        subtotal = 0
        for end in range(start, len(nums)):
            subtotal += nums[end]
            if subtotal > best:
                best = subtotal
    return best
```
```

*Metrics measured on a 600-element random integer array (seed=0); adjust these numbers when you re-run benchmarks in your target environment.*
