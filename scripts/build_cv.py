from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str], label: str) -> None:
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode:
        raise SystemExit(f"ERROR: {label} failed with exit code {result.returncode}")


def safe_job_data(path: Path) -> tuple[Path, Path]:
    resolved = path.resolve()
    jobs = (ROOT / "jobs").resolve()
    try:
        relative = resolved.relative_to(jobs)
    except ValueError as exc:
        raise SystemExit("ERROR: CV data must be inside jobs/<slug>/") from exc
    if len(relative.parts) != 2:
        raise SystemExit("ERROR: CV data must be directly inside jobs/<slug>/")
    return resolved, resolved.parent


def verify_approval(data: dict, job_dir: Path, approved_flag: bool) -> Path:
    if not approved_flag:
        raise SystemExit("ERROR: --approved is required after explicit Markdown approval.")
    draft = job_dir / data.get("draft_file", "draft.md")
    approval = job_dir / data.get("approval_file", "approval.json")
    if not draft.is_file() or not approval.is_file():
        raise SystemExit("ERROR: draft or approval file is missing.")
    record = json.loads(approval.read_text(encoding="utf-8"))
    if record.get("markdown_approved") is not True:
        raise SystemExit("ERROR: Markdown draft is not approved.")
    if record.get("sha256") != sha256(draft):
        raise SystemExit("ERROR: Markdown approval is stale; draft hash changed.")
    return draft


def verify_canonical_manifest(job_dir: Path) -> None:
    manifest_path = job_dir / "canonical-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit("ERROR: canonical-manifest.json is missing.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for item in manifest.get("files", []):
        canonical = (ROOT / item["canonical"]).resolve()
        copy = (ROOT / item["copy"]).resolve()
        expected = item["sha256"]
        if not canonical.is_file() or sha256(canonical) != expected:
            raise SystemExit(f"ERROR: canonical source changed: {canonical}")
        if not copy.is_file() or sha256(copy) != expected:
            raise SystemExit(f"ERROR: job template copy diverged before approved adaptation: {copy}")


def verify_job_analysis(job_dir: Path) -> None:
    analysis_path = job_dir / "job-analysis.json"
    if not analysis_path.is_file():
        raise SystemExit("ERROR: job-analysis.json is missing.")
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schemas" / "job.schema.json").read_text(encoding="utf-8"))
    issues = sorted(
        Draft202012Validator(schema).iter_errors(analysis),
        key=lambda issue: list(issue.absolute_path),
    )
    if issues:
        issue = issues[0]
        location = "/".join(str(part) for part in issue.absolute_path)
        raise SystemExit(f"ERROR: job-analysis.json schema error at {location}: {issue.message}")
    if analysis["job"]["slug"] != job_dir.name:
        raise SystemExit("ERROR: job-analysis.json slug does not match the job directory.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an approved, traceable Typst CV.")
    parser.add_argument("--language", required=True, choices=("tr", "en"))
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--approved", action="store_true")
    parser.add_argument("--typst", help="Path to Typst CLI; defaults to PATH.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Optional directory relative to outputs/; defaults to the job slug.",
    )
    args = parser.parse_args()
    data_path, job_dir = safe_job_data(args.data)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    if data.get("language") != args.language:
        raise SystemExit("ERROR: --language does not match CV data.")
    verify_job_analysis(job_dir)
    draft = verify_approval(data, job_dir, args.approved)
    verify_canonical_manifest(job_dir)

    run([sys.executable, str(ROOT / "scripts" / "validate_profile.py")], "profile validation")
    run(
        [sys.executable, str(ROOT / "scripts" / "validate_cv_claims.py"), str(data_path)],
        "claim validation",
    )
    typst = args.typst or shutil.which("typst")
    if not typst or not Path(typst).is_file():
        raise SystemExit(
            "ERROR: Typst CLI was not found. Install Typst, add it to PATH, "
            "or pass --typst /path/to/typst."
        )

    slug = job_dir.name
    requested_output = args.output_dir or Path(slug)
    if requested_output.is_absolute() or ".." in requested_output.parts:
        raise SystemExit("ERROR: --output-dir must be safe and relative to outputs/.")
    output_dir = (ROOT / "outputs" / requested_output).resolve()
    try:
        output_dir.relative_to((ROOT / "outputs").resolve())
    except ValueError as exc:
        raise SystemExit("ERROR: --output-dir escapes outputs/.") from exc
    output_dir.mkdir(parents=True, exist_ok=True)
    template_source = job_dir / "template" / "canonical" / args.language / "cv-master.typ"
    if not template_source.is_file():
        raise SystemExit(f"ERROR: job template is missing: {template_source}")

    with tempfile.TemporaryDirectory(prefix=".cv-build-", dir=output_dir) as temp_name:
        temp = Path(temp_name)
        shutil.copytree(job_dir / "template", temp / "template")
        temp_language = temp / "template" / "canonical" / args.language
        temp_data = temp_language / "cv-data.json"
        shutil.copy2(data_path, temp_data)
        temp_pdf = temp / f"cv-{args.language}.pdf"
        temp_text = temp / f"cv-{args.language}-extracted.txt"
        run(
            [
                str(typst),
                "compile",
                "--root",
                str(temp),
                "--input",
                "data=cv-data.json",
                str(temp_language / "cv-master.typ"),
                str(temp_pdf),
            ],
            "Typst compilation",
        )
        run(
            [
                sys.executable,
                str(ROOT / "scripts" / "validate_pdf.py"),
                str(temp_pdf),
                "--data",
                str(temp_data),
                "--text-output",
                str(temp_text),
            ],
            "PDF validation",
        )
        run(
            [
                sys.executable,
                str(ROOT / "scripts" / "check_links.py"),
                str(temp_pdf),
                "--data",
                str(temp_data),
            ],
            "link validation",
        )
        destinations = {
            temp_pdf: output_dir / f"cv-{args.language}.pdf",
            temp_text: output_dir / f"cv-{args.language}-extracted.txt",
            temp_language / "cv-master.typ": output_dir / f"cv-{args.language}.typ",
            temp_data: output_dir / f"cv-data-{args.language}.json",
            draft: output_dir / f"draft-{args.language}.md",
        }
        for source, destination in destinations.items():
            staged = destination.with_suffix(destination.suffix + ".new")
            shutil.copy2(source, staged)
            os.replace(staged, destination)
        manifest = {
            "schema_version": 1,
            "built_at": datetime.now(timezone.utc).isoformat(),
            "language": args.language,
            "files": {
                destination.name: sha256(destination)
                for destination in destinations.values()
            },
        }
        (output_dir / f"build-manifest-{args.language}.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Created and validated: {output_dir / f'cv-{args.language}.pdf'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
