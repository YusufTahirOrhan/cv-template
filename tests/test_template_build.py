from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]


def test_fictional_english_template_builds() -> None:
    typst = os.environ.get("TYPST_BIN")
    if not typst or not Path(typst).is_file():
        pytest.skip("TYPST_BIN is not configured")
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "build_cv.py"),
            "--language",
            "en",
            "--data",
            "jobs/example-company-role/cv-data-en.json",
            "--approved",
            "--typst",
            typst,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(PdfReader(ROOT / "outputs" / "example-company-role" / "cv-en.pdf").pages) == 2
