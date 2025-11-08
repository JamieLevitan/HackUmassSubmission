"""Retention and compression helper for candidate logs."""

from __future__ import annotations

import gzip
import time
from pathlib import Path


def prune_and_compress(log_root: Path, keep_days: int = 3, max_candidates: int = 1000) -> None:
    cutoff = keep_days * 86400
    for run_dir in sorted(log_root.glob("run_*")):
        cand_dir = run_dir / "candidates"
        if not cand_dir.exists():
            continue
        files = sorted(cand_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files[max_candidates:]:
            path.unlink(missing_ok=True)
        now = time.time()
        for path in files:
            if now - path.stat().st_mtime > cutoff:
                path.unlink(missing_ok=True)
        for payload in run_dir.glob("**/*.json"):
            if payload.stat().st_size > 200_000:
                gz_path = payload.with_suffix(payload.suffix + ".gz")
                with gzip.open(gz_path, "wb") as fh:
                    fh.write(payload.read_bytes())
                payload.unlink()


if __name__ == "__main__":
    prune_and_compress(Path("selfcomp/logs"))
