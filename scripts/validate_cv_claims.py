from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterator

import yaml
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def walk_nodes(value: Any) -> Iterator[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_nodes(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_nodes(child)


def escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def factual_leaves(value: Any, pointer: str) -> Iterator[tuple[str, Any]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield from factual_leaves(child, f"{pointer}/{escape(str(key))}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from factual_leaves(child, f"{pointer}/{index}")
    elif isinstance(value, (str, int, float)) and value != "":
        yield pointer, value


def resolve(document: Any, pointer: str) -> Any:
    current = document
    for raw in pointer.lstrip("/").split("/") if pointer else []:
        token = raw.replace("~1", "/").replace("~0", "~")
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current


def eligible(node: dict[str, Any]) -> bool:
    return (
        node.get("verified") is True
        and node.get("needs_confirmation") is False
        and node.get("approved_for_cv") is True
        and node.get("confidentiality") == "public"
        and not any(node.get(flag) is True for flag in ("superseded", "duplicate", "exclude_from_cv"))
        and isinstance(node.get("source_ids"), list)
        and bool(node["source_ids"])
    )


def load_records(data: dict[str, Any], profile_dir: Path) -> dict[str, dict[str, Any]]:
    if data.get("is_example") is True:
        files = [ROOT / "templates" / "examples" / "example-profile.yaml"]
    else:
        files = sorted(profile_dir.glob("*.yaml"))
    records: dict[str, dict[str, Any]] = {}
    for path in files:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        for node in walk_nodes(document):
            node_id = node.get("id")
            if isinstance(node_id, str) and "verified" in node:
                if node_id in records:
                    raise ValueError(f"duplicate profile ID: {node_id}")
                records[node_id] = node
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate CV claim eligibility and traceability.")
    parser.add_argument("cv_data", type=Path)
    parser.add_argument("--profile-dir", type=Path, default=ROOT / "profile")
    args = parser.parse_args()
    data_path = args.cv_data.resolve()
    errors: list[str] = []
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: invalid CV data: {exc}", file=sys.stderr)
        return 1

    schema = json.loads((ROOT / "schemas" / "cv-data.schema.json").read_text(encoding="utf-8"))
    for issue in Draft202012Validator(schema).iter_errors(data):
        location = "/".join(str(part) for part in issue.absolute_path)
        errors.append(f"schema/{location}: {issue.message}")
    try:
        records = load_records(data, args.profile_dir.resolve())
    except (OSError, yaml.YAMLError, ValueError) as exc:
        errors.append(str(exc))
        records = {}

    trace_map: dict[str, dict[str, Any]] = {}
    for index, entry in enumerate(data.get("traceability", [])):
        pointer = entry.get("pointer")
        if not isinstance(pointer, str):
            errors.append(f"traceability[{index}]: invalid pointer")
            continue
        if pointer in trace_map:
            errors.append(f"traceability[{index}]: duplicate pointer {pointer}")
        trace_map[pointer] = entry
        try:
            resolve(data, pointer)
        except (KeyError, IndexError, ValueError):
            errors.append(f"traceability[{index}]: stale pointer {pointer}")

    layout = data.get("layout", {})
    roots = ["/person", "/experience", "/education", "/skills"]
    if layout.get("show_summary") and data.get("summary"):
        roots.append("/summary")
    if layout.get("show_academic_projects"):
        roots.append("/projects")
    if layout.get("show_coursework"):
        roots.append("/coursework")
    if layout.get("show_languages"):
        roots.append("/languages")

    for root in roots:
        try:
            root_value = resolve(data, root)
        except (KeyError, IndexError, ValueError):
            continue
        for pointer, value in factual_leaves(root_value, root):
            entry = trace_map.get(pointer)
            if entry is None:
                errors.append(f"missing traceability for factual leaf {pointer}")
                continue
            origin = entry.get("origin", "profile")
            ids = entry.get("profile_ids", [])
            if origin == "job_target":
                if pointer != "/person/headline":
                    errors.append(f"{pointer}: job_target is allowed only for the headline")
                if ids:
                    errors.append(f"{pointer}: job_target must not include profile IDs")
                continue
            if not isinstance(ids, list) or not ids:
                errors.append(f"{pointer}: profile traceability requires profile_ids")
                continue
            for node_id in ids:
                node = records.get(node_id)
                if node is None:
                    errors.append(f"{pointer}: unknown profile ID {node_id!r}")
                    continue
                if not eligible(node):
                    errors.append(f"{pointer}: profile ID {node_id!r} is not CV-eligible")
                measurement = node.get("measurement")
                if isinstance(measurement, dict):
                    approved = measurement.get("approved_wording")
                    limitations = measurement.get("limitations")
                    if not approved or not limitations or value != approved:
                        errors.append(
                            f"{pointer}: measured claim must equal approved wording and retain limitations"
                        )

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"CV claim validation failed: {len(errors)} error(s).", file=sys.stderr)
        return 1
    print(f"CV claim validation passed: {len(trace_map)} traced factual leaf/leaves.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
