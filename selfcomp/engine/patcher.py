"""Utilities for applying unified diffs using git apply."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path


def apply_unified_diff(old_text: str, diff_text: str) -> str:
    if not diff_text.strip().startswith("---"):
        raise ValueError("Diff missing header")
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_dir = Path(tmpdir)
        target = temp_dir / "solver.py"
        target.write_text(old_text)
        patch_path = temp_dir / "candidate.diff"
        patch_path.write_text(diff_text)
        for args in (("--check",), tuple()):
            try:
                subprocess.run(
                    ["git", "apply", *args, str(patch_path)],
                    check=True,
                    capture_output=True,
                    text=True,
                    cwd=temp_dir,
                )
            except subprocess.CalledProcessError as exc:
                raise ValueError(f"git apply failed: {exc.stderr or exc.stdout}") from exc
        return target.read_text()
