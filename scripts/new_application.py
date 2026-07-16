from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAFE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blank_data(slug: str, language: str, draft: str, approval: str) -> dict:
    return {
        "schema_version": 1,
        "language": language,
        "is_example": False,
        "job_slug": slug,
        "draft_file": draft,
        "approval_file": approval,
        "layout": {
            "mode": "auto",
            "preferred_pages": 2,
            "show_summary": False,
            "show_second_page_header": False,
            "min_body_font_pt": 10,
            "show_academic_projects": True,
            "show_coursework": True,
            "show_languages": True,
        },
        "person": {"full_name": "", "headline": "", "contacts": []},
        "summary": "",
        "experience": [],
        "projects": [],
        "education": [],
        "coursework": [],
        "skills": [],
        "languages": [],
        "traceability": [],
        "expected_text": [],
        "expected_links": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a job workspace from canonical sources.")
    parser.add_argument("company_role")
    parser.add_argument("--language", required=True, choices=("tr", "en", "both"))
    args = parser.parse_args()
    slug = args.company_role
    if not SAFE_SLUG.fullmatch(slug):
        print("ERROR: slug must use lowercase letters, numbers, and single hyphens.", file=sys.stderr)
        return 2
    job_dir = ROOT / "jobs" / slug
    output_dir = ROOT / "outputs" / slug
    if job_dir.exists() or output_dir.exists():
        print("ERROR: target exists; explicit approval is required before replacement.", file=sys.stderr)
        return 2

    languages = ("tr", "en") if args.language == "both" else (args.language,)
    job_dir.mkdir(parents=True)
    output_dir.mkdir(parents=True)
    (job_dir / "job-description.md").write_text("# Job description\n\nPaste the complete job description here.\n", encoding="utf-8")
    analysis = {
        "schema_version": 1,
        "job": {
            "slug": slug,
            "company": "REPLACE_WITH_COMPANY",
            "role": "REPLACE_WITH_ROLE",
            "language": languages[0],
            "tailoring_level": "minimal",
        },
        "responsibilities": [],
        "required_skills": [],
        "preferred_skills": [],
    }
    (job_dir / "job-analysis.json").write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    (job_dir / "job-analysis.md").write_text("# Job analysis\n\nComplete the structured JSON analysis first.\n", encoding="utf-8")
    (job_dir / "tailoring-report.md").write_text(
        "# Tailoring report\n\n## Requirement mapping\n\n## Unmatched requirements\n\n## Wording changes\n",
        encoding="utf-8",
    )

    template_root = job_dir / "template"
    shutil.copytree(ROOT / "templates" / "shared", template_root / "shared")
    manifest = {"schema_version": 1, "files": []}
    for language in languages:
        source = ROOT / "templates" / "canonical" / language
        destination = template_root / "canonical" / language
        destination.mkdir(parents=True)
        for name in ("cv-master.typ", "cv-master.md", "labels.yaml"):
            source_file = source / name
            target_file = destination / name
            shutil.copy2(source_file, target_file)
            manifest["files"].append(
                {
                    "canonical": source_file.relative_to(ROOT).as_posix(),
                    "copy": target_file.relative_to(ROOT).as_posix(),
                    "sha256": sha256(source_file),
                }
            )
        suffix = f"-{language}" if len(languages) > 1 else ""
        draft = f"draft{suffix}.md"
        approval = f"approval{suffix}.json"
        data_name = f"cv-data{suffix}.json"
        shutil.copy2(destination / "cv-master.md", job_dir / draft)
        (job_dir / approval).write_text(
            json.dumps({"markdown_approved": False, "sha256": ""}, indent=2) + "\n",
            encoding="utf-8",
        )
        (job_dir / data_name).write_text(
            json.dumps(blank_data(slug, language, draft, approval), indent=2) + "\n",
            encoding="utf-8",
        )
    for name in ("components.typ", "theme.typ"):
        source_file = ROOT / "templates" / "shared" / name
        target_file = template_root / "shared" / name
        manifest["files"].append(
            {
                "canonical": source_file.relative_to(ROOT).as_posix(),
                "copy": target_file.relative_to(ROOT).as_posix(),
                "sha256": sha256(source_file),
            }
        )
    (job_dir / "canonical-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Created job workspace: {job_dir}")
    print("Next: analyze the job, prepare the Markdown draft, and obtain approval before PDF build.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
