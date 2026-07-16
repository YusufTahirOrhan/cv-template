from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pypdf import PdfReader


def pdf_links(path: Path) -> list[str]:
    links: list[str] = []
    for page in PdfReader(path).pages:
        for raw in page.get("/Annots") or []:
            annotation = raw.get_object()
            if annotation.get("/Subtype") != "/Link":
                continue
            uri = (annotation.get("/A") or {}).get("/URI")
            if isinstance(uri, str):
                links.append(uri)
    return links


def main() -> int:
    parser = argparse.ArgumentParser(description="Check PDF URI link annotations.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--data", required=True, type=Path)
    args = parser.parse_args()
    data = json.loads(args.data.read_text(encoding="utf-8"))
    actual = pdf_links(args.pdf)
    expected = data.get("expected_links", [])
    missing = [uri for uri in expected if uri not in actual]
    unexpected = [uri for uri in actual if uri not in expected]
    if missing or unexpected:
        for uri in missing:
            print(f"ERROR: missing PDF link annotation: {uri}", file=sys.stderr)
        for uri in unexpected:
            print(f"ERROR: unexpected PDF link annotation: {uri}", file=sys.stderr)
        return 1
    print(f"Link validation passed: {len(actual)} expected URI annotation(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
