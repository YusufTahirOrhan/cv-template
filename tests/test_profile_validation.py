from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_blank_profile_is_valid() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_profile.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
