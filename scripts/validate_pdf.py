from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader


ABSOLUTE_PATH = re.compile(r"(?:[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/]|/(?:Users|home)/)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PDF pages, text order, and metadata.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--text-output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.data.read_text(encoding="utf-8"))
    reader = PdfReader(args.pdf)
    errors: list[str] = []
    page_count = len(reader.pages)
    mode = data["layout"]["mode"]
    if mode == "one_page" and page_count != 1:
        errors.append(f"one_page mode produced {page_count} pages")
    if mode == "two_page" and page_count < 2:
        errors.append(f"two_page mode produced {page_count} page(s)")
    expected_pages = data.get("expected_pages")
    if isinstance(expected_pages, int) and page_count != expected_pages:
        errors.append(f"expected {expected_pages} pages, found {page_count}")

    page_texts = [page.extract_text() or "" for page in reader.pages]
    text = "\n\f\n".join(page_texts)
    if "\ufffd" in text:
        errors.append("extracted text contains Unicode replacement characters")
    position = -1
    for expected in data.get("expected_text", []):
        found = text.find(expected, position + 1)
        if found < 0:
            errors.append(f"missing or out-of-order text: {expected!r}")
        else:
            position = found
    if not data["layout"].get("show_second_page_header", False):
        name = data["person"]["full_name"]
        if text.count(name) != 1:
            errors.append("candidate name repeats despite show_second_page_header=false")

    metadata = {str(key): str(value) for key, value in (reader.metadata or {}).items()}
    if metadata.get("/Author") != data["person"]["full_name"]:
        errors.append("PDF author metadata does not match the candidate name")
    if ABSOLUTE_PATH.search(json.dumps(metadata)):
        errors.append("PDF metadata contains an absolute user path")
    if args.text_output:
        args.text_output.parent.mkdir(parents=True, exist_ok=True)
        args.text_output.write_text(text, encoding="utf-8")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"PDF validation passed: {page_count} page(s), ordered selectable text, clean metadata.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
