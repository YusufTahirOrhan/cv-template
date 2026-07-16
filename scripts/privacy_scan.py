from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {
    ".md", ".txt", ".yaml", ".yml", ".json", ".typ", ".py",
    ".toml", ".ini", ".cfg", ".gitignore",
}
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "tmp", "outputs"}
EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s().-]*){10,15}(?!\d)")
SOCIAL = re.compile(r"(?i)https?://(?:www\.)?(?:linkedin\.com/in|github\.com)/[^\s)\]>]+")
ABSOLUTE_USER_PATH = re.compile(
    r"(?i)(?:[A-Z]:[\\/](?:Users|Documents and Settings)[\\/][^\\/\s]+|/(?:Users|home)/[^/\s]+)"
)
IDENTITY = re.compile(r"(?<!\d)\d{10,12}(?!\d)")
ALLOW_EMAILS = {"candidate@example.com"}


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFC", value).lower().strip()
    return re.sub(r"\s+", " ", value)


def redact(value: str) -> str:
    value = value.strip()
    if len(value) <= 8:
        return value[:1] + "***"
    return value[:3] + "***" + value[-3:]


def hashed_findings(text: str) -> list[str]:
    denylist_path = ROOT / "privacy-denylist.json"
    if not denylist_path.is_file():
        return []
    entries = json.loads(denylist_path.read_text(encoding="utf-8")).get("entries", [])
    normalized = normalize(text)
    by_length: dict[int, set[str]] = {}
    for entry in entries:
        by_length.setdefault(int(entry["length"]), set()).add(entry["sha256"])
    findings: list[str] = []
    for length, hashes in by_length.items():
        if length > len(normalized):
            continue
        for start in range(0, len(normalized) - length + 1):
            candidate = normalized[start : start + length]
            digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
            if digest in hashes:
                findings.append(f"hashed-denylist:{digest[:12]}")
    return sorted(set(findings))


def scan_text(label: str, text: str) -> list[str]:
    findings: list[str] = []
    for match in EMAIL.findall(text):
        if match.lower() not in ALLOW_EMAILS:
            findings.append(f"{label}: email {redact(match)}")
    pattern_text = re.sub(r"(?i)\b[0-9a-f]{32,}\b", "<hex-digest>", text)
    pattern_text = re.sub(
        r"D:\d{14}(?:Z|[+-]\d{2}'?\d{2}'?)?",
        "<pdf-date>",
        pattern_text,
    )
    for match in PHONE.finditer(pattern_text):
        value = match.group(0)
        digits = re.sub(r"\D", "", value)
        if len(digits) >= 10:
            findings.append(f"{label}: phone-like {redact(value)}")
    for match in SOCIAL.findall(text):
        findings.append(f"{label}: social-profile-url {redact(match)}")
    for match in ABSOLUTE_USER_PATH.findall(text):
        findings.append(f"{label}: absolute-user-path {redact(match)}")
    for match in IDENTITY.findall(pattern_text):
        findings.append(f"{label}: identity-like-number {redact(match)}")
    for finding in hashed_findings(text):
        findings.append(f"{label}: {finding}")
    return findings


def scan_pdf(label: str, payload: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(payload))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    findings = scan_text(label + ":text", text)
    metadata = json.dumps(
        {str(k): str(v) for k, v in (reader.metadata or {}).items()},
        ensure_ascii=False,
    )
    findings.extend(scan_text(label + ":metadata", metadata))
    for page in reader.pages:
        for raw in page.get("/Annots") or []:
            annotation = raw.get_object()
            uri = (annotation.get("/A") or {}).get("/URI")
            if isinstance(uri, str):
                findings.extend(scan_text(label + ":annotation", uri))
    return findings


def scan_bytes(label: str, suffix: str, payload: bytes) -> list[str]:
    if suffix.lower() == ".pdf":
        return scan_pdf(label, payload)
    if suffix.lower() in TEXT_SUFFIXES or Path(label).name in {".gitignore"}:
        try:
            return scan_text(label, payload.decode("utf-8"))
        except UnicodeDecodeError:
            return [f"{label}: non-UTF-8 text file"]
    return []


def iter_directory(path: Path) -> Iterable[tuple[str, str, bytes]]:
    for item in sorted(path.rglob("*")):
        if not item.is_file() or any(part in SKIP_PARTS for part in item.relative_to(path).parts):
            continue
        yield item.relative_to(path).as_posix(), item.suffix, item.read_bytes()


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan a template directory or ZIP for private data.")
    parser.add_argument("target", nargs="?", type=Path, default=ROOT)
    args = parser.parse_args()
    target = args.target.resolve()
    findings: list[str] = []
    if zipfile.is_zipfile(target):
        with zipfile.ZipFile(target) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                parts = Path(info.filename).parts
                normalized_name = info.filename.replace("\\", "/")
                forbidden_cache = any(
                    part in {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "tmp"}
                    for part in parts
                )
                forbidden_output = "outputs" in parts and not normalized_name.endswith(
                    "/outputs/.gitkeep"
                )
                if forbidden_cache or forbidden_output:
                    findings.append(f"{info.filename}: forbidden archive member")
                    continue
                findings.extend(
                    scan_bytes(info.filename, Path(info.filename).suffix, archive.read(info))
                )
    elif target.is_dir():
        for label, suffix, payload in iter_directory(target):
            findings.extend(scan_bytes(label, suffix, payload))
    elif target.is_file():
        findings.extend(scan_bytes(target.name, target.suffix, target.read_bytes()))
    else:
        print(f"ERROR: target not found: {target}", file=sys.stderr)
        return 2
    if findings:
        for finding in sorted(set(findings)):
            print(f"FINDING: {finding}", file=sys.stderr)
        print(f"Privacy scan failed: {len(set(findings))} unique finding(s).", file=sys.stderr)
        return 1
    print(f"Privacy scan passed: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
