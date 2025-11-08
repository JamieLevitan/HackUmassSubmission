"""Redaction and compression helpers for prompts/logs."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

SEED_RE = re.compile(r"seed[s]?\s*:\s*\[.*?\]", re.IGNORECASE | re.DOTALL)


def redact(text: str) -> str:
    return SEED_RE.sub("seeds: [REDACTED]", text)


def redact_json(path: Path) -> None:
    try:
        data = json.loads(path.read_text())
    except Exception:
        path.write_text(redact(path.read_text()))
        return
    for key in ("prompt", "prompt_system", "prompt_user"):
        if key in data:
            data[key] = "[REDACTED]"
    path.write_text(json.dumps(data, indent=2))


def compress(path: Path) -> None:
    gz_path = path.with_suffix(path.suffix + ".gz")
    with gzip.open(gz_path, "wb") as fh:
        fh.write(path.read_bytes())
    path.unlink()
