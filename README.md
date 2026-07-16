# Codex CV Template

A reusable, privacy-first system for building Turkish and English ATS-friendly CVs from a verified profile. It uses Typst for selectable-text PDFs, immutable canonical templates, claim traceability, approval gates, and post-build validation.

## Requirements

- Python 3.10 or newer
- Typst CLI available as `typst`
- Python packages in `requirements.txt`

Install Python dependencies:

```bash
python -m pip install -r requirements.txt
```

Install Typst from the [official open-source page](https://typst.app/open-source/) or a supported package manager, then verify:

```bash
typst --version
```

Common official options include `winget install --id Typst.Typst` on Windows, `brew install typst` on macOS, or `cargo install --locked typst-cli` where Rust is available. Package-manager versions can lag behind the official release.

## First use

1. Confirm the blank profile scaffold without overwriting existing files:

```bash
python scripts/initialize_profile.py
```

2. Put legacy CVs in `inputs/old-cvs/` and evidence in `inputs/supporting-documents/`.
3. Invoke `$cv-tailor` in Codex and ask it to perform initial profile extraction.
4. Answer the questions written to `profile/questions-for-user.md`.
5. Validate the profile:

```bash
python scripts/validate_profile.py
```

6. Create an application workspace:

```bash
python scripts/new_application.py example-company-role --language en
```

7. Complete `job-description.md`, `job-analysis.json`, `draft.md`, `tailoring-report.md`, and `cv-data.json`.
8. Present `draft.md` to the user. After approval, store its SHA-256 in `approval.json` and build:

```bash
python scripts/build_cv.py --language en --data jobs/example-company-role/cv-data.json --approved
```

## Example builds

The bundled example is entirely fictional:

```bash
python scripts/build_cv.py --language tr --data jobs/example-company-role/cv-data-tr.json --approved
python scripts/build_cv.py --language en --data jobs/example-company-role/cv-data-en.json --approved
```

Set `layout.mode` to `one_page`, `two_page`, or `auto`. `auto` follows `preferred_pages` but may grow instead of dropping below `min_body_font_pt`.

## Privacy

Never copy personal source documents into a distributable package. Run:

```bash
python scripts/privacy_scan.py .
python scripts/privacy_scan.py path/to/archive.zip
```

The scanner reports file, finding type, and a redacted value. Review false positives; do not bypass a real finding.

## Platform notes

The project commands are the same on Windows, macOS, and Linux. If `python` is unavailable, try `py` on Windows or `python3` on macOS/Linux. All scripts use repository-relative `pathlib` paths.

## Troubleshooting

- `Typst CLI was not found`: install Typst and add it to `PATH`.
- `Draft approval is missing or stale`: approve the current `draft.md` and update `approval.json`.
- `Claim validation failed`: map every factual leaf to an eligible profile ID.
- Font warnings: install a common system serif/sans font. No private fonts are bundled.
- PDF page mismatch: shorten low-priority content or use `auto`/`two_page`; never reduce body text below 10 pt.
