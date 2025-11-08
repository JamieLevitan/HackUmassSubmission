"""UCB1 bandit selector for multi-candidate evaluation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ArmStats:
    pulls: int = 0
    value: float = 0.0


class BanditUCB:
    def __init__(self, exploration_c: float = 1.25):
        self.c = exploration_c
        self.stats: Dict[str, ArmStats] = {}
        self.total = 0

    def select(self, candidates: List[dict], key: str, k: int = 1) -> List[dict]:
        if not candidates:
            return []
        scored = []
        for candidate in candidates:
            arm = candidate.get("strategy", "default")
            stats = self.stats.setdefault(arm, ArmStats())
            metric = self._extract(candidate, key)
            exploration = math.sqrt((2 * math.log(self.total + 1)) / (stats.pulls + 1))
            scored.append((metric + self.c * exploration, candidate, arm))
        scored.sort(key=lambda item: item[0], reverse=True)
        picked = []
        for _, candidate, arm in scored[:k]:
            metric = self._extract(candidate, key)
            stats = self.stats.setdefault(arm, ArmStats())
            stats.pulls += 1
            stats.value += (metric - stats.value) / stats.pulls
            self.total += 1
            picked.append(candidate)
        return picked

    @staticmethod
    def _extract(obj: dict, dotted: str) -> float:
        cur: object = obj
        for part in dotted.split('.'):
            if isinstance(cur, dict):
                cur = cur.get(part)
            else:
                cur = None
            if cur is None:
                break
        return float(cur) if cur is not None else 0.0
