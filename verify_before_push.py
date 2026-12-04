"""
verify_before_push.py
Pre-push verification gate for Vastu Architect AI.
Runs pytest (excluding slow Playwright tests in --fast mode, or all tests in full mode)
and checks git secret hygiene + Next.js TypeScript build (if web_app exists in full mode).
"""

from __future__ import annotations

import pathlib
import subprocess
import sys


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent
    fast = "--fast" in sys.argv
    py = str(root / "venv" / "Scripts" / "python.exe")

    print("[verify_before_push] 1. Checking git secret hygiene...")
    sec = subprocess.check_output(
        ["git", "ls-files", ".env", ".streamlit/secrets.toml"],
        cwd=str(root),
        text=True,
    ).strip()
    if sec:
        print(f"ERROR: Secret files tracked in git: {sec}")
        return 1

    print(f"[verify_before_push] 2. Running pytest ({'fast' if fast else 'full'})...")
    cmd = [py, "-m", "pytest", "-q"]
    if fast:
        cmd.extend(["-m", "not playwright"])
    res = subprocess.run(cmd, cwd=str(root))
    if res.returncode != 0:
        print("ERROR: pytest failed.")
        return res.returncode

    if not fast and (root / "web_app" / "package.json").exists():
        print("[verify_before_push] 3. Running Next.js typecheck / build...")
        tsc = subprocess.run(
            ["npx", "tsc", "--noEmit"],
            cwd=str(root / "web_app"),
            shell=True,
        )
        if tsc.returncode != 0:
            print("ERROR: Next.js tsc --noEmit failed.")
            return tsc.returncode

    print("[verify_before_push] All checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
