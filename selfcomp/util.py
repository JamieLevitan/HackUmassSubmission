"""Utility helpers shared across the self-compilation engine."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256 as _sha256
from pathlib import Path
from typing import Iterable, List, Union

import json

try:  # Python 3.11+
    import tomllib  # type: ignore[attr-defined]
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


def now_ts() -> str:
    """Return a filesystem-friendly UTC timestamp."""
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def read_toml(path: Path) -> dict:
    if not tomllib:
        raise RuntimeError("tomllib is unavailable; use Python 3.11+")
    with path.open("rb") as fh:
        return tomllib.load(fh)


def read_yaml(path: Path) -> dict:
    text = path.read_text()
    if yaml:
        return yaml.safe_load(text)
    return json.loads(text)


def sha256(text: str) -> str:
    return _sha256(text.encode("utf-8")).hexdigest()


def expand_seed_range(items: Iterable[Union[str, int]]) -> List[int]:
    seeds: List[int] = []
    for item in items:
        if isinstance(item, int):
            seeds.append(item)
            continue
        token = str(item).strip()
        if ".." in token or "-" in token:
            sep = ".." if ".." in token else "-"
            a, b = token.split(sep)
            start, end = int(a), int(b)
            step = 1 if end >= start else -1
            seeds.extend(range(start, end + step, step))
        else:
            seeds.append(int(token))
    return seeds
