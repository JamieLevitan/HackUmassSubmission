"""Deterministic contiguous-subarray workload generator."""

from __future__ import annotations

import random
from typing import Any, Callable, Dict, Generator, List


def kadane(nums: List[int]) -> int:
    if not nums:
        return 0
    best = current = nums[0]
    for value in nums[1:]:
        current = value if value > current + value else current + value
        if current > best:
            best = current
    return best


def load_cases(seed: int = 0, n: int = 600) -> Generator[Dict[str, Any], None, None]:
    rng = random.Random(seed)
    for _ in range(n):
        length = rng.randrange(256, 1024)
        arr = [rng.randrange(-1000, 1000) for _ in range(length)]
        best = kadane(arr)

        def oracle(result: Any, target=best) -> bool:
            return result == target

        yield {"input": arr, "oracle": oracle}
