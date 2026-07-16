from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_cv_claims", ROOT / "scripts" / "validate_cv_claims.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def test_eligible_claim_requires_all_gates() -> None:
    valid = {
        "verified": True,
        "needs_confirmation": False,
        "approved_for_cv": True,
        "confidentiality": "public",
        "source_ids": ["source"],
    }
    assert MODULE.eligible(valid)
    for key, value in (
        ("verified", False),
        ("needs_confirmation", True),
        ("approved_for_cv", False),
        ("confidentiality", "confidential"),
        ("source_ids", []),
    ):
        candidate = dict(valid)
        candidate[key] = value
        assert not MODULE.eligible(candidate)
    excluded = dict(valid, exclude_from_cv=True)
    assert not MODULE.eligible(excluded)
