#!/usr/bin/env python3
"""Run a command with a wall-clock timeout, terminating cleanly if exceeded."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="Watchdog wrapper for long runs.")
    parser.add_argument(
        "--max-seconds",
        type=float,
        default=12 * 3600,
        help="Maximum wall-clock seconds before the command is terminated (default 12h).",
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        default=["python", "-m", "selfcomp.engine.evolve", "--gens", "200"],
        help="Command to run (defaults to evolve 200 gens).",
    )
    args = parser.parse_args()
    if not args.command:
        parser.error("Provide a command or rely on the default evolve invocation.")

    start = time.time()
    try:
        proc = subprocess.Popen(args.command)
    except FileNotFoundError as exc:  # pragma: no cover
        print(f"Failed to launch command: {exc}", file=sys.stderr)
        return 1

    try:
        proc.wait(timeout=args.max_seconds)
        return proc.returncode or 0
    except subprocess.TimeoutExpired:
        print("Watchdog timeout reached; terminating command...", file=sys.stderr)
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
        return 124


if __name__ == "__main__":
    raise SystemExit(main())
