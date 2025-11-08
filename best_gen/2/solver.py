"""Baseline solver for contiguous subarray maximization.

The self-compiling agent receives this file plus performance metrics and
must emit unified diffs that improve runtime and/or accuracy without
violating the protocol constraints (no I/O, deterministic behavior, etc.).
"""

from typing import Sequence


def solve(nums: Sequence[int]) -> int:
    """Return the maximum sum over all contiguous subarrays using Kadane."""

    if not nums:
        return 0

    max_value = max(nums)
    if max_value <= 0:
        return max_value

    length = len(nums)
    best = current = nums[0]
    for idx in range(1, length):
        value = nums[idx]
        # Either extend the previous subarray or start fresh at this element.
        current = max(value, current + value)
        best = max(best, current)
    return best
