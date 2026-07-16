from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

import yaml
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def walk(value: Any, path: str = "$") -> Iterator[tuple[Any, str]]:
    yield value, path
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, f"{path}[{index}]")


def digest(paths: list[Path]) -> str:
    result = hashlib.sha256()
    for path in sorted(paths):
        result.update(path.name.encode())
        result.update(b"\0")
        result.update(path.read_bytes())
        result.update(b"\0")
    return result.hexdigest()


def is_status_node(node: dict[str, Any]) -> bool:
    return any(
        key in node
        for key in ("verified", "needs_confirmation", "approved_for_cv")
    )


def validate_record(
    node: dict[str, Any],
    label: str,
    source_ids: set[str],
    errors: list[str],
) -> None:
    required = (
        "id",
        "verified",
        "needs_confirmation",
        "approved_for_cv",
        "source_ids",
        "confidentiality",
    )
    for key in required:
        if key not in node:
            errors.append(f"{label}: missing {key}")
    if any(key not in node for key in required):
        return
    verified = node["verified"]
    needs = node["needs_confirmation"]
    approved = node["approved_for_cv"]
    if not all(isinstance(value, bool) for value in (verified, needs, approved)):
        errors.append(f"{label}: verification fields must be booleans")
    elif verified == needs:
        errors.append(f"{label}: verified and needs_confirmation must be opposites")
    elif approved and not verified:
        errors.append(f"{label}: approved_for_cv requires verified=true")
    if node["confidentiality"] not in {"public", "internal", "confidential"}:
        errors.append(f"{label}: invalid confidentiality")
    if approved and node["confidentiality"] != "public":
        errors.append(f"{label}: non-public records cannot be approved for CV use")
    refs = node["source_ids"]
    if not isinstance(refs, list) or not refs or not all(isinstance(x, str) for x in refs):
        errors.append(f"{label}: source_ids must be a non-empty list of strings")
    else:
        for ref in refs:
            if ref not in source_ids:
                errors.append(f"{label}: unknown source ID {ref!r}")
    if any(node.get(flag) is True for flag in ("superseded", "duplicate", "exclude_from_cv")):
        if approved:
            errors.append(f"{label}: excluded/superseded/duplicate records cannot be approved")
    measurement = node.get("measurement")
    if measurement is not None:
        if not isinstance(measurement, dict):
            errors.append(f"{label}: measurement must be a mapping")
        else:
            for key in ("value", "context", "limitations", "approved_wording"):
                value = measurement.get(key)
                if value is None or (isinstance(value, str) and not value.strip()):
                    errors.append(f"{label}: measurement.{key} is required")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate canonical profile YAML files.")
    parser.add_argument(
        "profile_dir",
        nargs="?",
        type=Path,
        default=ROOT / "profile",
    )
    args = parser.parse_args()
    profile_dir = args.profile_dir.resolve()
    yaml_files = sorted(profile_dir.glob("*.yaml"))
    if not yaml_files:
        print(f"ERROR: no YAML files found in {profile_dir}", file=sys.stderr)
        return 1

    schema = yaml.safe_load((ROOT / "schemas" / "profile.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    documents: dict[Path, Any] = {}
    errors: list[str] = []
    for path in yaml_files:
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            errors.append(f"{path.name}: invalid YAML: {exc}")
            continue
        documents[path] = document
        for issue in validator.iter_errors(document):
            location = "/".join(str(part) for part in issue.absolute_path)
            errors.append(f"{path.name}/{location}: {issue.message}")

    source_ids: set[str] = set()
    for path, document in documents.items():
        if not isinstance(document, dict):
            continue
        for index, source in enumerate(document.get("sources", [])):
            if not isinstance(source, dict):
                errors.append(f"{path.name}.sources[{index}]: expected mapping")
                continue
            source_id = source.get("id")
            if not isinstance(source_id, str) or not source_id:
                errors.append(f"{path.name}.sources[{index}]: invalid source id")
            elif source_id in source_ids:
                errors.append(f"duplicate source ID: {source_id}")
            else:
                source_ids.add(source_id)
            raw = source.get("path")
            if isinstance(raw, str):
                pure = PurePosixPath(raw)
                if pure.is_absolute() or ".." in pure.parts or "\\" in raw:
                    errors.append(f"{path.name}.sources[{index}]: path must be safe and relative")
                else:
                    resolved = (ROOT / Path(*pure.parts)).resolve()
                    try:
                        resolved.relative_to(ROOT)
                    except ValueError:
                        errors.append(f"{path.name}.sources[{index}]: path escapes repository")
                    else:
                        if not resolved.is_file():
                            errors.append(f"{path.name}.sources[{index}]: source file not found")
                        expected = source.get("sha256")
                        if resolved.is_file() and isinstance(expected, str):
                            actual = hashlib.sha256(resolved.read_bytes()).hexdigest()
                            if actual.lower() != expected.lower():
                                errors.append(f"{path.name}.sources[{index}]: SHA-256 mismatch")

    ids: dict[str, str] = {}
    for path, document in documents.items():
        for node, location in walk(document, path.name):
            if not isinstance(node, dict):
                continue
            node_id = node.get("id")
            if isinstance(node_id, str):
                if node_id in ids:
                    errors.append(f"duplicate ID {node_id!r}: {ids[node_id]} and {location}")
                else:
                    ids[node_id] = location
            if is_status_node(node):
                validate_record(node, location, source_ids, errors)

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Profile validation failed: {len(errors)} error(s).", file=sys.stderr)
        return 1
    print(
        f"Profile validation passed: {len(yaml_files)} YAML file(s), "
        f"{len(ids)} unique record/claim ID(s), {len(source_ids)} source(s)."
    )
    print(f"Profile digest: {digest(yaml_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
