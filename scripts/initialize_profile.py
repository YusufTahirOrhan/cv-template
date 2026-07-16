from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profile"
FILES = {
    "master-profile.yaml": """schema_version: 1
preferences:
  default_language: en
  layout:
    mode: auto
    preferred_pages: 2
    show_summary: false
    show_second_page_header: false
    min_body_font_pt: 10
    show_academic_projects: true
    show_coursework: true
    show_languages: true
records: []
""",
    "experience.yaml": "schema_version: 1\nrecords: []\n",
    "projects.yaml": "schema_version: 1\nrecords: []\n",
    "education.yaml": "schema_version: 1\nrecords: []\n",
    "skills.yaml": "schema_version: 1\nrecords: []\n",
    "languages.yaml": "schema_version: 1\nrecords: []\n",
    "sources.yaml": "schema_version: 1\nsources: []\n",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize blank canonical profile files.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Explicitly replace existing generated profile files.",
    )
    args = parser.parse_args()
    PROFILE.mkdir(parents=True, exist_ok=True)
    changed = 0
    for name, content in FILES.items():
        path = PROFILE / name
        if path.exists() and not args.force:
            print(f"SKIP: {path} already exists")
            continue
        path.write_text(content, encoding="utf-8")
        changed += 1
        print(f"WROTE: {path}")
    print(f"Profile initialization complete: {changed} file(s) written.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
