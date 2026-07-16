from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "privacy_scan", ROOT / "scripts" / "privacy_scan.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def test_fictional_allowlist_passes() -> None:
    assert not MODULE.scan_text(
        "fixture", "Example Candidate candidate@example.com https://example.com"
    )


def test_private_patterns_are_reported() -> None:
    private_email = "person" + "@" + "private.invalid"
    private_social = "https://" + "github.com/" + "private-user"
    findings = MODULE.scan_text(
        "fixture", private_email + " " + private_social
    )
    assert any("email" in finding for finding in findings)
    assert any("social-profile-url" in finding for finding in findings)
