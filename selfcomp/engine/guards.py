"""Guard suite that enforces banned patterns and static checks."""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List

from .patcher import apply_unified_diff


class GuardSuite:
    def __init__(self, cfg: Dict[str, object]):
        self.cfg = cfg
        self.ban = re.compile(cfg.get("ban_regex", "")) if cfg.get("ban_regex") else None

    def run(self, diff_text: str, file_path: str) -> Dict[str, object]:
        reasons: List[str] = []
        if not diff_text.strip():
            return {"ok": False, "reasons": ["empty_diff"]}
        if not diff_text.startswith("---"):
            return {"ok": False, "reasons": ["missing_header"]}
        if self.ban and self.ban.search(diff_text):
            reasons.append("banned_imports_regex")

        base = Path(file_path).read_text()
        try:
            new_code = apply_unified_diff(base, diff_text)
        except Exception:
            return {"ok": False, "reasons": ["invalid_diff"]}

        with tempfile.TemporaryDirectory() as tmp:
            temp_file = Path(tmp) / Path(file_path).name
            temp_file.write_text(new_code)
            self._run_if_enabled(["black", "--quiet", str(temp_file)], reasons, "fmt", cfg_key="fmt")
            self._run_if_enabled(["ruff", "check", "--fix", str(temp_file)], reasons, "lint", cfg_key="lint")
            self._run_if_enabled([
                "mypy",
                "--hide-error-context",
                "--no-color-output",
                str(temp_file),
            ], reasons, "type", cfg_key="typecheck")
        ok = not any(reason.endswith("_fail") for reason in reasons) and "banned_imports_regex" not in reasons
        return {"ok": ok, "reasons": reasons}

    def _run_if_enabled(self, cmd: List[str], reasons: List[str], tag: str, cfg_key: str) -> None:
        if not self.cfg.get(cfg_key, True):
            return
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
            if res.returncode != 0:
                reasons.append(f"{tag}_fail")
        except Exception:
            reasons.append(f"{tag}_fail")
