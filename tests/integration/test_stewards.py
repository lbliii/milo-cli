"""Generated steward maps stay current and inside the line and byte budgets."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_steward_maps_match_the_manifest_and_coverage() -> None:
    check = subprocess.run(
        [sys.executable, str(ROOT / ".stewards" / "project.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert check.returncode == 0, check.stdout + check.stderr
    verify = subprocess.run(
        [sys.executable, str(ROOT / ".stewards" / "verify.py"), "--coverage"],
        cwd=ROOT,
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert verify.returncode == 0, verify.stdout + verify.stderr
